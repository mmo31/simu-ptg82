"""
Boîtier imprimé 3D du ptg82 Simu shield — v3 : 3 pièces = fond + façade XLR en L + couvercle.

Repère = celui de l'assemblage (hardware/kicad/3d/ptg82_assemblage.step) :
origine = pin 1 power/analog de l'Arduino, Z = 0 sous le shield.

Principe :
- FOND : plancher, parois gauche et haute, 5 colonnes pour le shield, 4 plots pour la Leonardo,
  découpe micro-USB, découpe large pour le jack d'alimentation. Les côtés XLR (bord bas, bord droit) sont ouverts au-dessus d'une feuillure.
  Parois gauche et haute épaissies vers l'extérieur (PAROI_FIXE) pour recevoir les vis du couvercle
  sans déborder à l'intérieur (la carte doit pouvoir descendre).
- FAÇADE EN L (bas : J1..J4, droite : J5..J8, une seule pièce) : pour chaque connecteur, un trou rond
  pour le nez, une encoche haute pour le levier de verrouillage, et les 2 trous de fixation de la
  collerette. La face intérieure plaque contre les collerettes Neutrik. En haut, un rebord intérieur
  chanfreiné à 45° (imprimable sans support) reçoit les vis du couvercle.
- GRAVURES : creusées de 0,5 mm directement dans le corps de chaque pièce (fonction sous chaque
  connecteur, « PTG 82 » sur chaque face et sur le couvercle).
- COUVERCLE : plaque vissée (8 vis M3), trou d'accès au bouton SW1, trou pour la LED.
- Montage : visser la façade sur les 8 XLR (2 vis par connecteur), poser l'ensemble
  shield + Leonardo + façade dans le fond (la languette de la façade glisse dans la rainure
  du fond : sous la façade et verticalement contre les parois gauche et arrière),
  visser le shield sur les colonnes, puis le couvercle.

Cotes du nez et du levier relevées sur le modèle Neutrik officiel (3d/NC5FAH_kicad.step) :
  nez Ø22, levier 10 mm de large de +9,4 à +16,65 mm au-dessus de l'axe,
  trous de collerette à (+9,9 ; -9,9) et (-9,9 ; +9,9) mm de l'axe (latéral ; vertical).

Usage : cqenv/Scripts/python -I cad_boitier.py  ->  boitier_*.step / .stl
"""
import os

import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))

# --- Paramètres ---------------------------------------------------------------
PAROI = 2.5           # épaisseur de la façade XLR (nez Neutrik ~2,9 mm)
PAROI_FIXE = 6.0      # parois gauche et haute du fond (reçoivent les vis du couvercle)
FOND = 2.5            # épaisseur du plancher
JEU = 0.5             # jeu autour de la carte
JEU_XLR = 0.4         # jeu sur le rayon des découpes XLR
TROU_VIS = 2.6        # avant-trou M3 auto-taraudeuse (4.0 pour inserts à chaud)
TROU_XLR = 3.2        # passage des vis de collerette
D_COLONNE = 7.0
ECART_LEO = 10.9      # face sup. Leonardo -> face inf. shield, mesuré 17/12/2026 (cf. cad_assembly.py)
PLOT_LEO = 6.0
HAUT_PAROI = 34.0     # le levier XLR monte à Z = 30,8 : l'encoche reste fermée en haut
FEUILLURE = 1.5       # hauteur du rebord du plancher qui cale les façades
R_ANGLE = 3.0
COUVERCLE = 2.5       # épaisseur du couvercle
REBORD_L, REBORD_H = 5.0, 6.0   # rebord intérieur de la façade (largeur, hauteur)
TROU_PASSAGE = 3.4    # vis M3 dans le couvercle
GRAVURE = 0.5         # profondeur des textes gravés
POLICE, LARG_TEXTE = "Arial", 28.0   # largeur max d'un libellé sous un XLR (entraxe 32 mm)
# Libellés (ligne principale, ligne secondaire = repère du faisceau)
LIBELLES_BAS = [("PROFONDEUR", "F1"), ("GAUCHISSEMENT", "F2"), ("PALONNIER", "F3"), ("AÉROFREINS", "F4")]
LIBELLES_DROITE = [("LARGAGE", "F5"), ("INSTRUMENT", "F6"), ("RÉSERVE 1", "F7"), ("RÉSERVE 2", "F8")]

# --- Géométrie relevée sur le PCB / les modèles 3D -------------------------------
PCB_T = 1.6
LEO_BOT = -ECART_LEO - PCB_T
Z_FOND = LEO_BOT - PLOT_LEO
X_GAUCHE = -29.84 - JEU
X_DROITE = 137.065                                 # plan des collerettes J5..J8
Y_BAS = -79.205                                    # plan des collerettes J1..J4
Y_HAUT = 50.85 + JEU

