# Projet KiCad — Shield XLR pour Arduino Leonardo

Ouvrir **`xlr_shield.kicad_pro`** avec KiCad 9 ou 10.

> Si tu ouvres le projet avec KiCad 10 et que tu enregistres, les fichiers passent au format 10 et ne s'ouvriront plus avec KiCad 9. Choisis une version et garde-la.

## Contenu

| Fichier | Rôle |
|---|---|
| `xlr_shield.kicad_sch` | Schéma (généré) |
| `xlr_shield.kicad_pcb` | PCB : contour, composants placés, plans de masse. **Pistes à router.** |
| `xlr_shield.pretty/Arduino_Leonardo_Shield.kicad_mod` | Empreinte de shield Leonardo vue de dessus. Celle de la bibliothèque KiCad (`Module:Arduino_UNO_R3`) est en miroir : elle sert à monter une Arduino à l'envers. |
| `scripts/design.py` | **Source unique du câblage** (nets, composants, valeurs, références LCSC) |
| `scripts/gen_sch.py`, `gen_pcb.py`, `gen_project.py` | Générateurs |

## Carte

- 165 × 130 mm, 2 couches. XLR à 32 mm d'entraxe (environ 6 mm entre boîtiers, 12 mm entre fiches). Les règles du projet sont compatibles JLCPCB (isolement et pistes de 0,15 mm minimum).
- La Leonardo est en haut à gauche, sa prise USB dépasse du bord gauche.
- Bord bas : J1 profondeur, J2 gauchissement, J3 palonnier, J4 aérofreins.
- Bord droit : J5 bouton, J6 faux instrument, J7 et J8 réserves.
- Les nets `GND`, `+5V` et `+5V_SENS` sont dans la classe **Power** : les pistes font automatiquement 0,6 mm.
- Sous le shield, des zones interdites (face dessous) se trouvent au-dessus de l'USB, du jack et de l'ICSP de la Leonardo. Pas de cuivre nu à cet endroit.

## Régénérer après une modification de `design.py`

```sh
"C:/Program Files/KiCad/9.0/bin/python.exe" scripts/gen_project.py
"C:/Program Files/KiCad/9.0/bin/python.exe" scripts/gen_sch.py
"C:/Program Files/KiCad/9.0/bin/python.exe" scripts/gen_pcb.py        # refuse d'écraser un PCB déjà routé
```

**Une fois le routage commencé, ne relance plus `gen_pcb.py`.** Après une modification du schéma, utilise dans KiCad *Outils → Mettre à jour le PCB depuis le schéma* (F8).

## Contrôles

```sh
"C:/Program Files/KiCad/9.0/bin/kicad-cli.exe" sch erc xlr_shield.kicad_sch
"C:/Program Files/KiCad/9.0/bin/kicad-cli.exe" pcb drc --schematic-parity xlr_shield.kicad_pcb
```

État au 28/11/2026 :
- ERC : 0 erreur.
- PCB **routé automatiquement** avec Freerouting (`scripts/autoroute.py`) : 0 connexion manquante, 0 erreur DRC, 0 différence avec le schéma.
- 16 avertissements « sérigraphie hors carte » : c'est normal, la collerette des XLR dépasse volontairement du bord.
- La version non routée est gardée dans `xlr_shield.kicad_pcb.avant-routage`.

## Routage automatique (pour le refaire)

Freerouting 2.6 demande **Java 25**. Le Java 8 installé sur la machine ne suffit pas.

```sh
"C:/Program Files/KiCad/9.0/bin/python.exe" scripts/autoroute.py <chemin/java.exe> <chemin/freerouting.jar> 40 --force
```
