# Boîtier imprimé 3D

## Pièces (générées par `cad_boitier.py`, en `.step` et `.stl`)

| Pièce | Impression | Rôle |
|---|---|---|
| `boitier_fond` | à plat, plancher sur le plateau | plancher, parois gauche et haute, 5 colonnes shield, 4 plots Leonardo, passage micro-USB, découpe large (15 × 14 mm) pour le jack d'alimentation |
| `boitier_facade` | debout sur sa tranche basse | façade en L des 8 XLR : trou rond Ø22,8, encoche du levier, 2 trous de collerette par connecteur |
| `boitier_couvercle` | à plat | 8 vis M3, accès au bouton SW1 (Ø10), trou de LED |

Gravures : fonction sous chaque XLR (PROFONDEUR F1, GAUCHISSEMENT F2, PALONNIER F3, AÉROFREINS F4, LARGAGE F5, INSTRUMENT F6, RÉSERVE 1 F7, RÉSERVE 2 F8) « USB » et « ALIM » sous les passages de la Leonardo, « PTG 82 » sur chaque face et sur le couvercle.

Export Fusion 360 du design complet (shield équipé, Leonardo, 3 pièces du boîtier) : `fusion/ptg82_boitier.f3d` (Fichier → Ouvrir dans Fusion).

Montage : façade vissée sur les 8 XLR → ensemble posé dans le fond (languette de 1,2 × 2 mm sous la façade et à ses 2 bouts, glissée par le dessus dans la rainure du fond, large de 2,2 mm : jeu 0,15 mm côté extérieur, 0,85 mm côté intérieur) → shield vissé sur les colonnes → couvercle.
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

## Variante : couvercle en acrylique transparent (découpe laser)

`dxf_couvercle.py` génère le plan 2D du couvercle (mêmes cotes que `boitier_couvercle`, 175,9 × 139,1 mm, échelle 1:1, mm), plus la plaque en 3D (`.stl` et `.obj`, 3 mm d'épaisseur, gravure de 0,3 mm), pour les services qui demandent un modèle 3D :

- `couvercle_acrylique.dxf` : gravure « PTG 82 » sur le dessus.
- `couvercle_acrylique_miroir.dxf` : tout le dessin en miroir (le `.stl` / `.obj` correspondant est la plaque montée, texte creusé dans la face inférieure). On grave la face posée sur le lit du laser puis on retourne la plaque : le texte est dessous, lisible au travers et protégé des rayures.

Pour les sites de découpe en ligne qui n'acceptent qu'une seule forme : `couvercle_acrylique_decoupe.dxf` (DXF R12, un seul calque : contour + 10 trous, sans gravure ni cartouche) et `couvercle_acrylique_contour.dxf` (contour seul, les trous étant alors commandés avec l'option de perçage du site). Positions des trous depuis le coin bas-gauche (mm) :

| X | Y | Ø | |
|---|---|---|---|
| 3,0 | 136,1 | 3,4 | vis |
| 90,3 | 136,1 | 3,4 | vis |
| 172,2 | 136,1 | 3,4 | vis |
| 3,0 | 67,7 | 3,4 | vis |
| 172,2 | 66,7 | 3,4 | vis |
| 3,0 | 3,8 | 3,4 | vis |
| 80,5 | 3,8 | 3,4 | vis |
| 172,2 | 3,8 | 3,4 | vis |
| 96,7 | 114,3 | 10,0 | accès SW1 |
| 98,4 | 124,5 | 3,2 | LED (facultatif) |

⚠ Les trous de vis sont à 1,3–2 mm du bord (bord du trou), ce qui est fragile en acrylique : ne pas serrer fort, et vérifier la distance minimale au bord acceptée par le découpeur.

Calques (fichiers complets) : `DECOUPE` (rouge, contour + 8 trous Ø3,4 + SW1 Ø10 + LED Ø3,2), `GRAVURE` (bleu, contours du texte, à graver en remplissage), `INFO` (cartouche, à ne pas usiner).
Matière : PMMA **coulé** (extrudé : bords moins nets, se fissure plus facilement) de 3 mm. Les vis M3 × 8 conviennent toujours ; ne pas les serrer fort, sinon l'acrylique se fissure autour des trous (une rondelle nylon aide).
