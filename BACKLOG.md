# Backlog — Simulateur ASK-21 (interface commandes de vol)

> Ordre de marche : **1. valider le câblage → 2. concevoir et faire fabriquer le PCB → 3. acheter et monter → 4. améliorer le firmware → 5. ajouter l'écran de calibration.**
> On prévoit dès maintenant sur le PCB tout ce dont le logiciel et l'écran auront besoin, pour ne pas devoir refaire une carte.

**Légende des statuts**

| Statut | Signification |
|---|---|
| ✅ Fait | Terminé |
| 🟡 En cours | Commencé |
| ⬜ À faire | Prêt à démarrer |
| ❓ À décider | Il faut d'abord une décision de ta part |
| ⛔ Bloqué | Attend une autre tâche |

---

## Phase 0 — Décisions (toutes prises le 28/11/2026)

| ID | Décision | Statut | Choix retenu |
|---|---|---|---|
| D-01 | Type de connecteur des faisceaux | ✅ Fait | **XLR 5** pour tous les faisceaux, y compris le faux instrument. |
| D-02 | Genre du connecteur sur le PCB | ✅ Fait | **Femelle sur le PCB, mâle sur les câbles**, pour qu'aucune broche sous tension ne soit exposée. Le README dit l'inverse et sera corrigé (DOC-01). |
| D-03 | Rôle des encodeurs | ✅ Fait | **Y = palonnier** (centre + 2 butées) et **Z = aérofreins** (course de rentré à sorti, butées, sans centre). Ça conditionne LOG-03, LOG-04 et LOG-05. |
| D-04 | XLR de réserve | ✅ Fait | **2 XLR de réserve**, avec 2 signaux chacun : J7 (A2 + A4) et J8 (A3 + A5). Chacun accepte un potentiomètre et/ou un bouton. |
| D-05 | Faux instrument (écran + bouton de calibration) | ✅ Fait | **Instrument « intelligent »** : écran avec son propre microcontrôleur (RP2040-Zero), relié par liaison série sur **XLR 5** (J6) : 1 GND, 2 +5V, 3 TX, 4 RX, 5 BTN_CAL. Écran : OLED 1,3" I2C depuis le 20/12/2026 (cf. ECR-01). |
| D-06 | Logiciel de CAO | ✅ Fait | **KiCad 9.** Claude génère le schéma, le placement, les contrôles et les fichiers de fabrication ; tu traces les pistes avec guidage. |
| D-07 | Format de la carte | ✅ Fait | **Shield empilé** sur la Leonardo, agrandi pour accueillir des **trous de fixation au boîtier** (vis M3 dans les coins + près des XLR). |
| D-08 | Broches de l'encodeur Z | ✅ Fait | Déplacé sur **D7 (A, à interruption) et D8 (B)**, pour libérer `Serial1` (D0/D1) au profit du faux instrument. |
| D-09 | Soudure des petits composants | ✅ Fait | **CMS soudés par JLCPCB** (assemblage économique, face avant). Tu soudes toi-même les XLR, les barrettes et le bouton. Il faut donc fournir à JLC un fichier BOM et un fichier de placement (CPL) en plus des Gerber. |
| D-10 | Protection contre l'électricité statique (ESD) | ✅ Fait | **Oui** : 4 puces SRV05-4, qui couvrent les 14 lignes de signal (2 voies libres). |
| D-11 | Bouton de calibration sur la carte | ✅ Fait | **Oui**, en parallèle de celui du faux instrument (D5) : on peut calibrer même sans l'écran. |

---

## Phase 1 — Analyse du câblage

| ID | Tâche | Statut |
|---|---|---|
| CAB-01 | Vérifier la correspondance broches Arduino ↔ firmware ↔ netlist | ✅ Fait |
| CAB-02 | Vérifier la compatibilité électrique des capteurs | ✅ Fait |
| CAB-03 | Vérifier que les nouvelles fonctions (écran, bouton cal.) ne créent pas de conflit de broches | ✅ Fait |
| CAB-04 | Lire l'étiquette réelle des encodeurs (référence complète `E38S6G5-xxxB-G24N` ?) | ⬜ À faire |
| CAB-05 | Mesurer la consommation réelle (encodeurs + écran) pour dimensionner le polyfuse | ⬜ À faire |

### Résultat de l'analyse

**Câblage électrique : bon.** La correspondance A0, A1, D0 à D4 est la même dans le firmware, la netlist CSV et le plan du shield.

