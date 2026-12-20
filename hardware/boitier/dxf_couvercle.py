"""
Plan de découpe laser du couvercle en acrylique (PMMA coulé transparent) -> couvercle_acrylique.dxf
+ modèle 3D de la plaque (épaisseur EPAISSEUR, gravure GRAVURE_LASER) -> couvercle_acrylique.stl / .obj

Même géométrie que boitier_couvercle (cad_boitier.py), vue de dessus, en mm, origine au coin bas-gauche.
Calques :
  DECOUPE  (rouge) : contour + 8 trous de vis Ø3,4 + accès SW1 Ø10 + trou de LED Ø3,2 -> couper
  GRAVURE  (bleu)  : « PTG 82 » en contours fermés -> graver (remplissage / raster)
  INFO     (gris)  : cartouche, ne pas usiner

Usage : cqenv/Scripts/python -I dxf_couvercle.py [--miroir]
  Le modèle 3D est la plaque telle que montée (origine au coin bas-gauche, dessus en +Z) ; en --miroir
  la gravure est creusée dans sa face inférieure.
  --miroir : dessin entier en miroir -> couvercle_acrylique_miroir.dxf. On grave la face posée sur le
             lit du laser puis on retourne la plaque : le texte se trouve dessous, lisible au travers et
             protégé des rayures, et les trous retombent à leur place.
"""
import math
import os
import sys

import cadquery as cq
import ezdxf

import cad_boitier as cb

MIROIR = "--miroir" in sys.argv
SORTIE = os.path.join(cb.HERE, "couvercle_acrylique%s.dxf" % ("_miroir" if MIROIR else ""))
EPAISSEUR = 3.0   # PMMA standard ; le couvercle imprimé fait 2,5 mm
GRAVURE_LASER = 0.3


def local(x, y):
    """Repère boîtier -> repère plan (origine au coin bas-gauche).
    En miroir, tout le dessin est retourné : la plaque est usinée à l'envers puis retournée au montage."""
    return (cb.X1 - x if MIROIR else x - cb.X0), y - cb.Y0


def contour_arrondi(msp, w, h, r):
    b = math.tan(math.radians(90) / 4)  # bulge d'un quart de cercle
    pts = [(r, 0, 0), (w - r, 0, b), (w, r, 0), (w, h - r, b), (w - r, h, 0), (r, h, b), (0, h - r, 0), (0, r, b)]
    msp.add_lwpolyline(pts, format="xyb", close=True, dxfattribs={"layer": "DECOUPE"})


def gravure(msp):
    """Faces supérieures des lettres gravées dans le couvercle -> polylignes fermées."""
    for face in cb.gravures_couvercle().faces("+Z").vals():
        for fil in face.Wires():
            pts = []
            for arete in fil.Edges():
                n = 2 if arete.geomType() == "LINE" else 24
                pts += [arete.positionAt(i / n) for i in range(n)]
            xy = [local(p.x, p.y) for p in pts]
            msp.add_lwpolyline(xy, close=True, dxfattribs={"layer": "GRAVURE"})


def plaque():
    """Plaque 3D telle que montée, dans le repère du plan (sans miroir)."""
    w, h = cb.X1 - cb.X0, cb.Y1 - cb.Y0
    p = cq.Workplane().box(w, h, EPAISSEUR, centered=False).edges("|Z").fillet(cb.R_ANGLE)
    trous = [(p_, cb.TROU_PASSAGE) for p_ in cb.VIS_FOND + cb.VIS_FACADE]
    trous += [(cb.SW1_XY, cb.D_SW1), (cb.LED_XY, cb.D_LED)]
    for (x, y), d in trous:
        p = p.cut(cq.Workplane().circle(d / 2).extrude(EPAISSEUR + 2)
                  .translate((x - cb.X0, y - cb.Y0, -1)))
    # Texte lisible depuis le dessus, creusé de GRAVURE_LASER sous z_haut :
    # dans la face supérieure, ou (miroir) dans la face inférieure
    z_haut = GRAVURE_LASER if MIROIR else EPAISSEUR
    cb.GRAVURE, prof = GRAVURE_LASER, cb.GRAVURE
    texte = cb.texte(cb.MARQUE, 16.0, ((cb.X0 + cb.X1) / 2 - cb.X0, (cb.Y0 + cb.Y1) / 2 - 15 - cb.Y0, z_haut),
                     (1, 0, 0), (0, 0, 1), larg_max=110)
    cb.GRAVURE = prof
    return p.cut(texte)


