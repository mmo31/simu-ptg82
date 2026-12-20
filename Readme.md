# Simulateur planeur PTG 82 — digitalisation des commandes de vol (ASK-21)

Projet du club **PTG 82 (Planeurs Tarn et Garonne)** : transformer les commandes d'un vrai fuselage d'ASK-21
(manche, palonnier, aérofreins, largage) en **joystick USB** pour un simulateur de vol (Condor, etc.).

**Tout est libre et disponible dans ce dépôt** : https://github.com/mmo31/simu-ptg82
— plans 3D, pièces à imprimer, carte électronique, code des deux calculateurs et documentation.

## 📘 Par où commencer

| Je veux… | Document |
|---|---|
| Tout comprendre, utiliser et fabriquer (un seul PDF) | [doc/ptg82_documentation_complete.pdf](doc/ptg82_documentation_complete.pdf) |
| Fabriquer et câbler le boîtier principal | [doc/ptg82_montage_cablage.pdf](doc/ptg82_montage_cablage.pdf) |
| Utiliser le simulateur (mise en service, calibration, dépannage) | [doc/ptg82_manuel_utilisation.pdf](doc/ptg82_manuel_utilisation.pdf) |
| Fabriquer le faux instrument | [doc/ptg82_fabrication_instrument.pdf](doc/ptg82_fabrication_instrument.pdf) |
| Fabriquer et câbler les capteurs des commandes (« digitaliseurs ») | [doc/ptg82_digitaliseurs.pdf](doc/ptg82_digitaliseurs.pdf) |
| Voir ce qui reste à faire | [BACKLOG.md](BACKLOG.md) |

Les PDF sont générés par [doc/src/gen_docs.py](doc/src/gen_docs.py) (Python + reportlab) ; écrans de l'instrument par [doc/src/gen_ecrans.py](doc/src/gen_ecrans.py) ; images dans [doc/img/](doc/img/). La documentation complète contient une table des matières et, en annexe, la structure de ce dépôt.

## ✈️ Le système en bref

```
 Capteurs du fuselage ──câble réseau + fiches XLR 5──▶ Boîtier principal ──USB──▶ PC (joystick)
                                                      (Arduino Leonardo
                                                       + shield XLR)
                                                            ▲  liaison série (F6)
                                                            ▼
                                                      Faux instrument (RP2040-Zero + écran OLED)
```

| Fiche | Commande | Capteur | Entrée Leonardo | Axe joystick |
|:---:|---|---|---|---|
| F1 / J1 | Profondeur | Potentiomètre linéaire 10 cm, 10 kΩ | A0 | X |
| F2 / J2 | Gauchissement | Potentiomètre linéaire 10 cm, 10 kΩ | A1 | RX |
| F3 / J3 | Palonnier | Encodeur incrémental E38S6G5 (courroie GT2 sur V-slot) | D2 / D3 | Y |
| F4 / J4 | Aérofreins | Encodeur incrémental E38S6G5 (train épicycloïdal ×5) | D7 / D8 | Z |
| F5 / J5 | Largage | Fin de course d'imprimante 3D | D4 | bouton 1 |
| F6 / J6 | Faux instrument | RP2040-Zero, liaison série 38 400 bauds | D0 / D1 | — |
| F7, F8 | Réserves | — | A2 à A5 | — |

Les deux encodeurs sont des **E38S6G5** (Ø 38 mm, axe 6 mm), mais pas de la même résolution (nombre de points par tour) : sans importance, la calibration relève la course de chacun.

Convention de toutes les fiches XLR : **broche 1 = GND**, **broche 2 = +5 V**, **broches 3 et 4 = signaux**.

## 🗂️ Contenu du dépôt

### Électronique — boîtier principal
- [hardware/kicad/](hardware/kicad/) : **shield XLR** pour Leonardo sous KiCad (schéma, PCB, modèles 3D) — voir son [README](hardware/kicad/README.md).
- [hardware/achats.md](hardware/achats.md), [hardware/bom-lcsc.md](hardware/bom-lcsc.md), [hardware/mouser_panier.csv](hardware/mouser_panier.csv) : nomenclature et achats.
- [hardware/xlr-shield-plan.md](hardware/xlr-shield-plan.md), [hardware/xlr-shield-netlist.csv](hardware/xlr-shield-netlist.csv) : plan et netlist du shield.
- [hardware/pcb-placement-guide.md](hardware/pcb-placement-guide.md), [hardware/drc-validation-checklist.md](hardware/drc-validation-checklist.md), [hardware/easyeda-projet-guide.md](hardware/easyeda-projet-guide.md) : guides de conception.

### Pièces imprimées 3D
- [hardware/boitier/](hardware/boitier/) : **boîtier principal** — pièces `.stl` à imprimer, `.step`, couvercle acrylique `.dxf`, design Fusion [ptg82_boitier.f3d](hardware/boitier/fusion/ptg82_boitier.f3d), générateur [cad_boitier.py](hardware/boitier/cad_boitier.py) — voir son [README](hardware/boitier/README.md).
- [hardware/instrument/](hardware/instrument/) : **boîtier du faux instrument** (`.stl` / `.step`, générateur [cad_instrument.py](hardware/instrument/cad_instrument.py)) — voir son [README](hardware/instrument/README.md).
- [hardware/commandes/](hardware/commandes/) : **capteurs des commandes de vol** (mécanique et câblage de chaque axe) — voir son [README](hardware/commandes/README.md).

### Logiciel
- [controler/](controler/) : firmware de l'**Arduino Leonardo** (joystick USB).
  - [controler-with-calibration.ino](controler/controler-with-calibration.ino) : version avec calibration mémorisée en EEPROM.
  - [controler.ino](controler/controler.ino) : version simple, sans calibration.
  - [test_liaison_leonardo/](controler/test_liaison_leonardo/) : test de la liaison avec l'instrument.
  - ⚠️ Ces firmwares lisent encore l'encodeur des aérofreins sur D0/D1 : à passer sur **D7/D8** pour le shield (voir [BACKLOG.md](BACKLOG.md)).
- [instrument/](instrument/) : programmes du **faux instrument** (RP2040-Zero). Chaque dossier contient le `.ino` et le `.uf2` prêt à copier sur la carte.
  - [test_ecran](instrument/test_ecran/), [test_potars](instrument/test_potars/), [test_buzzer](instrument/test_buzzer/), [test_cablage](instrument/test_cablage/) : tests du matériel ;
  - [test_liaison](instrument/test_liaison/) : liaison avec la Leonardo, pages COMMANDES / LIAISON / VERSIONS / DEBUG, calibration guidée, animation de démarrage.
  - Protocole série commun : [protocole.h](instrument/test_liaison/protocole.h) (décrit dans la partie A de la doc complète).

Bibliothèques Arduino : `Joystick` (MHeironimus, archive fournie dans `controler/`), `Encoder` (Paul Stoffregen), `U8g2` (instrument).

## 🛠️ Calibration (firmware `controler-with-calibration.ino`)

1. Maintenir le bouton **5 secondes** pour entrer en calibration.
2. Amener chaque commande d'une butée à l'autre.
3. Relâcher, puis faire **un appui court** pour enregistrer (EEPROM).

Avec le faux instrument, la calibration est guidée à l'écran (page COMMANDES). Détails dans le
[manuel d'utilisation](doc/ptg82_manuel_utilisation.pdf).

## Contact

Projet associatif du club PTG 82. Questions, améliorations : ouvrir une *issue* sur
https://github.com/mmo31/simu-ptg82/issues.
