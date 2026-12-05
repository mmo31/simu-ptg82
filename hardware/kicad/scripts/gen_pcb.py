"""
Génère :
  - l'empreinte xlr_shield.pretty/Arduino_Leonardo_Shield.kicad_mod (vue de dessus, pour shield)
  - le PCB xlr_shield.kicad_pcb : contour, composants placés, nets affectés, plans de masse,
    zones interdites au-dessus des composants hauts de la Leonardo, trous de fixation.
Le routage des pistes reste à faire dans KiCad.

Usage : "C:/Program Files/KiCad/9.0/bin/python.exe" gen_pcb.py [--force]
  --force : écrase un PCB existant (ATTENTION : efface le routage déjà fait).
"""
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design  # noqa: E402
import gen_sch  # noqa: E402  (lecture des noms de broches des symboles)

ROOT = os.path.normpath(os.path.join(HERE, ".."))
PCB = os.path.join(ROOT, design.PROJECT + ".kicad_pcb")
FPLIB = os.path.join(ROOT, "xlr_shield.pretty")
KICAD_FP = r"C:/Program Files/KiCad/9.0/share/kicad/footprints"

# ----------------------------------------------------------------------------
# Géométrie de la carte (mm). Origine = coin haut-gauche de la carte.
# ----------------------------------------------------------------------------
W, H = 165.0, 130.0
OX, OY = 50.0, 40.0          # position de la carte sur la feuille KiCad
XLR_OVERHANG = 3.23          # la collerette du NC5FAH dépasse du bord de carte
XLR_PITCH = 32.0             # entraxe des XLR : ~6 mm entre boîtiers, ~12 mm entre fiches

# Leonardo : coin haut-gauche de la Leonardo = coin haut-gauche du shield (USB côté gauche)
ARD_PIN1 = (27.94, 50.8)     # position de la pin 1 (NC, connecteur power) sur la carte

BOTTOM_ROW = {r: 24.0 + i * XLR_PITCH for i, r in enumerate(("J1", "J2", "J3", "J4"))}  # centre X
RIGHT_COL = {r: 18.0 + i * XLR_PITCH for i, r in enumerate(("J5", "J6", "J7", "J8"))}   # centre Y

SMALL = {  # ref: (x, y, orientation°)
    "U1": (56, 90, 0), "C1": (56, 84.5, 0),
    "U2": (128, 100, 90), "C2": (133, 100, 90),
    "U3": (134, 66, 90), "C3": (140, 66, 90),
    "U4": (134, 30, 90), "C4": (140, 30, 90),
    "R1": (24, 100, 90), "R2": (56, 100, 90), "R3": (85, 100, 90), "R4": (91, 100, 90),
    "R5": (117, 100, 90), "R6": (123, 100, 90),
    "R7": (138, 18, 0), "R9": (138, 46, 0), "R8": (138, 50, 0), "R14": (138, 54, 0),
    "R15": (132, 54, 90),
    "R10": (138, 80, 0), "R11": (138, 84, 0), "R12": (138, 108, 0), "R13": (138, 112, 0),
    "F1": (40, 60, 0), "C5": (48, 60, 90),
    "R16": (84, 8, 0), "D1": (90, 8, 0),
    "SW1": (85, 16, 0),
}
HOLES = [(5, 62), (5, 121), (139, 121), (139, 5), (75, 5)]

# Zones à protéger sous le shield (composants hauts de la Leonardo), relatives à la pin 1.
# Reprises du modèle KiCad "Arduino_Uno" (USB, jack, ICSP).
LEO_KEEPOUTS = {
    "USB": (-34.29, -41.27, -18.41, -29.84),
    "JACK": (-29.84, -9.52, -16.51, -0.63),
    "ICSP": (34.42, -29.21, 39.5, -21.59),
}


def mm(v):
    return pcbnew.FromMM(v)


