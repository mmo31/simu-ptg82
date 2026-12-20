"""
Boîtier du faux instrument ptg82 (format 2¼" : trou de panneau Ø 57, 4 vis sur un carré de 47,6).

Repère (vue de face, pilote devant le tableau de bord) :
  X vers la droite, Y vers le haut, origine au centre du trou Ø 57 du panneau.
  Z = 0 : face ARRIÈRE du panneau du simulateur (épaisseur 3 mm, Z de 0 à +3) ; Z < 0 = derrière.

Pièces :
  - BOÎTIER : une pièce. Devant, un « bouchon » Ø 56,3 x 3 mm qui remplit le trou du panneau et affleure
    sa face avant ; il porte la fenêtre de l'écran, les canons des 2 potentiomètres (haut et bas) et les
    poussoirs des 2 boutons (gauche et droite). Derrière, une platine carrée qui se plaque au dos du
    panneau (4 inserts M3 aux coins du carré de 47,6) et un corps creux fermé par le couvercle.
  - COUVERCLE : plaque arrière vissée (4 vis M3 dans des inserts), sortie du câble F6 avec ancrage
    pour collier, logement du buzzer avec trous de son.
  - MOLETTE (x 2) : bouton pour l'axe Ø 6 des potentiomètres.

Impression (FDM) : boîtier face avant sur le plateau, avec SUPPORTS « depuis le plateau » sous la
platine (anneau de 3 mm de haut autour du bouchon) ; couvercle à plat ; molettes dessus en bas.
Tous les jeux de montage valent JEU (0,35 mm), cf. imprimante X2D.

Usage : cqenv/Scripts/python -I cad_instrument.py  ->  instrument_*.step / .stl + rendu PNG
"""
import os

import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))

# --- Montage dans le panneau (cotes du proto) -----------------------------------
D_TROU_PANNEAU = 57.0
EP_PANNEAU = 3.0
ENTRAXE_VIS = 47.6          # carré des 4 vis de fixation
D_INSERT = 4.0              # trou pour insert M3 à chaud
PROF_INSERT = 6.0
JEU = 0.35                  # jeu FDM sur chaque pièce emboîtée (rayon ou côté)

# --- Boîtier ----------------------------------------------------------------------
COTE = 66.0                 # côté extérieur de la platine / du corps (le corps peut déborder du carré 47,6)
R_COIN = 4.0
PAROI = 2.5
EP_PLATINE = 2.0            # plaque avant derrière le bouchon (Z de -2 à 0)
PROFONDEUR = 38.0           # corps derrière le panneau (Z de 0 à -38)
EP_PEAU = 2.5               # épaisseur de la face devant l'écran (sous les potentiomètres : 3 mm, filetage
                            # 5,5 mm -> 2,5 mm libres pour l'écrou)
EP_PEAU_BOUTON = 1.5        # face amincie autour des poussoirs (poussoir 4,7 mm de long)
D_COLONNE = 9.0             # colonnes d'angle (inserts avant et arrière)

# --- Écran OLED 1,3" (mesuré 20/12/2026) -------------------------------------------
PCB_L, PCB_H, PCB_EP = 35.7, 33.7, 1.2       # circuit (largeur x hauteur), broches en haut
VERRE_L, VERRE_H = 35.0, 23.0
EP_VERRE = 3.06 - PCB_EP                     # verre + adhésif
VERRE_HAUT = 5.5            # bord haut du circuit -> haut du verre (estimé sur photo, À CONFIRMER)
ZONE_L, ZONE_H = 29.42, 14.70                 # zone affichée (fiche technique 1,3" 128x64)
ZONE_HAUT = 2.4             # haut du verre -> haut de la zone affichée (estimé sur photo)
TROUS_PCB_DX, TROUS_PCB_DY = 33.6 - 3.0, 31.7 - 3.0   # entraxes des trous Ø 3 du circuit
MARGE_FENETRE = 0.6         # la fenêtre déborde de la zone affichée de chaque côté

# --- Potentiomètres (M7, axe Ø 6) ----------------------------------------------------
D_CANON = 7.0
TIGE = 14.0                 # canon + axe au-dessus du corps
POT_CORPS_L, POT_CORPS_H = 12.0, 12.0        # corps vu de face : HYPOTHÈSE, À MESURER
ECART_POT_ECRAN = 0.0       # écart en plus du jeu (0,35 de chaque côté) entre corps de potentiomètre et circuit écran