TROUS_SHIELD = [(-22.94, -11.2), (-22.94, -70.2), (111.06, -70.2), (111.06, 45.8), (47.06, 45.8)]
TROUS_LEO = [(-12.70, 48.26), (-13.97, 0.0), (38.10, 33.02), (38.10, 5.08)]
Z_AXE = PCB_T + 12.5                               # axe des XLR
XLR_BAS_X = [0.02 - 3.81 + 32 * i for i in range(4)]
XLR_DROITE_Y = [36.76 - 3.81 - 32 * i for i in range(4)]
R_NEZ = 11.0 + JEU_XLR
LEVIER_L, LEVIER_HAUT = 10.0 + 2 * JEU_XLR, 16.65 + JEU_XLR
TROUS_COLLERETTE = [(9.9, -9.9), (-9.9, 9.9)]      # (latéral, vertical), latéral = +Y local de l'empreinte
USB_Y, USB_L, USB_H = 35.5, 13.0, 10.0
# Jack d'alimentation de la Leonardo (dépasse de ~1,9 mm du bord de carte) : découpe large pour la fiche
JACK_Y, JACK_DZ = 5.08, 6.5        # axe du jack (Y), hauteur de l'axe au-dessus de la Leonardo
JACK_L, JACK_H, JACK_R = 15.0, 14.0, 2.0
MARQUE = "PTG 82"
# Languette (sous la façade et à ses 2 extrémités) / rainure (dans le fond)
LANG_L, LANG_H, LANG_BOUT = 1.2, 2.0, 1.5   # largeur, hauteur sous la façade, saillie aux extrémités
JEU_LANG = 0.15                              # jeu par côté dans la rainure
RAINURE_PLUS = 0.7     # élargissement de la rainure du fond (18/12/2026), côté intérieur seulement :
                       # côté extérieur il ne reste que 0,5 mm de paroi
SW1_XY, D_SW1 = (60.31, 32.55), 10.0               # accès au bouton de calibration (doigt / stylet)
LED_XY, D_LED = (62.06, 42.8), 3.2

X0, X1 = X_GAUCHE - PAROI_FIXE, X_DROITE + PAROI
Y0, Y1 = Y_BAS - PAROI, Y_HAUT + PAROI_FIXE
T = HAUT_PAROI
# Vis du couvercle : dans l'épaisseur des parois du fond, ou dans le rebord de la façade
VIS_FOND = [(X_GAUCHE - PAROI_FIXE / 2, Y_HAUT + PAROI_FIXE / 2), (X1 - 3.75, Y_HAUT + PAROI_FIXE / 2),
            (54.0, Y_HAUT + PAROI_FIXE / 2), (X_GAUCHE - PAROI_FIXE / 2, -14.0),
            (X_GAUCHE - PAROI_FIXE / 2, Y0 + 3.75)]
VIS_FACADE = [(44.2, Y0 + 3.75), (X1 - 3.75, Y0 + 3.75), (X1 - 3.75, -15.05)]
Z0 = Z_FOND - FOND


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane().box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def profil_xlr():
    """Découpe d'un XLR dans le plan (u = latéral, v = vertical, origine = axe), extrudée sur 20 mm."""
    w = cq.Workplane("XY").circle(R_NEZ).extrude(20)
    w = w.union(cq.Workplane("XY").center(0, (LEVIER_HAUT) / 2).rect(LEVIER_L, LEVIER_HAUT).extrude(20))
    for u, v in TROUS_COLLERETTE:
        w = w.union(cq.Workplane("XY").center(u, v).circle(TROU_XLR / 2).extrude(20))
    return w.translate((0, 0, -10))


def decoupe_bas(x):
    # repère local -> global : u (+Y empreinte, tournée de -90°) = +X, v = +Z, normale = Y
    return profil_xlr().rotate((0, 0, 0), (1, 0, 0), 90).translate((x, Y_BAS, Z_AXE))


def decoupe_droite(y):
    # u = +Y, v = +Z, normale = X
    return (profil_xlr().rotate((0, 0, 0), (1, 0, 0), 90).rotate((0, 0, 0), (0, 0, 1), 90)
            .translate((X_DROITE, y, Z_AXE)))


def texte(txt, taille, origine, xdir, normale, larg_max=LARG_TEXTE):
    """Volume d'un texte gravé : posé sur la face (origine), lisible de l'extérieur, creusé vers l'intérieur."""
    pl = cq.Plane(origin=origine, xDir=xdir, normal=normale)
    t = cq.Workplane(pl).text(txt, taille, -GRAVURE, kind="bold", font=POLICE, combine=False)
    bb = t.val().BoundingBox()
    larg = bb.xlen if abs(xdir[0]) == 1 else bb.ylen
    if larg > larg_max:
        t = cq.Workplane(pl).text(txt, taille * larg_max / larg, -GRAVURE, kind="bold", font=POLICE, combine=False)
    return t


