"""
Export STEP du shield équipé (PCB + CMS + 8 XLR Neutrik + SW1), pour la CAO du boîtier.

- remplace le modèle 3D KiCad des XLR par le modèle officiel Neutrik recalé
  (3d/NC5FAH_kicad.step, généré par cad_xlr_model.py) ;
- origine du STEP = origine de l'empreinte Arduino (pin 1 de la rangée power/analog),
  pour que la Leonardo (cad_assembly.py) se place sans calcul.
Le PCB routé n'est pas modifié (copie temporaire).

Usage : "C:/Program Files/KiCad/9.0/bin/python.exe" export_step.py
"""
import os
import subprocess
import tempfile

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
PCB = os.path.join(ROOT, "xlr_shield.kicad_pcb")
XLR_MODEL = os.path.join(ROOT, "3d", "NC5FAH_kicad.step").replace("\\", "/")
OUT = os.path.join(ROOT, "3d", "shield_equipe.step")
CLI = r"C:/Program Files/KiCad/9.0/bin/kicad-cli.exe"


def main():
    b = pcbnew.LoadBoard(PCB)
    origin = None
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        if ref == "ARD1":
            p = fp.GetPosition()
            origin = (pcbnew.ToMM(p.x), pcbnew.ToMM(p.y))
        if ref.startswith("J"):
            models = fp.Models()
            models.clear()
            m = pcbnew.FP_3DMODEL()
            m.m_Filename = XLR_MODEL
            models.append(m)
    tmp = os.path.join(tempfile.mkdtemp(), "shield_step.kicad_pcb")
    pcbnew.SaveBoard(tmp, b)
    r = subprocess.run([CLI, "pcb", "export", "step", "--force", "--subst-models",
                    "--user-origin", "%.3fx%.3fmm" % origin, "-o", OUT, tmp], capture_output=True, text=True)
    # code 2 = avertissements (empreintes sans modèle 3D, ex. ARD1) : le fichier est écrit
    if not os.path.exists(OUT):
        raise SystemExit("export STEP impossible")
    for line in r.stdout.splitlines() + r.stderr.splitlines():
        if "rror" in line or "arn" in line or "not" in line.lower():
            print(" ", line)
    print("écrit :", OUT, "- origine = ARD1", origin)


if __name__ == "__main__":
    main()
