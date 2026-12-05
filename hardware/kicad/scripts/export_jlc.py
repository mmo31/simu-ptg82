"""
Fichiers de fabrication JLCPCB (PCB + assemblage CMS).

Produit dans production/jlcpcb/ :
  - xlr_shield_gerbers.zip : Gerbers 2 couches + perçages (à déposer sur jlcpcb.com)
  - xlr_shield_bom_jlc.csv : BOM au format JLC (Comment, Designator, Footprint, LCSC)
  - xlr_shield_cpl_jlc.csv : placement au format JLC (Designator, Mid X, Mid Y, Layer, Rotation)
Seuls les composants CMS sont dans la BOM / le placement : les XLR, SW1 et
les barrettes Arduino sont soudés à la main.

Usage : "C:/Program Files/KiCad/9.0/bin/python.exe" export_jlc.py
"""
import csv
import os
import shutil
import subprocess
import sys
import zipfile
from collections import OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, ".."))
PCB = os.path.join(ROOT, "xlr_shield.kicad_pcb")
OUT = os.path.join(ROOT, "production", "jlcpcb")
CLI = r"C:/Program Files/KiCad/9.0/bin/kicad-cli.exe"
LAYERS = "F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts"
# Corrections de rotation KiCad -> JLC (à confirmer dans l'aperçu JLC)
ROT_FIX = {"U1": 180, "U2": 180, "U3": 180, "U4": 180}  # SOT-23-6 : pin 1 inversée chez JLC (vérifié 28/11/2026)


def run(*args):
    subprocess.run([CLI, *args], check=True, stdout=subprocess.DEVNULL)


def main():
    gdir = os.path.join(OUT, "gerbers")
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(gdir, exist_ok=True)  # rmtree peut échouer si OneDrive verrouille un fichier
    for f in os.listdir(gdir):
        os.remove(os.path.join(gdir, f))

    run("pcb", "export", "gerbers", "--layers", LAYERS, "--subtract-soldermask",
        "-o", gdir + os.sep, PCB)
    run("pcb", "export", "drill", "--format", "excellon", "--excellon-units", "mm",
        "--excellon-separate-th", "--drill-origin", "absolute", "-o", gdir + os.sep, PCB)
    zpath = os.path.join(OUT, "xlr_shield_gerbers.zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(gdir)):
            z.write(os.path.join(gdir, f), f)
    print("écrit :", zpath, "-", len(os.listdir(gdir)), "fichiers")

    # BOM : composants qui ont une référence LCSC
    comps = [c for c in design.build() if c["fields"].get("LCSC")]
    groups = OrderedDict()
    for c in comps:
        key = (c["value"], c["fp"].split(":")[-1], c["fields"]["LCSC"])
        groups.setdefault(key, []).append(c["ref"])
    bom = os.path.join(OUT, "xlr_shield_bom_jlc.csv")
    with open(bom, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC"])
        for (val, fp, lcsc), refs in groups.items():
            w.writerow([val, ",".join(refs), fp, lcsc])
    print("écrit :", bom, "-", len(groups), "lignes,", len(comps), "composants")

    # Placement
    raw = os.path.join(OUT, "pos_kicad.csv")
    run("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both",
        "-o", raw, PCB)
    wanted = {c["ref"] for c in comps}
    cpl = os.path.join(OUT, "xlr_shield_cpl_jlc.csv")
    n = 0
    with open(raw, encoding="utf-8") as fi, open(cpl, "w", newline="", encoding="utf-8") as fo:
        w = csv.writer(fo)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for row in csv.DictReader(fi):
            ref = row["Ref"]
            if ref not in wanted:
                continue
            rot = (float(row["Rot"]) + ROT_FIX.get(ref, 0)) % 360
            layer = "Top" if row["Side"].lower().startswith("top") else "Bottom"
            w.writerow([ref, row["PosX"] + "mm", row["PosY"] + "mm", layer, "%g" % rot])
            n += 1
    os.remove(raw)
    print("écrit :", cpl, "-", n, "composants")
    if n != len(wanted):
        sys.exit("ATTENTION : %d composants dans la BOM mais %d placés" % (len(wanted), n))


if __name__ == "__main__":
    main()
