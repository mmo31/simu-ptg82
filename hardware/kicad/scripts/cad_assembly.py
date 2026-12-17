"""
Assemblage 3D pour la CAO du boîtier : shield équipé + barrettes + Arduino Leonardo.

Entrées : 3d/shield_equipe.step (export_step.py).
Sortie  : 3d/ptg82_assemblage.step, avec un composant nommé par sous-ensemble
          (import direct dans Fusion : Fichier > Ouvrir, ou script fusion_import.py).

Repère (identique au STEP du shield) :
  origine = pin 1 de la rangée power/analog de l'Arduino (empreinte ARD1),
  X vers la droite (le long des barrettes), Y vers le bord des broches digitales,
  Z vers le haut, face inférieure du shield en Z = 0, face supérieure en Z = 1,6.

La Leonardo est un ENCOMBREMENT simplifié (carte, barrettes, jack, micro-USB, ICSP,
microcontrôleur, bouton reset) aux cotes du format Uno R3 : suffisant pour le boîtier,
à vérifier au pied à coulisse pour le micro-USB et le jack.

Usage : cqenv/Scripts/python -I cad_assembly.py [ecart_mm]
  ecart_mm = distance entre la face SUPÉRIEURE de la Leonardo et la face INFÉRIEURE du shield
             (défaut 10.9, mesuré ; 22.6 avec une rangée de rehausse).
"""
import os
import sys

import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
D3 = os.path.normpath(os.path.join(HERE, "..", "3d"))
SHIELD = os.path.join(D3, "shield_equipe.step")
OUT = os.path.join(D3, "ptg82_assemblage.step")

PCB_T = 1.6
SOCKET_H = 8.5        # hauteur d'un corps de barrette femelle
INSERT_GAP = 2.8      # jeu entre deux étages de barrettes (broches non enfoncées à fond)
ECART = float(sys.argv[1]) if len(sys.argv) > 1 else 10.9   # mesuré sur le montage réel (17/12/2026)
RISER = ECART > SOCKET_H + INSERT_GAP + 1   # une rangée de rehausse est-elle présente ?

# Rangées de barrettes : (x premier pad, x dernier pad, y)
HEADERS = [(0.0, 17.78, 0.0), (22.86, 35.56, 0.0),            # power, analog
           (-9.14, 13.72, 48.26), (17.78, 35.56, 48.26)]      # digital
LEO_HOLES = [(-12.70, 48.26), (-13.97, 0.0), (38.10, 33.02), (38.10, 5.08)]


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane().box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def headers(z0, h):
    w = None
    for xa, xb, y in HEADERS:
        b = box(xa - 1.27, xb + 1.27, y - 1.27, y + 1.27, z0, z0 + h)
        w = b if w is None else w.union(b)
    return w


def leonardo(top):
    z0 = top - PCB_T
    pcb = box(-27.94, 40.64, -2.54, 50.80, z0, top)
    for x, y in LEO_HOLES:
        pcb = pcb.cut(cq.Workplane().circle(1.6).extrude(PCB_T).translate((x, y, z0)))
    parts = {
        "PCB": (pcb, "DARKGREEN"),
        "Barrettes": (headers(top, SOCKET_H), "BLACK"),
        "Jack_DC": (box(-29.84, -16.51, 0.63, 9.52, top, top + 11.0), "BLACK"),
        "Micro_USB": (box(-29.20, -22.00, 31.50, 39.50, top, top + 3.0), "GRAY"),
        "ICSP": (box(34.42, 39.50, 21.59, 29.21, top, top + 8.5), "BLACK"),
        "ATmega32U4": (box(7.0, 17.0, 19.0, 29.0, top, top + 1.2), "GRAY"),
        "Reset": (box(-24.0, -18.0, 44.0, 47.5, top, top + 2.5), "GRAY"),
    }
    return parts


def main():
    asm = cq.Assembly(name="ptg82_simu")
    asm.add(cq.importers.importStep(SHIELD), name="Shield_equipe")  # couleurs KiCad conservées
    asm.add(headers(PCB_T, SOCKET_H), name="Barrettes_empilables_shield", color=cq.Color("BLACK"))
    leo_top = -ECART
    if RISER:
        riser_z = leo_top + SOCKET_H + INSERT_GAP
        asm.add(headers(riser_z, SOCKET_H), name="Barrettes_rehausse", color=cq.Color("BLACK"))
    leo = cq.Assembly(name="Arduino_Leonardo")
    for name, (shape, color) in leonardo(leo_top).items():
        leo.add(shape, name=name, color=cq.Color(color))
    asm.add(leo)
    asm.export(OUT)
    bb = asm.toCompound().BoundingBox()
    print("écart Leonardo/shield = %.1f mm, rehausse = %s" % (ECART, "oui" if RISER else "non"))
    print("écrit :", OUT)
    print("encombrement X[%.1f,%.1f] Y[%.1f,%.1f] Z[%.1f,%.1f]  ->  %.1f x %.1f x %.1f mm"
          % (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax,
             bb.xlen, bb.ylen, bb.zlen))


if __name__ == "__main__":
    main()