def pt(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


# ----------------------------------------------------------------------------
# Empreinte Leonardo pour shield (vue de dessus)
# ----------------------------------------------------------------------------
def leonardo_pads():
    pads = {}
    for i in range(8):                       # power : NC IOREF RESET 3V3 5V GND GND VIN
        pads[str(1 + i)] = (i * 2.54, 0.0)
    for i in range(6):                       # A0..A5
        pads[str(9 + i)] = (22.86 + i * 2.54, 0.0)
    xs = [-9.14, -6.60, -4.06, -1.52, 1.02, 3.56, 6.10, 8.64, 11.18, 13.72]
    for n, x in zip(range(32, 22, -1), xs):  # SCL SDA AREF GND D13..D8
        pads[str(n)] = (x, -48.26)
    for i, n in enumerate(range(22, 14, -1)):  # D7..D0
        pads[str(n)] = (17.78 + i * 2.54, -48.26)
    return pads


def write_leonardo_fp():
    os.makedirs(FPLIB, exist_ok=True)
    L = []
    a = L.append
    a('(footprint "Arduino_Leonardo_Shield"')
    a('  (version 20241229) (generator "gen_pcb.py") (layer "F.Cu")')
    a('  (descr "Shield Arduino Leonardo / Uno R3, vue de DESSUS (pour carte empilee). '
      'Derive du modele KiCad Arduino_Uno.")')
    a('  (tags "Arduino Leonardo shield")')
    a('  (property "Reference" "REF**" (at 6.35 -46 0) (layer "F.SilkS") '
      '(effects (font (size 1 1) (thickness 0.15))))')
    a('  (property "Value" "Arduino_Leonardo_Shield" (at 6.35 -25 0) (layer "F.Fab") '
      '(effects (font (size 1 1) (thickness 0.15))))')
    a('  (attr through_hole allow_missing_courtyard)')
    # contour de la Leonardo
    for layer, w in (("F.Fab", 0.1),):
        a('  (fp_rect (start -27.94 -50.8) (end 40.64 2.54) (stroke (width %s) (type dash)) '
          '(fill no) (layer "%s"))' % (w, layer))
    for name, (x1, y1, x2, y2) in LEO_KEEPOUTS.items():
        a('  (fp_rect (start %s %s) (end %s %s) (stroke (width 0.1) (type solid)) (fill no) '
          '(layer "Dwgs.User"))' % (x1, y1, x2, y2))
        a('  (fp_text user "%s" (at %.2f %.2f 0) (layer "Dwgs.User") '
          '(effects (font (size 1 1) (thickness 0.15))))' % (name, (x1 + x2) / 2, (y1 + y2) / 2))
    a('  (fp_text user "LEONARDO (dessous)" (at 6.35 -30 0) (layer "F.SilkS") '
      '(effects (font (size 1.5 1.5) (thickness 0.2))))')
    for num, (x, y) in leonardo_pads().items():
        shape = "rect" if num == "1" else "circle"
        a('  (pad "%s" thru_hole %s (at %.2f %.2f) (size 1.7 1.7) (drill 1.0) '
          '(layers "*.Cu" "*.Mask"))' % (num, shape, x, y))
    for x, y in ((-12.7, -48.26), (-13.97, 0.0), (38.1, -33.02), (38.1, -5.08)):
        a('  (pad "" np_thru_hole circle (at %.2f %.2f) (size 3.2 3.2) (drill 3.2) '
          '(layers "*.Cu" "*.Mask"))' % (x, y))
    a(')')
    with open(os.path.join(FPLIB, "Arduino_Leonardo_Shield.kicad_mod"), "w",
              encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L) + "\n")


# ----------------------------------------------------------------------------
def load_fp(fpid):
    lib, name = fpid.split(":")
    path = FPLIB if lib == "xlr_shield" else os.path.join(KICAD_FP, lib + ".pretty")
    fp = pcbnew.FootprintLoad(path, name)
    assert fp is not None, fpid
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


