"""
Routage automatique avec Freerouting.

Étapes : export Specctra (.dsn) -> Freerouting (sans interface) -> import (.ses)
-> remplissage des plans de masse -> sauvegarde.
Une copie du PCB d'origine est gardée dans xlr_shield.kicad_pcb.avant-routage.

Usage (Python de KiCad 9) :
  python.exe autoroute.py <java.exe> <freerouting.jar> [passes]
"""
import os
import shutil
import subprocess
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
PCB = os.path.join(ROOT, "xlr_shield.kicad_pcb")


def main():
    java, jar = sys.argv[1], sys.argv[2]
    passes = sys.argv[3] if len(sys.argv) > 3 else "40"
    work = os.path.join(ROOT, "production", "autoroute")
    os.makedirs(work, exist_ok=True)
    dsn, ses = os.path.join(work, "xlr_shield.dsn"), os.path.join(work, "xlr_shield.ses")

    board = pcbnew.LoadBoard(PCB)
    if len(board.GetTracks()) > 0 and "--force" not in sys.argv:
        sys.exit("Le PCB contient déjà des pistes : --force pour router par-dessus.")
    shutil.copyfile(PCB, PCB + ".avant-routage")
    assert pcbnew.ExportSpecctraDSN(board, dsn), "export DSN impossible"
    print("DSN exporté :", dsn)

    cmd = [java, "-jar", jar, "-de", dsn, "-do", ses, "-mp", passes, "--gui.enabled=false"]
    print(" ".join(cmd))
    subprocess.run(cmd, check=True, cwd=work)
    assert os.path.exists(ses), "Freerouting n'a pas produit de .ses"

    board = pcbnew.LoadBoard(PCB)
    assert pcbnew.ImportSpecctraSES(board, ses), "import SES impossible"
    pcbnew.SaveBoard(PCB, board)
    board = pcbnew.LoadBoard(PCB)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(PCB, board)
    print("PCB routé :", PCB, "-", len(board.GetTracks()), "segments/vias")


if __name__ == "__main__":
    main()