| Point vérifié | Verdict | Commentaire |
|---|---|---|
| Potentiomètres sur A0/A1, 5V/GND | ✅ OK | Une résistance série de 220 Ω avant un potentiomètre de 10 kΩ ne gêne pas la mesure. |
| Encodeurs sur D0, D1, D2, D3 | ✅ OK | Ce sont 4 des 5 broches à interruption de la Leonardo (0, 1, 2, 3, 7), comme l'exige la bibliothèque `Encoder`. |
| Encodeurs à collecteur ouvert NPN + `INPUT_PULLUP` | ✅ OK | Les versions `G24N` acceptent 5 à 24 V : en 5 V ça fonctionne. La pull-up interne (20 à 50 kΩ) suffit, avec 220 Ω en série. |
| PPR des encodeurs | ⚠️ À vérifier | Le firmware suppose **200 PPR**. Beaucoup d'E38S6G5 sont des modèles **600 PPR** (voir CAB-04). |
| Bouton sur D4 vers GND, pull-up interne | ✅ OK | La pin 2 (+5V) du XLR F5 est câblée sans être utilisée. On peut la garder pour un bouton lumineux. |
| D0/D1 partagées avec `Serial1` | ✅ OK | On n'utilise que `Serial` (USB), donc pas de conflit. |
| **I2C de la Leonardo = D2/D3** | ⚠️ Conflit | Ce sont les broches de l'encodeur Y. **Aucun périphérique I2C n'est possible** (écran OLED I2C, etc.) → l'écran devra être en **SPI**. |
| **SPI de la Leonardo = connecteur ICSP uniquement** | ⚠️ Piège | Contrairement à l'Uno, MOSI, MISO et SCK ne sont **pas** sur D11, D12 et D13. Le shield doit **reprendre le connecteur ICSP 2x3**. |
| Polyfuse 500 mA | ⚠️ À ajuster | La Leonardo a déjà un polyfuse USB de 500 mA. Avec un fusible identique en aval, c'est celui de la carte qui risque de sauter le premier. Prendre **~300 mA de courant de maintien** : environ 2 × 60 mA d'encodeurs plus ~50 mA d'écran (à confirmer par CAB-05). |
| Blindage des câbles | ⚠️ À préciser | Relier le blindage au GND **côté Arduino uniquement** (pin 1 ou corps du XLR), jamais aux deux bouts, pour éviter une boucle de masse. |

**Erreurs dans les docs** (les corrections sont regroupées en DOC-01) :
- `drc-validation-checklist.md`, phase 7 : « +5V sur pin 1, GND sur pin 2 » → **c'est l'inverse**.
- `pcb-placement-guide.md` et la phase 3 de la checklist : distribution du 5V vers « pin 1 » → **pin 2**.
- `pcb-placement-guide.md` : prendre le 5V sur « `IOREF` ou `5V` » → **la broche `5V` uniquement**.
- `pcb-placement-guide.md` : « largeur 110 mm, comme la Leonardo » et « headers 2x15 » → **faux**. La Leonardo mesure 68,6 × 53,3 mm, avec des barrettes de 10, 8, 6 et 8 broches plus l'ICSP.
- `bom-lcsc.md` : « 1/4 W » en boîtier 0603 → impossible (un 0603 fait 1/10 W). Les références LCSC indiquées **n'ont pas été vérifiées**.
- Les couleurs de fils diffèrent entre le code, le schéma du README et son tableau.

### Affectation des broches proposée (version 2, avec écran et bouton de calibration)

| Broche | Usage | Connecteur |
|---|---|---|
| A0 | Potentiomètre profondeur (X) | J1 XLR |
| A1 | Potentiomètre gauchissement (RX) | J2 XLR |
| D2 / D3 | Encodeur Y | J3 XLR |
| **D7 / D8** | **Encodeur Z** (déplacé : A sur D7 à interruption, B sur D8) | J4 XLR |
| D4 | Bouton joystick #0 | J5 XLR |
| **D1 (TX) / D0 (RX)** | **Liaison série `Serial1` vers le faux instrument** | J6 XLR, pins 3 et 4 |
| **D5** | **Bouton de calibration** | J6 XLR pin 5 + bouton sur le PCB en parallèle |
| A2 / A4 | **Réserve 1** (2 signaux) | J7 XLR, pins 3 et 4 |
| A3 / A5 | **Réserve 2** (2 signaux) | J8 XLR, pins 3 et 4 |
| D6, D9 à D13 | Libres | — |

