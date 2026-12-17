# Boîtier imprimé 3D

## Pièces (générées par `cad_boitier.py`, en `.step` et `.stl`)

| Pièce | Impression | Rôle |
|---|---|---|
| `boitier_fond` | à plat, plancher sur le plateau | plancher, parois gauche et haute, 5 colonnes shield, 4 plots Leonardo, passage micro-USB, découpe large (15 × 14 mm) pour le jack d'alimentation |
| `boitier_facade` | debout sur sa tranche basse | façade en L des 8 XLR : trou rond Ø22,8, encoche du levier, 2 trous de collerette par connecteur |
| `boitier_couvercle` | à plat | 8 vis M3, accès au bouton SW1 (Ø10), trou de LED |

Gravures : fonction sous chaque XLR (PROFONDEUR F1, GAUCHISSEMENT F2, PALONNIER F3, AÉROFREINS F4, LARGAGE F5, INSTRUMENT F6, RÉSERVE 1 F7, RÉSERVE 2 F8) « USB » et « ALIM » sous les passages de la Leonardo, « PTG 82 » sur chaque face et sur le couvercle.

Export Fusion 360 du design complet (shield équipé, Leonardo, 3 pièces du boîtier) : `fusion/ptg82_boitier.f3d` (Fichier → Ouvrir dans Fusion).

Montage : façade vissée sur les 8 XLR → ensemble posé dans le fond (languette de 1,2 × 2 mm sous la façade et à ses 2 bouts, glissée par le dessus dans la rainure du fond, jeu 0,15 mm par côté) → shield vissé sur les colonnes → couvercle.
Vis : M3 auto-taraudeuses (avant-trous Ø2,6) ; collerettes Neutrik : vis auto-taraudeuses ~2,9 mm.

## Fichiers 3D (dans `hardware/kicad/3d/`)

| Fichier | Contenu |
|---|---|
| `NC5FAH.stp` | Modèle officiel Neutrik (neutrik.com) |
| `NC5FAH_kicad.step` | Le même, recalé sur l'empreinte KiCad (broches vérifiées) |
| `shield_equipe.step` | Shield complet : PCB, CMS, 8 XLR, SW1 |
| `ptg82_assemblage.step` | Shield + barrettes empilables + Leonardo (encombrement, écart mesuré 10,9 mm) |

Repère : origine = pin 1 de la rangée power/analog de l'Arduino, Z = 0 sous le shield.

## Créer le design Fusion

Fusion > Utilitaires > **Scripts et compléments** > « + » (Mes scripts) > choisir le dossier
`hardware/boitier/fusion/ptg82_boitier_import`, puis **Exécuter**.
Le script crée le design « ptg82 boitier » dans le projet actif, importe l'assemblage
et ajoute les paramètres utilisateur (épaisseur de paroi, jeu, écart Leonardo/shield…).

Variante sans script : Fusion > Fichier > Ouvrir > `ptg82_assemblage.step`.

## Régénérer les STEP

```
"C:/Program Files/KiCad/9.0/bin/python.exe" kicad/scripts/export_step.py
cqenv/Scripts/python -I kicad/scripts/cad_xlr_model.py      # seulement si NC5FAH.stp change
cqenv/Scripts/python -I kicad/scripts/cad_assembly.py 10.9  # écart Leonardo/shield en mm (mesuré)
```
`cqenv` = environnement Python avec CadQuery (`pip install cadquery`).
