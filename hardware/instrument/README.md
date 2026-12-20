# Boîtier du faux instrument (format 2¼")

Généré par `cad_instrument.py` (CadQuery). Toutes les cotes sont en tête du script.

| Fichier | Pièce | Impression |
|---|---|---|
| `instrument_boitier.stl` / `.step` | boîtier (bouchon Ø 56,3 + platine 66 × 66 + corps 38 mm) | face avant sur le plateau, **supports depuis le plateau** sous la platine (anneau de 3 mm autour du bouchon) |
| `instrument_couvercle.stl` / `.step` | couvercle arrière (sortie du câble F6, ancrage de collier, logement du buzzer) | à plat, face gravée sur le plateau |
| `instrument_molette.stl` / `.step` | molette pour axe Ø 6 (× 2) | dessus en bas |

## Montage

- **Panneau du simulateur** : trou Ø 57 et 4 trous pour vis M3 aux coins d'un carré de 47,6 mm (déjà percés). Le bouchon remplit le trou et affleure la face du panneau (3 mm).
- **Inserts M3 à chaud** : 4 à l'avant (vis du panneau), 4 à l'arrière (couvercle). Trous Ø 4,0, profondeur 6.
- **Écran** : verre contre la face, 4 ergots dans les trous du circuit (chauffer la pointe ou colle chaude). La zone affichée est centrée sur la fenêtre.
- **Potentiomètres** (haut = RÉGLAGE, bas = SÉLECTEUR) : canon M7 à travers la face (3 mm), écrou devant, puis molette.
- **Boutons** (gauche = VALIDER, droite = RETOUR) : poussoir Ø 3,4 à travers la face amincie à 1,5 mm, corps collé à la colle chaude.
- Jeu de montage : 0,35 mm partout (`JEU`).

## Cotes à confirmer (hypothèses de la v1)

- Corps vert des potentiomètres vu de face : **12 × 12 mm** (`POT_CORPS_L/H`). C'est la cote qui place les molettes.
- Bord haut du circuit de l'écran → haut du verre : **5,5 mm** (`VERRE_HAUT`, estimé sur photo).
- Diamètre du câble F6 : **7 mm** (`D_CABLE`), buzzer Ø 12 × 9,5 (`D_BUZZER`).
- Serrage des molettes sur l'axe moleté : alésage Ø 6,1 (`D_AXE_MOLETTE`, faire un essai).