**J6 faux instrument (XLR 5)** : 1 GND, 2 +5V, 3 TX Leonardo → instrument (pont diviseur 5 V → 3,3 V sur le shield), 4 RX instrument → Leonardo, 5 BTN_CAL.

---

## Phase 2 — Conception du PCB et fichiers pour JLCPCB

### Comment produire les fichiers

**Eagle n'est plus une option** (abandonné par Autodesk en juin 2026). Deux voies possibles :

| | **KiCad 9** (recommandé) | **EasyEDA Pro** |
|---|---|---|
| Prix | Gratuit, open source | Gratuit |
| Avantages | Standard, fichiers lisibles et versionnables dans git, modèle de shield Arduino fourni, plugin JLCPCB | Bibliothèque LCSC intégrée (stock et prix), commande en un clic chez JLCPCB |
| Inconvénients | Courbe d'apprentissage un peu plus longue | Lié à l'écosystème JLC/LCSC, fichiers peu portables |

**Fichiers à envoyer au fabricant** (JLCPCB, PCBWay, Aisler en Europe…) :
1. **Gerber + perçage** (un `.zip`) : c'est le seul envoi nécessaire pour un PCB nu.
2. *(si JLCPCB soude les CMS)* **BOM.csv** (références LCSC) + **CPL.csv** (position et rotation de chaque composant).

Avec KiCad, le plugin **« Fabrication Toolkit »** (gestionnaire de plugins) produit ces trois fichiers en un clic au format JLCPCB. Avec EasyEDA : *Fabrication → PCB Fabrication File (Gerber)* puis *Order*.

**Conseil de fabrication :** XLR, barrettes et connecteurs sont traversants : tu les soudes toi-même. Pour les petits composants, deux options :
- (a) prendre des résistances et un polyfuse **traversants**, et tout souder soi-même (le plus simple) ;
- (b) prendre des CMS en 0805 et faire souder la face avant par JLC (« Economic PCBA »).

### Tâches

| ID | Tâche | Statut | Notes |
|---|---|---|---|
| PCB-01 | Installer KiCad (+ plugin Fabrication Toolkit) | 🟡 En cours | KiCad 9.0.4 et 10.0.8 installés. Les fichiers sont au format KiCad 9, donc ils s'ouvrent dans les deux versions. Le plugin reste à installer (gestionnaire de plugins) avant PCB-12. |
| PCB-02 | Définir le contour de la carte et la position de la Leonardo | ✅ Fait | **165 × 130 mm, XLR à 32 mm d'entraxe** (≈ 6 mm entre boîtiers, ≈ 12 mm entre fiches). Leonardo en haut à gauche, prise USB côté bord gauche. Empreinte de shield dédiée `xlr_shield:Arduino_Leonardo_Shield` en vue de dessus : celle de la bibliothèque KiCad est en miroir, car prévue pour une Arduino montée à l'envers. |
| PCB-03 | Empreintes XLR PCB (horizontales, femelles) | ✅ Fait | Vraies NC5FAH (Mouser) montées à blanc sur le gabarit le 05/12/2026 : perçage et espacement OK. |
| PCB-04 | Schéma : J1 à J8, Leonardo, polyfuse, 13 résistances série, pont diviseur TX, 4 × SRV05-4, bouton de calibration, LED | ✅ Fait | Généré depuis `hardware/kicad/scripts/design.py` (source unique du câblage). |
| PCB-05 | Pont diviseur 5 V → 3,3 V (1 kΩ / 2 kΩ) sur la ligne TX vers l'instrument | ✅ Fait | R14 / R15. |
| PCB-06 | Lancer l'ERC (contrôle du schéma) | ✅ Fait | 0 erreur, 0 avertissement. |
| PCB-07 | Placement des composants | ✅ Fait | 4 XLR capteurs sur le bord bas, J5 à J8 sur le bord droit (entraxe 32 mm), 5 trous M3, zones interdites sous le shield au-dessus de l'USB, du jack et de l'ICSP de la Leonardo. |
| PCB-08 | Routage des pistes | 🟡 En cours | **Routage automatique Freerouting fait** (28/11/2026) : 100 % des connexions, 46 vias, pistes 0,6 mm (alimentation) / 0,25 mm (signaux), plans de masse sur les 2 faces. **Reste une relecture visuelle dans KiCad**, avec retouches éventuelles. Une copie du PCB non routé est gardée (`xlr_shield.kicad_pcb.avant-routage`). |
| PCB-09 | DRC avec les règles JLCPCB | ✅ Fait | 0 erreur, 0 connexion manquante, 0 différence avec le schéma. Restent 16 avertissements « sérigraphie hors carte », normaux (collerette des XLR). |
| PCB-10 | Sérigraphie : nom de chaque XLR, version, rappel du brochage | ✅ Fait | À ajuster après le routage si un texte gêne. |
| PCB-11 | **Gabarit imprimé en 3D** : poser les vrais XLR, la Leonardo et le bouton dessus avant de commander | ✅ Fait | Montage à blanc validé le 05/12/2026 (XLR, SW1, barrettes, Leonardo). Le jack DC de la Leonardo touche le dessous du shield. **Décision du 17/12/2026 : pas de rangée de rehausse**, écart Leonardo/shield mesuré = 10,9 mm (boîtier dimensionné sur cette valeur). |
| PCB-12 | Générer Gerber, perçage, BOM et CPL, puis contrôler avec le visualiseur Gerber de JLC | ✅ Fait | Généré par `scripts/export_jlc.py` dans `production/jlcpcb/` (DRC 0 erreur). Références LCSC complétées : SRV05-4 C85364, polyfuse C18331, LED C2297. Placement vérifié dans l’outil JLC : rotation de 180° ajoutée pour U1 à U4 (SOT-23-6), D1 correcte. |
| PCB-13 | Commander : 5 PCB verts, 2 couches, 1,6 mm, HASL sans plomb ; assemblage CMS sur 5 cartes (Standard, face Top) ; traversants soudés à la main ; port le moins cher | 🟡 Commandé | Commande JLCPCB W2026120518572672 du 05/12/2026 (PCB Y2-9323891A + PCBA), payée 108,84 $ TTC (dont 23,60 $ de port, 22,74 $ de taxes). Fichiers en revue chez JLC ; fabrication 2 jours + assemblage 3 à 4 jours + transport. |
| PCB-14 | Versionner le projet KiCad dans `hardware/kicad/` | ✅ Fait | Scripts de génération dans `hardware/kicad/scripts/`. |