# --- Boutons poussoirs (corps 6,6 x 7,4, poussoir Ø 3,4 x 4,7) -------------------------
BTN_L, BTN_H = 6.6, 7.4
D_POUSSOIR = 3.4
X_BOUTON = PCB_L / 2 + JEU + BTN_L / 2 + JEU + 0.6

# --- Molettes --------------------------------------------------------------------
D_MOLETTE = 11.0
H_MOLETTE = 8.5
D_AXE_MOLETTE = 6.1         # serrage sur l'axe moleté Ø 6 (à ajuster : 6,0 à 6,2)
NB_STRIES = 20

# --- Couvercle --------------------------------------------------------------------
EP_COUVERCLE = 2.5
D_CABLE = 7.0               # passage du câble F6 (à ajuster au diamètre du câble + jeu)
D_BUZZER, H_BUZZER = 12.0, 9.5

MARQUE = "PTG 82"
GRAVURE = 0.4

# --- Placement calculé --------------------------------------------------------------
R_BOUCHON = D_TROU_PANNEAU / 2 - JEU
DEMI_CREUX = COTE / 2 - PAROI
# Centre de la zone affichée = Y_ECRAN. Le circuit dépasse plus vers le bas (zone affichée en haut du verre).
def _bords_pcb(y_ecran):
    haut_verre = y_ecran + ZONE_H / 2 + ZONE_HAUT
    haut_pcb = haut_verre + VERRE_HAUT
    return haut_pcb, haut_pcb - PCB_H, haut_verre
# Y_ECRAN est choisi pour que les deux potentiomètres soient à égale distance du centre.
_h0, _b0, _ = _bords_pcb(0.0)
Y_ECRAN = -(_h0 + _b0) / 2
HAUT_PCB, BAS_PCB, HAUT_VERRE = _bords_pcb(Y_ECRAN)
Y_POT_HAUT = HAUT_PCB + JEU + ECART_POT_ECRAN + POT_CORPS_H / 2 + JEU
Y_POT_BAS = BAS_PCB - JEU - ECART_POT_ECRAN - POT_CORPS_H / 2 - JEU
Y_CENTRE_PCB = (HAUT_PCB + BAS_PCB) / 2
Y_VERRE = HAUT_VERRE - VERRE_H / 2


def verifier():
    ok = True
    for nom, y in (("haut", Y_POT_HAUT), ("bas", Y_POT_BAS)):
        if abs(y) + POT_CORPS_H / 2 + JEU > DEMI_CREUX:
            print("!! potentiomètre %s : le corps sort du creux du boîtier" % nom); ok = False
        if abs(y) + D_CANON / 2 + JEU > R_BOUCHON - 0.6:
            print("!! potentiomètre %s : le canon est trop près du bord du bouchon" % nom); ok = False
    if X_BOUTON + D_POUSSOIR / 2 + JEU > R_BOUCHON - 0.6:
        print("!! boutons trop près du bord du bouchon"); ok = False
    print("écran : zone affichée centrée en Y = %.2f ; potentiomètres à Y = %+.2f / %+.2f ; boutons à X = ±%.2f"
          % (Y_ECRAN, Y_POT_HAUT, Y_POT_BAS, X_BOUTON))
    return ok


def boite(x, y, l, h, z0, z1, r=0.0):
    s = cq.Workplane("XY").workplane(offset=z0).center(x, y).rect(l, h)
    w = s.extrude(z1 - z0)
    if r > 0:
        w = w.edges("|Z").fillet(r)
    return w


def cyl(x, y, d, z0, z1):
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(d / 2).extrude(z1 - z0)


COINS = [(sx * ENTRAXE_VIS / 2, sy * ENTRAXE_VIS / 2) for sx in (-1, 1) for sy in (-1, 1)]
TROUS_PCB = [(sx * TROUS_PCB_DX / 2, Y_CENTRE_PCB + sy * TROUS_PCB_DY / 2) for sx in (-1, 1) for sy in (-1, 1)]