def bbox_mm(fp):
    bb = fp.GetBoundingBox(False)
    return [pcbnew.ToMM(v) for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom())]


def place_xlr(fp, ref):
    if ref in BOTTOM_ROW:
        fp.SetOrientationDegrees(270)      # face avant vers le bas
        fp.SetPosition(pcbnew.VECTOR2I(0, 0))
        l, t, r, b = bbox_mm(fp)
        dx = BOTTOM_ROW[ref] - (l + r) / 2
        dy = (H + XLR_OVERHANG) - b
    else:
        fp.SetOrientationDegrees(0)        # face avant vers la droite
        fp.SetPosition(pcbnew.VECTOR2I(0, 0))
        l, t, r, b = bbox_mm(fp)
        dx = (W + XLR_OVERHANG) - r
        dy = RIGHT_COL[ref] - (t + b) / 2
    fp.SetPosition(pt(dx, dy))


def set_field(fp, name, value):
    try:
        fp.SetField(name, value)
    except Exception:
        f = pcbnew.PCB_FIELD(fp, fp.GetFieldCount(), name)
        f.SetText(value)
        f.SetVisible(False)
        fp.AddField(f)
    fld = fp.GetFieldByName(name) if hasattr(fp, "GetFieldByName") else None
    if fld is not None:
        fld.SetVisible(False)


def add_rect_zone(board, layer, x1, y1, x2, y2, net=None, keepout=False, name=""):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    o = z.Outline()
    o.NewOutline()
    for x, y in ((x1, y1), (x2, y1), (x2, y2), (x1, y2)):
        o.Append(mm(OX + x), mm(OY + y))
    if keepout:
        z.SetIsRuleArea(True)
        z.SetDoNotAllowTracks(True)
        z.SetDoNotAllowVias(True)
        z.SetDoNotAllowPads(True)
        z.SetDoNotAllowFootprints(True)
        for m in ("SetDoNotAllowZoneFills", "SetDoNotAllowCopperPour"):
            if hasattr(z, m):
                getattr(z, m)(True)
    else:
        z.SetNet(net)
        z.SetLocalClearance(mm(0.3))
        z.SetMinThickness(mm(0.25))
        z.SetThermalReliefGap(mm(0.3))
        z.SetThermalReliefSpokeWidth(mm(0.4))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)   # CMS : pleine surface, traversants : rayons
        z.SetAssignedPriority(0)
    if name:
        z.SetZoneName(name)
    board.Add(z)
    return z


def silk_text(board, txt, x, y, angle=0, size=1.5):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(txt)
    t.SetPosition(pt(x, y))
    t.SetLayer(pcbnew.F_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(size * 0.15))
    t.SetTextAngleDegrees(angle)
    board.Add(t)