---

## Phase 3 — BOM (éléments à acheter)

> Les références sont des **pistes à valider** (stock, empreinte, prix) au moment de la commande. Je n'ai pas vérifié les numéros LCSC de `bom-lcsc.md`.
> Les quantités sont pour **1 carte** ; il est conseillé de prendre un peu de marge sur les petits composants.

### Carte shield

| Réf. | Désignation | Qté | Exemple de référence | Statut |
|---|---|---|---|---|
| J1 à J8 | Embase XLR 5 broches **femelle**, coudée pour PCB (J1-J5 capteurs, J6 faux instrument, J7-J8 réserve) | 8 | Neutrik **NC5FAH** (ou équivalent moins cher) | ⬜ |
| H1 | Barrettes empilables Arduino (10 + 8 + 6 + 8) | 1 jeu | Kit de barrettes « stacking » pour Uno R3 | ⬜ |
| F1 | Polyfuse ~300 mA de maintien | 1 | Bourns MF-MSMF030 (1812) ou MF-R030 (traversant) | ⬜ |
| R1 à R13 | Résistance 220 Ω en série sur les signaux | 13 | CMS 0805, soudé par JLC | ⬜ |
| R14, R15 | Pont diviseur 5 V → 3,3 V sur la ligne TX vers l'instrument (1 kΩ + 2 kΩ) | 2 | CMS 0805, soudé par JLC | ⬜ |
| U1 à U4 | Protection ESD 4 voies (14 lignes au total) | 4 | SRV05-4 (SOT-23-6), soudé par JLC | ⬜ |
| C1 à C4 | Condensateurs de découplage 100 nF (un par puce ESD) | 4 | 0805 | ⬜ |
| C5 | Condensateur réservoir 10 µF sur le 5V capteurs | 1 | 0805 | ⬜ |
| SW1 | Bouton poussoir de calibration sur la carte (6 × 6 mm) | 1 | | ⬜ |
| D1 + R16 | LED d'alimentation verte + 1 kΩ | 1 | 0805 | ⬜ |
| — | Vis et entretoises M3 | 4 | | ⬜ |

### Câbles et côté cockpit

