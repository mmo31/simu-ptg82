"""
Recale le modèle 3D officiel Neutrik (3d/NC5FAH.stp) dans le repère de l'empreinte KiCad
Jack_XLR_Neutrik_NC5FAH_Horizontal : origine = pad 1, X vers la droite, Y vers le haut
(repère 3D KiCad), Z = normale à la carte, Z = 0 sur la face supérieure du PCB.

Correspondance établie en mesurant les broches du STEP Neutrik (28/11/2026 → 05/12/2026) :
  X_kicad = 17.15 - z_neutrik
  Y_kicad = -(x_neutrik + 3.81)
  Z_kicad = y_neutrik + 12.5        (face d'appui du connecteur à y = -12.5)

Nécessite CadQuery (pas le Python de KiCad) :
  python -m venv cqenv && cqenv/Scripts/python -m pip install cadquery
  cqenv/Scripts/python -I cad_xlr_model.py
"""
import os

import cadquery as cq
from OCP.gp import gp_Trsf, gp_Mat, gp_XYZ

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "3d", "NC5FAH.stp")
DST = os.path.join(HERE, "..", "3d", "NC5FAH_kicad.step")

# Pads de l'empreinte KiCad (repère empreinte : Y vers le bas)
FOOTPRINT_PADS = {"1": (0, 0), "2": (3.815, 3.81), "3": (0, 3.81), "4": (3.815, 10.79),
                  "5": (0, 7.62), "G": (10.17, -4.44)}


def transform():
    t = gp_Trsf()
    t.SetValues(0, 0, -1, 17.15,
                -1, 0, 0, -3.81,
                0, 1, 0, 12.5)
    return t


def main():
    shape = cq.importers.importStep(SRC).val()
    moved = cq.Shape.cast(shape.transformShape(cq.Matrix(transform())).wrapped)
    # Contrôle : chaque broche doit tomber sous un pad
    pins = []
    for f in cq.Workplane().add(moved).faces("%CYLINDER").vals():
        b = f.BoundingBox()
        if b.zmax <= 0.01 and b.zmin < -1 and (b.xmax - b.xmin) < 1.7:
            pins.append((round((b.xmin + b.xmax) / 2, 2), round(-(b.ymin + b.ymax) / 2, 2)))
    pins = sorted(set(pins))
    print("broches (repère empreinte) :", pins)
    for name, (px, py) in FOOTPRINT_PADS.items():
        ok = any(abs(px - x) < 0.85 and abs(py - y) < 0.1 for x, y in pins)  # demi-cylindres
        print("  pad %-2s (%.2f, %.2f) : %s" % (name, px, py, "OK" if ok else "ABSENT"))
    cq.exporters.export(cq.Workplane().add(moved), DST)
    bb = moved.BoundingBox()
    print("écrit :", os.path.normpath(DST))
    print("bbox X[%.2f,%.2f] Y[%.2f,%.2f] Z[%.2f,%.2f]" % (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax))


if __name__ == "__main__":
    main()