def main():
    if os.path.exists(PCB) and "--force" not in sys.argv:
        b = pcbnew.LoadBoard(PCB)
        if len(b.GetTracks()) > 0:
            sys.exit("Le PCB contient déjà du routage : relancer avec --force pour l'écraser.")

    write_leonardo_fp()
    comps = design.build()
    board = pcbnew.NewBoard(PCB)
    ds = board.GetDesignSettings()           # mêmes règles que le .kicad_pro (JLCPCB)
    ds.m_MinClearance = mm(0.15)
    ds.m_TrackMinWidth = mm(0.15)
    ds.m_HoleClearance = mm(0.25)
    ds.m_HoleToHoleMin = mm(0.5)
    ds.m_CopperEdgeClearance = mm(0.4)
    ds.m_ViasMinSize = mm(0.5)
    ds.m_MinThroughDrill = mm(0.3)

    # Nets
    netinfo = {}
    for n in sorted(design.nets(comps)):
        ni = pcbnew.NETINFO_ITEM(board, "/" + n)   # étiquettes locales du schéma => préfixe "/"
        board.Add(ni)
        netinfo[n] = ni

    # Contour
    rect = pcbnew.PCB_SHAPE(board)
    rect.SetShape(pcbnew.SHAPE_T_RECT)
    rect.SetStart(pt(0, 0))
    rect.SetEnd(pt(W, H))
    rect.SetLayer(pcbnew.Edge_Cuts)
    rect.SetWidth(mm(0.1))
    board.Add(rect)

    # Composants
    for c in comps:
        if not c["fp"]:
            continue
        fp = load_fp(c["fp"])
        fp.SetReference(c["ref"])
        fp.SetValue(c["value"])
        fp.SetPath(pcbnew.KIID_PATH("/" + c["uuid"]))
        fp.SetSheetname("Root")
        fp.SetSheetfile(design.PROJECT + ".kicad_sch")
        for k, v in c["fields"].items():
            set_field(fp, k, v)
        board.Add(fp)
        ref = c["ref"]
        if ref == "ARD1":
            fp.SetPosition(pt(*ARD_PIN1))
        elif ref.startswith("J"):
            place_xlr(fp, ref)
        elif ref in SMALL:
            x, y, a = SMALL[ref]
            fp.SetOrientationDegrees(a)
            fp.SetPosition(pt(x, y))
        else:
            print("ATTENTION : pas de position pour", ref)
        pin_names = {p["num"]: p["name"] for p in gen_sch.pins(gen_sch.lib_symbol(c["lib"]))}
        for pad in fp.Pads():
            num = pad.GetNumber()
            if not num:
                continue                       # pions mécaniques
            net = c["pins"].get(num)
            if net:
                pad.SetNet(netinfo[net])
            else:                              # même nom que KiCad donne aux broches libres
                pn = pin_names.get(num, "")
                name = "unconnected-(%s-%sPad%s)" % (ref, pn.replace("/", "{slash}") + "-" if pn and pn != "~" else "", num)
                ni = pcbnew.NETINFO_ITEM(board, name)
                board.Add(ni)
                pad.SetNet(ni)

    # Trous de fixation boîtier (M3), hors schéma
    for i, (x, y) in enumerate(HOLES):
        fp = load_fp("MountingHole:MountingHole_3.2mm_M3")
        fp.SetReference("H%d" % (i + 1))
        fp.SetValue("M3")
        fp.SetBoardOnly(True)
        fp.SetExcludedFromBOM(True)
        fp.SetExcludedFromPosFiles(True)
        fp.SetPosition(pt(x, y))
        board.Add(fp)

    # Libellés sérigraphie des connecteurs
    labels = dict(design.XLR)
    for ref, cx in BOTTOM_ROW.items():
        silk_text(board, labels[ref], cx, H - 22.5, 0, 1.2)
    for ref, cy in RIGHT_COL.items():
        silk_text(board, labels[ref], W - 22.5, cy, 90, 1.2)
    silk_text(board, "ptg82 Simu shield  v1  2026-11", 90, 66, 0, 1.5)
    silk_text(board, "XLR: 1=GND 2=+5V 3/4/5=SIG", 90, 70, 0, 1.0)

    # Zones interdites (face dessous) au-dessus des composants hauts de la Leonardo
    for name, (x1, y1, x2, y2) in LEO_KEEPOUTS.items():
        bx, by = ARD_PIN1
        add_rect_zone(board, pcbnew.B_Cu, max(0, bx + x1), max(0, by + y1), bx + x2, by + y2,
                      keepout=True, name="KEEPOUT_" + name)

    # Plans de masse sur les deux faces
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        add_rect_zone(board, layer, 0.5, 0.5, W - 0.5, H - 0.5, net=netinfo["GND"], name="GND")
    pcbnew.SaveBoard(PCB, board)
    # Le remplissage n'est correct qu'après rechargement (caches de géométrie à jour)
    board = pcbnew.LoadBoard(PCB)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(PCB, board)
    print("écrit :", PCB)


if __name__ == "__main__":
    main()