| Désignation | Qté | Remarque | Statut |
|---|---|---|---|
| Fiche XLR 5 **mâle** pour câble | 6 (+ 2 pour les réserves) | Neutrik NC5MXX ou équivalent | ✅ Déjà en possession |
| Câble blindé 4 conducteurs + blindage | longueur à mesurer | | ⬜ |
| **Écran OLED 1,3" I2C 128 × 64** (« 1.3 IIC V2.2 ») + **RP2040-Zero** | 1 + 1 | Remplace l'écran rond GC9A01, perdu (20/12/2026). Entre dans une découpe d'instrument de 57 mm avec un support imprimé. | ✅ En possession |
| Bouton de calibration en façade (panneau, Ø 12 ou 16 mm) | 1 | à côté de l'écran, câblé sur J6 pin 5 | ⬜ |
| Gaine thermorétractable, repères de couleur par faisceau | — | | ⬜ |

### Déjà en possession (à confirmer)

| Désignation | Statut |
|---|---|
| Arduino Leonardo | ❓ |
| 2 potentiomètres 10 kΩ | ❓ |
| 2 encodeurs E38S6G5 | ❓ |
| Bouton joystick #0 = **largage** : fin de course d'imprimante 3D actionné en butée de la commande, câblé J5 (pin 1 GND, pin 3 D4, contact NO ; pin 2 +5V si module avec LED) | ✅ Monté |

---

## Phase 4 — Montage et tests du PCB

| ID | Tâche | Statut |
|---|---|---|
| MON-01 | Avant soudure : continuité 5V et GND, et absence de court-circuit 5V/GND | ⛔ Bloqué (PCB-13) |
| MON-02 | Souder dans l'ordre : petits composants → barrettes → XLR → J6 | ⛔ |
| MON-03 | Mise sous tension **sans** Leonardo puis **sans** capteurs : vérifier le 5V et la LED | ⛔ |
| MON-04 | Brancher la Leonardo avec le firmware actuel : chaque axe doit bouger dans `joy.cpl` de Windows | ⛔ |
| MON-05 | Fabriquer et tester les 5 faisceaux (continuité broche par broche, repérage couleur) | ⬜ À faire |
| MON-06 | Test d'endurance : 30 min de vol sans saut ni dérive d'axe | ⛔ |

---

## Phase 5 — Améliorations du firmware