def gravures_facade():
    """Libellés sous chaque XLR : ligne principale vers Z = -4, repère du faisceau vers Z = -11."""
    g = None
    for x, (nom, rep) in zip(XLR_BAS_X, LIBELLES_BAS):
        for txt, taille, z in ((nom, 4.0, -4.0), (rep, 4.5, -11.0)):
            t = texte(txt, taille, (x, Y0, z), (1, 0, 0), (0, -1, 0))
            g = t if g is None else g.union(t)
    for y, (nom, rep) in zip(XLR_DROITE_Y, LIBELLES_DROITE):
        for txt, taille, z in ((nom, 4.0, -4.0), (rep, 4.5, -11.0)):
            g = g.union(texte(txt, taille, (X1, y, z), (0, 1, 0), (1, 0, 0)))
    # Marque : grande dans la zone libre à droite de J4 ; sur la ligne des repères entre F6 et F7
    x_libre = (XLR_BAS_X[-1] + R_NEZ + X1) / 2
    g = g.union(texte(MARQUE, 7.0, (x_libre, Y0, Z_AXE - 3.5), (1, 0, 0), (0, -1, 0), larg_max=X1 - x_libre - 4))
    y_mil = (XLR_DROITE_Y[1] + XLR_DROITE_Y[2]) / 2
    return g.union(texte(MARQUE, 4.5, (X1, y_mil, -11.0), (0, 1, 0), (1, 0, 0), larg_max=20))


def gravures_fond():
    zc = LEO_BOT + PCB_T + 1.5
    g = texte("USB", 4.0, (X0, USB_Y, zc - USB_H / 2 - 3.5), (0, -1, 0), (-1, 0, 0))
    zj = LEO_BOT + PCB_T + JACK_DZ
    g = g.union(texte("ALIM", 4.0, (X0, JACK_Y, zj - JACK_H / 2 - 3.0), (0, -1, 0), (-1, 0, 0)))
    # Marque sur la paroi gauche (zone libre côté J1) et sur la paroi arrière
    g = g.union(texte(MARQUE, 10.0, (X0, (Y0 + JACK_Y - JACK_L / 2) / 2, 8.0), (0, -1, 0), (-1, 0, 0), larg_max=60))
    return g.union(texte(MARQUE, 10.0, ((X0 + X1) / 2, Y1, 8.0), (-1, 0, 0), (0, 1, 0), larg_max=80))


def gravures_couvercle():
    return texte(MARQUE, 16.0, ((X0 + X1) / 2, (Y0 + Y1) / 2 - 15, T + COUVERCLE), (1, 0, 0), (0, 0, 1), larg_max=110)


def decoupe_jack():
    zj = LEO_BOT + PCB_T + JACK_DZ
    return (cq.Workplane("YZ").rect(JACK_L, JACK_H).extrude(X_GAUCHE + 0.1 - (X0 - 1))
            .edges("|X").fillet(JACK_R).translate((X0 - 1, JACK_Y, zj)))


def languette(jeu=0.0, plus=0.0):
    """Languette de la façade (jeu = 0) ou rainure correspondante dans le fond (jeu = JEU_LANG).
    - sous toute la façade en L, centrée dans son épaisseur ;
    - aux 2 extrémités (contre la paroi gauche et la paroi arrière du fond), verticale, ouverte
      en haut : la façade se glisse par le dessus.
    plus : élargissement supplémentaire, ajouté uniquement vers l'intérieur du boîtier."""
    zb = Z_FOND + FEUILLURE
    z0, z1 = zb - LANG_H - 2 * jeu, (T + 1 if jeu else T)
    yc, xc, d = Y0 + PAROI / 2, X1 - PAROI / 2, LANG_L / 2 + jeu
    ya, yb = yc - d, yc + d + plus          # branche basse : intérieur = +Y
    xa, xb = xc - d - plus, xc + d          # branche droite : intérieur = -X
    b = box(X_GAUCHE - LANG_BOUT - 2 * jeu, xb, ya, yb, z0, zb + 0.01)                   # bas
    b = b.union(box(xa, xb, ya, Y_HAUT + LANG_BOUT + 2 * jeu, z0, zb + 0.01))              # droite
    b = b.union(box(X_GAUCHE - LANG_BOUT - 2 * jeu, X_GAUCHE + 0.01, ya, yb, z0, z1))      # bout gauche
    return b.union(box(xa, xb, Y_HAUT - 0.01, Y_HAUT + LANG_BOUT + 2 * jeu, z0, z1))       # bout arrière