def ecrire_obj(solide, chemin, tol=0.02):
    sommets, triangles = solide.val().tessellate(tol, 0.2)
    with open(chemin, "w", encoding="ascii") as f:
        f.write("# ptg82 Simu - couvercle acrylique, unites mm\no couvercle_acrylique\n")
        f.writelines("v %.4f %.4f %.4f\n" % (v.x, v.y, v.z) for v in sommets)
        f.writelines("f %d %d %d\n" % (a + 1, b + 1, c + 1) for a, b, c in triangles)


def dxf_simple(chemin, avec_trous):
    """DXF minimal pour les sites de découpe en ligne qui refusent plusieurs formes / calques :
    R12, un seul calque, contour = une polyligne fermée (+ trous en cercles), rien d'autre."""
    doc = ezdxf.new("R12")   # R12 n'enregistre pas d'unité : les sites supposent des mm
    msp = doc.modelspace()
    w, h, r = cb.X1 - cb.X0, cb.Y1 - cb.Y0, cb.R_ANGLE
    b = math.tan(math.radians(90) / 4)
    pts = [(r, 0, 0), (w - r, 0, b), (w, r, 0), (w, h - r, b), (w - r, h, 0), (r, h, b), (0, h - r, 0), (0, r, b)]
    msp.add_polyline2d(pts, format="xyb", close=True)
    if avec_trous:
        for (x, y), d in [(p_, cb.TROU_PASSAGE) for p_ in cb.VIS_FOND + cb.VIS_FACADE] +                          [(cb.SW1_XY, cb.D_SW1), (cb.LED_XY, cb.D_LED)]:
            # cercle = 2 demi-arcs en polyligne fermée (certains lecteurs en ligne ignorent les CIRCLE)
            cx, cy = local(x, y)
            msp.add_polyline2d([(cx - d / 2, cy, 1.0), (cx + d / 2, cy, 1.0)], format="xyb", close=True)
    doc.saveas(chemin)
    print(os.path.basename(chemin))


def main():
    doc = ezdxf.new("R2010", setup=True)
    doc.units = ezdxf.units.MM
    doc.layers.add("DECOUPE", color=1)
    doc.layers.add("GRAVURE", color=5)
    doc.layers.add("INFO", color=8)
    msp = doc.modelspace()

    w, h = cb.X1 - cb.X0, cb.Y1 - cb.Y0
    contour_arrondi(msp, w, h, cb.R_ANGLE)
    trous = [(p, cb.TROU_PASSAGE) for p in cb.VIS_FOND + cb.VIS_FACADE]
    trous += [(cb.SW1_XY, cb.D_SW1), (cb.LED_XY, cb.D_LED)]
    for (x, y), d in trous:
        msp.add_circle(local(x, y), d / 2, dxfattribs={"layer": "DECOUPE"})
    gravure(msp)

    lignes = ["ptg82 Simu - couvercle acrylique transparent",
              "PMMA coule %.0f mm - %.1f x %.1f mm - echelle 1:1, unites mm" % (EPAISSEUR, w, h),
              "Rouge DECOUPE : couper / Bleu GRAVURE : graver%s" % (" (texte en miroir, face arriere)" if MIROIR else "")]
    for i, t in enumerate(lignes):
        msp.add_text(t, height=3.0, dxfattribs={"layer": "INFO"}).set_placement((0, -8 - 5 * i))

    doc.saveas(SORTIE)
    print("%s : %.1f x %.1f mm, %d trous" % (os.path.basename(SORTIE), w, h, len(trous)))

    if not MIROIR:
        dxf_simple(os.path.join(cb.HERE, "couvercle_acrylique_decoupe.dxf"), True)
        dxf_simple(os.path.join(cb.HERE, "couvercle_acrylique_contour.dxf"), False)

    p = plaque()
    base = os.path.splitext(SORTIE)[0]
    cq.exporters.export(p, base + ".stl", tolerance=0.02, angularTolerance=0.2)
    ecrire_obj(p, base + ".obj")
    bb = p.val().BoundingBox()
    print("%s.stl / .obj : %.1f x %.1f x %.1f mm, volume %.0f mm3"
          % (os.path.basename(base), bb.xlen, bb.ylen, bb.zlen, p.val().Volume()))


if __name__ == "__main__":
    main()