| ID | Tâche | Statut | Détail |
|---|---|---|---|
| LOG-01 | **Fusionner** les deux sketches en un seul firmware | ✅ Fait | 21/12/2026 : firmware unique `controler/ptg82_boitier` v1.0 (joystick + calibration + liaison). Garder une option de compilation `#define` pour désactiver la calibration. |
| LOG-02 | Regrouper le brochage et les paramètres dans un `config.h` | ⬜ À faire | Ajouter D5 (bouton de calibration), le brochage de l'écran et les réserves A2/A3. |
| LOG-03 | **Encodeurs : supprimer le retour à 0 après un tour** | ✅ Fait | v1.0 : butées, plus de retour à 0. Aujourd'hui l'axe saute de 1023 à 0 quand on dépasse un tour. Le remplacer par des butées : la valeur reste bloquée à min ou max. |
| LOG-04 | **Encodeurs : recentrer au démarrage** et sur commande | ✅ Fait | v1.0 : compteur à 0 à la mise sous tension ; recentrage par l'instrument (CC,CTR) ou SW1 maintenu 2 s. Un encodeur incrémental perd sa position à chaque mise sous tension. Aujourd'hui l'axe démarre en butée (0). On initialise le compteur au centre (512) en supposant le palonnier au neutre, avec un recentrage par appui sur le bouton. |
| LOG-05 | **Calibration des encodeurs en relatif au centre** | ✅ Fait | v1.0 : courses enregistrées par rapport au zéro (palonnier : de chaque côté du neutre ; aérofreins : depuis rentrés). Les min/max bruts enregistrés en EEPROM sont faux après un redémarrage. Il faut enregistrer une **course** (nombre d'impulsions de part et d'autre du centre) et non des positions absolues. |
| LOG-06 | Calibration du **centre** des potentiomètres et zone morte centrale réglable | ⬜ À faire | Utile si le manche n'est pas mécaniquement centré. |
| LOG-07 | Calibration déclenchée par le **bouton dédié D5**, et non plus par le bouton joystick | ✅ Fait | v1.0 : SW1 (D5) appui court = calibration / enregistrement, appui long = annuler / recentrer. Le bouton #0 reste un bouton de jeu normal. Supprime aussi le défaut « bouton vu enfoncé pendant 5 s ». |
| LOG-08 | Déclarer **1 bouton HID** au lieu de 4 | ✅ Fait | v1.0 : 1 bouton. Ou plus, si d'autres boutons sont prévus. |
| LOG-09 | Inversion d'axe configurable, stockée en EEPROM | ✅ Fait | v1.0 : paramètre INV (1 bit par axe), réglable par le protocole, en EEPROM. |
| LOG-10 | Filtre des potentiomètres : moyenne glissante sur N échantillons + hystérésis | ⬜ À faire | Plus stable que le filtre actuel (moyenne avec la mesure précédente) et sa zone morte de 2. |
| LOG-11 | Augmenter la résolution HID (0 à 4095 ou 16 bits) pour les encodeurs | ⬜ À faire | Les encodeurs donnent plus de 1024 pas utiles. |
| LOG-12 | Mode diagnostic sur le port série USB (`Serial`) : valeurs brutes, PPR mesuré, état de la calibration | ⬜ À faire | |
| LOG-13 | Valider les données EEPROM avec une **somme de contrôle** (CRC) et pas seulement l'identifiant `CAL_MAGIC` | ✅ Fait | v1.0 : CRC 16 sur toute la zone EEPROM (calibration + réglages). |
| LOG-14 | Corriger `PPR` selon la référence réelle des encodeurs | ⛔ Bloqué (CAB-04) | |
| LOG-15 | Ajouter la bibliothèque `Encoder` au dépôt (ou passer à PlatformIO avec les dépendances déclarées) | ⬜ À faire | Seule Joystick est fournie, en zip. |
| LOG-16 | Protocole série Leonardo ↔ faux instrument (trames courtes : valeurs des axes, état de la calibration, commandes) | ✅ Fait | Implémenté dans `ptg82_boitier` et `ptg82_instrument` v1.0, à 38400 bauds (115200 donnait des erreurs). Sur `Serial1` (D0/D1), à 115200 bauds. 20/12/2026 : spécification v1 dans la documentation complète, § A4 (trames texte `$TYPE,...*CS`, messages HI, AX, ST, CL, PR, OK/ER, CC, PG/PS, KA). Reste à implémenter des deux côtés. |
| LOG-17 | **Largage** (bouton #0, D4, fin de course) : vérifier qu'un maintien en butée ne déclenche rien d'autre (aujourd'hui : calibration après 5 s, corrigé par LOG-07) | ✅ Fait | v1.0 : le largage n'est plus qu'un bouton de jeu. Contact momentané : aucune conversion en impulsion nécessaire. |

---

## Phase 6 — Écran rond de calibration (à la place d'un instrument)

| ID | Tâche | Statut | Détail |
|---|---|---|---|
| ECR-01 | Choisir l'écran | ✅ Fait | 20/12/2026 : l'écran rond GC9A01 est perdu. Remplacé par un **OLED 1,3" I2C 128 × 64** (« 1.3 IIC V2.2 », AliExpress, 4 broches VCC/GND/SCK/SDA, contrôleur **SH1106 vérifié** au test le 20/12/2026), piloté par un **RP2040-Zero** (lot de 6 reçu, non soudés). Câblage en ECR-09. |
| ECR-02 | Faisceau du faux instrument (J6, XLR 5) | ✅ Fait | 1 GND, 2 +5V, 3 TX Leonardo → instrument, 4 RX instrument → Leonardo, 5 BTN_CAL. |
| ECR-03 | Firmware de l'instrument (RP2040, Arduino ou MicroPython) : réception des trames, affichage | ✅ Fait | 21/12/2026 : `instrument/ptg82_instrument` v1.0. La Leonardo n'a plus aucun souci de mémoire : c'est l'instrument qui gère l'affichage. |
| ECR-04 | Concevoir le boîtier imprimé en 3D pour une découpe d'instrument 57 mm | 🟡 En cours | 20/12/2026 : **v1** dans `hardware/instrument/` (`cad_instrument.py`, STL/STEP, importée dans Fusion). Trou Ø 57, panneau 3 mm, 4 vis M3 sur carré 47,6 (inserts), tout dans le Ø 57 : écran au centre, potentiomètres haut/bas, boutons gauche/droite ; couvercle arrière (câble F6, buzzer) ; molettes Ø 11. **À mesurer** : corps des potentiomètres (12 × 12 supposés), haut du circuit → haut du verre (5,5 supposés). Bouton de calibration abandonné côté instrument. |
| ECR-05 | Écran « normal » : position des 4 axes (barres ou aiguilles) | ✅ Fait | Page COMMANDES (barres des 4 axes et du largage). Utile aussi en diagnostic. |
| ECR-06 | Assistant de calibration guidé à l'écran | ✅ Fait | Calibration guidée en 5 étapes sur la page COMMANDES. 1) « Manche au neutre, palonnier au neutre » → appui. 2) « Débattement complet de tous les axes » → appui. 3) Résumé → appui long pour enregistrer, appui court pour annuler. |
| ECR-07 | Menus de l'instrument (calibration guidée, debug, réglages) pilotés par les **commandes du RP2040** : potentiomètre SÉLECTEUR (GP26) pour parcourir, potentiomètre RÉGLAGE (GP27) pour ajuster une valeur, boutons VALIDER (GP15) et RETOUR (GP10). Les commandes passent à la Leonardo par la liaison série (LOG-16) | ✅ Fait | 4 pages (COMMANDES, LIAISON, VERSIONS, DEBUG) au SÉLECTEUR, VALIDER / RETOUR, RÉGLAGE pour le journal. Décidé le 20/12/2026 : 2 potentiomètres et 2 boutons en stock, câblés sur le RP2040 (et non sur J7/J8, qui restent en réserve). |
| ECR-08 | Mise en veille après inactivité | ⬜ À faire | OLED : commande d'extinction logicielle (`setPowerSave`), utile aussi contre le marquage de l'écran. |
| ECR-09 | Câbler l'instrument : écran OLED I2C → RP2040-Zero (VCC=3V3, GND, SDA=GP6, SCK=GP7, bus I2C1 matériel ; ne pas inverser) ; commandes de menu : potentiomètres 3V3/GND, curseurs GP26 et GP27, boutons GP15 et GP10 vers GND ; buzzer piézo passif sur GP5 (100 Ω en série, − à GND) ; 5 connecteurs 3 broches JST XH soudés sous la carte : A = 5V/GND/3V3, B = GP27/GP26/GP15, C = GP0/GP1/GP2, D = GP5/GP6/GP7, E = GP12/GP11/GP10 (GP11, GP12 en réserve) ; XLR J6 → RP2040-Zero (1=GND par la tresse, 2=+5V→5V, 3=TX Leonardo→GP1 RX, 4=GP0 TX→RX Leonardo) ; pin 5 non utilisée côté instrument (fil isolé, porte le 5 V de D5 : jamais sur le RP2040 ; le 20/12/2026, bouton facultatif et idée « GP2 + transistor » abandonnés), calibration par SW1 | ⬜ À faire | Procédure : `doc/ptg82_fabrication_instrument.pdf`. Firmware de test : `instrument/test_ecran/`, `test_potars/`, `test_buzzer/`, `test_cablage/` (.uf2 fournis). 20/12/2026 : écran, potentiomètres, buzzer et boutons testés OK sur la carte. Aucun changement sur le PCB. |
| ECR-10 | Sons de l'instrument (buzzer piézo passif GP5) : tic à chaque ligne de menu (validé, garder tel quel), bips VALIDER/RETOUR, bip grave sur erreur, volume réglable. **Pas de son de variomètre** (décidé le 20/12/2026) | ⬜ À faire | Déjà en place dans `instrument/test_liaison/`. |

---

## Phase 7 — Documentation

| ID | Tâche | Statut |
|---|---|---|
| DOC-01 | Corriger les incohérences relevées en Phase 1 (XLR 5/8, mâle/femelle, pin 1/2 inversées, IOREF, dimensions, 1/4 W en 0603, couleurs) | ⬜ À faire |
| DOC-02 | Mettre à jour le README avec le nouveau brochage (D5, écran, réserves) | ⛔ Bloqué (PCB-04) |
| DOC-03 | Remplacer `easyeda-projet-guide.md` par un guide KiCad | ⬜ À faire |
| DOC-04 | Ajouter une photo ou un rendu 3D du PCB et le schéma en PDF | ⛔ Bloqué (PCB-12) |
| DOC-05 | Notice de calibration utilisateur (version avec écran) | ⛔ Bloqué (ECR-06) |