def boitier():
    z_peau = EP_PANNEAU - EP_PEAU                     # dos de la face (Z = 0,5)
    corps = boite(0, 0, COTE, COTE, -PROFONDEUR, 0, R_COIN)
    corps = corps.cut(boite(0, 0, COTE - 2 * PAROI, COTE - 2 * PAROI, -PROFONDEUR - 1, -EP_PLATINE, R_COIN - 1))
    for x, y in COINS:                                # colonnes d'angle pleines
        corps = corps.union(cyl(x, y, D_COLONNE, -PROFONDEUR, 0))
    corps = corps.union(cyl(0, 0, 2 * R_BOUCHON, 0, EP_PANNEAU))   # bouchon

    # Logements creusés par l'arrière jusqu'au dos de la face
    # - écran : circuit (peu profond) puis verre (jusqu'à la face)
    z_verre = z_peau - EP_VERRE
    corps = corps.cut(boite(0, Y_CENTRE_PCB, PCB_L + 2 * JEU, PCB_H + 2 * JEU, -EP_PLATINE - 1, z_verre))
    corps = corps.cut(boite(0, Y_VERRE, VERRE_L + 2 * JEU, VERRE_H + 2 * JEU, z_verre - 0.01, z_peau))
    # - potentiomètres : corps jusqu'au dos de la face, canon traversant
    for y in (Y_POT_HAUT, Y_POT_BAS):
        # le corps déborde du Ø 57 : il doit rester derrière le panneau (Z <= 0), face de 3 mm sous l'écrou
        corps = corps.cut(boite(0, y, POT_CORPS_L + 2 * JEU, POT_CORPS_H + 2 * JEU, -EP_PLATINE - 1, 0))
        corps = corps.cut(cyl(0, y, D_CANON + 2 * JEU, -0.01, EP_PANNEAU + 1))
    # - boutons : face amincie, trou du poussoir
    for sx in (-1, 1):
        x = sx * X_BOUTON
        corps = corps.cut(boite(x, Y_ECRAN, BTN_L + 2 * JEU, BTN_H + 2 * JEU, -EP_PLATINE - 1,
                                EP_PANNEAU - EP_PEAU_BOUTON))
        corps = corps.cut(cyl(x, Y_ECRAN, D_POUSSOIR + 2 * JEU, 0, EP_PANNEAU + 1))
    # Fenêtre de l'écran, évasée à 45° vers l'avant
    fl, fh = ZONE_L + 2 * MARGE_FENETRE, ZONE_H + 2 * MARGE_FENETRE
    fenetre = (cq.Workplane("XY").workplane(offset=z_peau - 0.01).center(0, Y_ECRAN).rect(fl, fh)
               .workplane(offset=EP_PEAU + 0.02).rect(fl + 2 * EP_PEAU, fh + 2 * EP_PEAU).loft())
    corps = corps.cut(fenetre)
    # Ergots qui traversent les 4 trous du circuit (fixation : chauffer la pointe ou colle chaude)
    for x, y in TROUS_PCB:
        corps = corps.union(cyl(x, y, 2.5, -EP_PLATINE - PCB_EP - 1.5, z_verre))
    # Inserts : 4 à l'avant (vis du panneau), 4 à l'arrière (couvercle)
    for x, y in COINS:
        corps = corps.cut(cyl(x, y, D_INSERT, -PROF_INSERT, 0.01))
        corps = corps.cut(cyl(x, y, D_INSERT, -PROFONDEUR - 0.01, -PROFONDEUR + PROF_INSERT))
    # Gravure « PTG 82 » au-dessus de la fenêtre
    y_txt = Y_ECRAN + fh / 2 + EP_PEAU + 2.6
    txt = (cq.Workplane("XY").workplane(offset=EP_PANNEAU - GRAVURE).center(0, y_txt)
           .text(MARQUE, 3.6, GRAVURE + 0.01, kind="bold", halign="center", valign="center"))
    corps = corps.cut(txt)
    return corps


def couvercle():
    z1 = -PROFONDEUR
    c = boite(0, 0, COTE, COTE, z1 - EP_COUVERCLE, z1, R_COIN)
    for x, y in COINS:
        c = c.cut(cyl(x, y, 3.4, z1 - EP_COUVERCLE - 1, z1 + 1))
        c = c.cut(cyl(x, y, 6.2, z1 - EP_COUVERCLE - 1, z1 - EP_COUVERCLE + 1.2))   # tête de vis noyée
    # Sortie du câble F6 (en bas) + 2 fentes pour un collier de serrage
    yc = -COTE / 2 + PAROI + 9
    c = c.cut(cyl(0, yc, D_CABLE + 2 * JEU, z1 - EP_COUVERCLE - 1, z1 + 1))
    plot = boite(0, yc + 9, 14, 5, z1, z1 + 6)
    plot = plot.cut(boite(0, yc + 9, 14.2, 3.0, z1 + 2, z1 + 4.4))   # passage du collier (2,5 mm)
    c = c.union(plot)
    # Logement du buzzer (anneau) + trous de son
    xb, yb = 14.0, 12.0
    c = c.union(cyl(xb, yb, D_BUZZER + 2 * JEU + 3.0, z1, z1 + 4))
    c = c.cut(cyl(xb, yb, D_BUZZER + 2 * JEU, z1, z1 + 4.1))
    for dx, dy in [(0, 0), (3, 0), (-3, 0), (0, 3), (0, -3)]:
        c = c.cut(cyl(xb + dx, yb + dy, 1.6, z1 - EP_COUVERCLE - 1, z1 + 1))
    # Gravure extérieure
    t = (cq.Workplane("XY").workplane(offset=z1 - EP_COUVERCLE).center(-10, -12)
         .text("PTG 82 - INSTRUMENT", 3.0, GRAVURE, kind="bold", halign="center", valign="center"))
    c = c.cut(t.mirror("YZ", (-10, 0, 0)))
    return c


