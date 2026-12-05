"""
Exporte un gabarit imprimable en 3D (STL) du shield, pour vérifier les dimensions
avec les vrais composants avant de commander le PCB.

- contour exact de la carte, tous les trous des composants traversants + trous de fixation
- épaisseur portée à 2 mm (plus rigide que 1,6 mm)
- trous agrandis de HOLE_COMP mm pour compenser le rétrécissement des trous en FDM
Génère aussi la version exacte (1,6 mm, trous réels) pour comparaison.

Usage : "C:/Program Files/KiCad/9.0/bin/python.exe" export_gauge.py
"""
import os
import subprocess
import tempfile

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
PCB = os.path.join(ROOT, "xlr_shield.kicad_pcb")
OUT = os.path.join(ROOT, "production", "impression3d")
CLI = r"C:/Program Files/KiCad/9.0/bin/kicad-cli.exe"

THICKNESS = 2.0
HOLE_COMP = 0.4


def export(src, name):
    out = os.path.join(OUT, name)
    subprocess.run([CLI, "pcb", "export", "stl", "--board-only", "--force", "-o", out, src],
                   check=True, stdout=subprocess.DEVNULL)
    print("écrit :", out)


def main():
    os.makedirs(OUT, exist_ok=True)
    export(PCB, "shield_exact_1.6mm.stl")

    b = pcbnew.LoadBoard(PCB)
    b.GetDesignSettings().SetBoardThickness(pcbnew.FromMM(THICKNESS))
    # (pistes et vias ignorées : l'export --board-only ne perce pas les vias)
    comp = pcbnew.FromMM(HOLE_COMP)
    for fp in b.GetFootprints():
        for pad in fp.Pads():
            d = pad.GetDrillSize()
            if d.x <= 0:
                continue
            nd = pcbnew.VECTOR2I(d.x + comp, d.y + comp)
            s = pad.GetSize()
            pad.SetSize(pcbnew.VECTOR2I(max(s.x, nd.x + comp), max(s.y, nd.y + comp)))
            pad.SetDrillSize(nd)
    tmp = os.path.join(tempfile.mkdtemp(), "gabarit.kicad_pcb")
    pcbnew.SaveBoard(tmp, b)
    export(tmp, "shield_gabarit_impression_2mm.stl")


if __name__ == "__main__":
    main()