def fond():
    bac = (box(X0, X1, Y0, Y1, Z0, HAUT_PAROI).edges("|Z").fillet(R_ANGLE)
           .cut(box(X_GAUCHE, X_DROITE, Y_BAS, Y_HAUT, Z_FOND, HAUT_PAROI + 1)))
    # Côtés XLR ouverts au-dessus de la feuillure (les façades viennent ici)
    bac = bac.cut(box(X_GAUCHE, X1 + 1, Y0 - 1, Y_BAS, Z_FOND + FEUILLURE, HAUT_PAROI + 1))
    bac = bac.cut(box(X_DROITE, X1 + 1, Y_BAS, Y_HAUT, Z_FOND + FEUILLURE, HAUT_PAROI + 1))
    for x, y in TROUS_SHIELD:
        bac = bac.union(cq.Workplane().circle(D_COLONNE / 2).extrude(-Z_FOND).translate((x, y, Z_FOND)))
    for x, y in TROUS_LEO:
        bac = bac.union(cq.Workplane().circle(D_COLONNE / 2 - 0.5).extrude(PLOT_LEO).translate((x, y, Z_FOND)))
    for x, y in TROUS_SHIELD + TROUS_LEO:
        bac = bac.cut(cq.Workplane().circle(TROU_VIS / 2).extrude(-Z0 + 1).translate((x, y, Z0 - 0.5)))
    bac = trous_vis(bac, VIS_FOND, TROU_VIS, T + 0.1, 8.1)
    zc = LEO_BOT + PCB_T + 1.5
    bac = bac.cut(box(X0 - 1, X_GAUCHE + 0.1, USB_Y - USB_L / 2, USB_Y + USB_L / 2, zc - USB_H / 2, zc + USB_H / 2))
    bac = bac.cut(decoupe_jack())
    bac = bac.cut(languette(JEU_LANG, RAINURE_PLUS))
    return bac.cut(gravures_fond())


def rebord_x(x_a, x_b, y_int, sens):
    """Rebord le long d'une paroi parallèle à X (face intérieure en y_int, sens = +1 vers +Y)."""
    pts = [(0, T), (REBORD_L, T), (REBORD_L, T - REBORD_H + REBORD_L), (0, T - REBORD_H)]
    pts = [(y_int + sens * d, z) for d, z in pts]
    return cq.Workplane("YZ").polyline(pts).close().extrude(x_b - x_a).translate((x_a, 0, 0))


def rebord_y(y_a, y_b, x_int, sens):
    pts = [(0, T), (REBORD_L, T), (REBORD_L, T - REBORD_H + REBORD_L), (0, T - REBORD_H)]
    pts = [(x_int + sens * d, z) for d, z in pts]
    return cq.Workplane("XZ").polyline(pts).close().extrude(-(y_b - y_a)).translate((0, y_a, 0))


def trous_vis(piece, positions, diam, z_haut, prof):
    for x, y in positions:
        piece = piece.cut(cq.Workplane().circle(diam / 2).extrude(prof).translate((x, y, z_haut - prof)))
    return piece


def facade():
    f = box(X_GAUCHE, X1, Y0, Y_BAS, Z_FOND + FEUILLURE, T)
    f = f.union(box(X_DROITE, X1, Y_BAS, Y_HAUT, Z_FOND + FEUILLURE, T))
    for x in XLR_BAS_X:
        f = f.cut(decoupe_bas(x))
    for y in XLR_DROITE_Y:
        f = f.cut(decoupe_droite(y))
    f = f.union(languette())
    f = f.union(rebord_x(X_GAUCHE, X_DROITE, Y_BAS, +1))
    f = f.union(rebord_y(Y_BAS, Y_HAUT - REBORD_L, X_DROITE, -1))
    f = trous_vis(f, VIS_FACADE, TROU_VIS, T + 0.1, 8.1)
    return f.cut(gravures_facade())


def couvercle():
    c = box(X0, X1, Y0, Y1, T, T + COUVERCLE).edges("|Z").fillet(R_ANGLE)
    c = trous_vis(c, VIS_FOND + VIS_FACADE, TROU_PASSAGE, T + COUVERCLE + 1, COUVERCLE + 2)
    c = trous_vis(c, [SW1_XY], D_SW1, T + COUVERCLE + 1, COUVERCLE + 2)
    c = trous_vis(c, [LED_XY], D_LED, T + COUVERCLE + 1, COUVERCLE + 2)
    return c.cut(gravures_couvercle())


PIECES = {"fond": fond, "facade": facade, "couvercle": couvercle}


def main():
    for name, fn in PIECES.items():
        p = fn()
        bb = p.val().BoundingBox()
        for ext in ("step", "stl"):
            cq.exporters.export(p, os.path.join(HERE, "boitier_%s.%s" % (name, ext)))
        print("%-14s %.1f x %.1f x %.1f mm" % (name, bb.xlen, bb.ylen, bb.zlen))


if __name__ == "__main__":
    main()