def molette():
    m = cyl(0, 0, D_MOLETTE, 0, H_MOLETTE).edges(">Z").chamfer(0.8)
    for i in range(NB_STRIES):                       # stries de préhension
        m = m.cut(cq.Workplane("XY").transformed(rotate=(0, 0, 360.0 * i / NB_STRIES))
                  .center(D_MOLETTE / 2 + 0.25, 0).circle(0.6).extrude(H_MOLETTE - 1.5))
    m = m.cut(cyl(0, 0, D_AXE_MOLETTE, -0.01, H_MOLETTE - 1.2))
    m = m.cut(boite(0, D_MOLETTE / 2 - 2.0, 1.0, 3.2, H_MOLETTE - 0.6, H_MOLETTE + 1))   # repère
    return m


def rendu(vues, chemin):
    """vues : liste de (titre, pièces, élévation, azimut). Projection orthogonale, ombrage simple."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    fig = plt.figure(figsize=(5.2 * len(vues), 5.4))
    lum = np.array([0.4, 0.5, 0.75]); lum /= np.linalg.norm(lum)
    for k, (titre, pieces, el, az) in enumerate(vues):
        ax = fig.add_subplot(1, len(vues), k + 1, projection="3d", proj_type="ortho")
        tout = []
        for p, coul in pieces:
            verts, tris = p.val().tessellate(0.1, 0.2)
            v = np.array([(q.x, q.y, q.z) for q in verts])
            t = np.array(tris)
            tri = v[t]
            n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
            n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
            # lumière attachée à la caméra
            e, a = np.radians(el), np.radians(az)
            cam = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
            i = np.clip(np.abs(n @ cam) * 0.75 + 0.25, 0, 1)
            base = np.array(matplotlib.colors.to_rgb(coul))
            cols = np.clip(base[None, :] * i[:, None], 0, 1)
            tout.append(v)
            ax.add_collection3d(Poly3DCollection(tri, facecolors=cols, edgecolor="none"))
        v = np.vstack(tout)
        c = (v.max(0) + v.min(0)) / 2; r = (v.max(0) - v.min(0)).max() / 2 + 1
        ax.set_xlim(c[0] - r, c[0] + r); ax.set_ylim(c[1] - r, c[1] + r); ax.set_zlim(c[2] - r, c[2] + r)
        ax.set_box_aspect((1, 1, 1))
        ax.view_init(el, az)
        ax.set_title(titre); ax.set_axis_off()
    fig.tight_layout()
    fig.savefig(chemin, dpi=110)


def main():
    if not verifier():
        print("!! cotes incompatibles : revoir les paramètres")
    b, c, m = boitier(), couvercle(), molette()
    for nom, p in (("boitier", b), ("couvercle", c), ("molette", m)):
        for ext in ("step", "stl"):
            cq.exporters.export(p, os.path.join(HERE, "instrument_%s.%s" % (nom, ext)))
    gris, bleu = "#b8c4d2", "#7f9cc0"
    z_molette = TIGE - (H_MOLETTE - 1.2)              # la molette coiffe le bout de l'axe
    m_haut = m.translate((0, Y_POT_HAUT, z_molette))
    m_bas = m.translate((0, Y_POT_BAS, z_molette))
    rendu([("Face avant", [(b, gris), (m_haut, bleu), (m_bas, bleu)], 90, -90),
           ("3/4 avant", [(b, gris), (m_haut, bleu), (m_bas, bleu)], 35, -60),
           ("Arrière, couvercle retiré", [(b, gris)], -90, -90),
           ("Coupe verticale (X > 0 retiré)", [(b.cut(boite(40, 0, 80, 80, -60, 20)), gris),
                                               (m_haut, bleu), (m_bas, bleu)], 0, 0),
           ("Couvercle, côté intérieur", [(c, gris)], 90, -90)],
          os.path.join(HERE, "instrument_apercu.png"))
    print("ok")


if __name__ == "__main__":
    main()
