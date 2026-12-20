# Capteurs des commandes de vol

Mécanique et câblage des capteurs (« digitaliseurs ») montés sur les commandes du fuselage.

## Fichiers

Exportés depuis Fusion 360 le 20/12/2026. Dans chaque dossier : le design Fusion complet (`.f3d`, à ouvrir par
*Fichier → Ouvrir*), l'assemblage au format universel (`.step`) et les **pièces à imprimer** (`stl/`).

| Axe | Dossier | Pièces à imprimer (`stl/`) |
|---|---|---|
| Aérofreins (F4) | [aerofreins/](aerofreins/) | `support_encodeur`, `couronne_80dents`, `satellite_32dents_x3` (**à imprimer 3 fois**), `soleil_16dents` |
| Gauchissement (F2) | [gauchissement/](gauchissement/) | `base_interieure`, `base_exterieure`, `bras_porte_potentiometre`, `axe`, `rotule` |
| Profondeur (F1) | [profondeur/](profondeur/) | `support_potentiometre`, `demi_bague_haute`, `demi_bague_basse`, `garniture_TPU` (**en TPU**) |
| Palonnier (F3) | [palonnier/](palonnier/) | `support_encodeur` ; chariot : `chariot_corps1` à `chariot_corps4` (les 4 pièces) |

Pièces du commerce, non imprimées : encodeurs E38S6G5, potentiomètres à glissière 10 cm 10 kΩ, profilé V-slot
20 × 20, roues et courroie GT2, poulie GT2 de l'encodeur, fin de course, visserie. La patte « Aerofrein » est la
pièce d'origine du planeur (acier).


## Aérofreins (F4, J4) — modèle Fusion « Commande AF »

- **Capteur** : encodeur rotatif incrémental **E38S6G5** (Ø 38, axe 6 mm) ; résolution différente de celui du palonnier.
- **Mécanisme** : la patte acier « Aerofrein » entraîne la **couronne** (80 dents, Ø 104, en pivot sur le support) ;
  3 satellites de 32 dents sur des **axes fixes** du support (bras gravé PTG 82) ; le **soleil** (16 dents) entraîne
  l'axe de l'encodeur. Rapport **80 / 16 = 5**, sens inversé (corrigé dans le firmware).
- **Course** : patte 30 à 40° environ → 150 à 200° à l'encodeur (moins d'un tour, pas de passage par 0).
- **Résolution** : de ~200 pas (encodeur 100 points/tour) à ~1 300 pas (600 points/tour) ; la calibration relève la
  course réelle, le nombre de points par tour n'a pas besoin d'être connu.
- **Câblage** : 4 fils (+5 V, GND, A, B) + blindage éventuel ; fil Z éventuel isolé. Tirages internes de la Leonardo
  sur D7/D8 : convient aux sorties collecteur ouvert (NPN) comme aux sorties tension. Couleurs des fils à relever.

## Gauchissement (F2, J2) — modèle Fusion « Commande gauchissement V2 », paroi GAUCHE

- **Capteur** : potentiomètre **linéaire à glissière de 10 cm**, pattes **aux deux extrémités**.
- **Mécanisme** : base ronde Ø 90 vissée sur la paroi (2 vis) ; bras « Partie mobile » (169 mm, gravé PTG 82)
  articulé sur la base (axe imprimé + **goupille**), il pivote pour suivre l'arc décrit par la boule de la commande.
  Le potentiomètre est logé dans la fente longue du bras ; la **rotule** (corps 4 du composant Rotule) s'emboîte sur
  le curseur et se clipse sur la boule de la commande de gauchissement. Corps 18, 19, 20 et corps 1, 2 de la rotule :
  anciennes versions, à ignorer.
- **Course** : quasiment toute la course du potentiomètre (≈ 1 000 pas sur 1023).
- **Câblage** : extrémité 1 → GND (XLR 1), extrémité 2 → +5 V (XLR 2), curseur → XLR 3. Les fils passent par les
  2 petites fenêtres rectangulaires aux extrémités du bras ; un fil longe le bras jusqu'à l'extrémité opposée.
  **Boucle de mou à l'articulation**, câble bridé sur la partie fixe. Sens inversé : corriger dans le firmware.

## Profondeur (F1, J1) — modèle Fusion « Mecanique profondeur »

- **Capteur** : potentiomètre **linéaire à glissière de 10 cm, 10 kΩ**, encastré dans le « Support bas » (158 mm,
  gravé PTG 82), bloqué à la colle cyanoacrylate ou à la colle chaude.
- **Fixation** : le support est tenu par du **velcro** (une face sur la paroi, une face sur le support), parallèle à la
  tringle de commande d'origine, dont il reprend le mouvement à peu près linéaire.
- **Entraînement** : 3 pièces. « Bague H » (haute) et « Bague B » (basse, côté curseur du potentiomètre) sont deux
  **demi-bagues** en PLA/PETG qui se vissent l'une à l'autre en prenant en sandwich la **tringle acier** et une
  **garniture en U long imprimée en TPU** (« Corps7 » du modèle, 50 × 32 × 4 mm, imprimée à plat puis enroulée autour
  de la tringle), qui assure l'adhérence.
- **Câblage** : les fils sortent par la fenêtre en bas d'une extrémité du support, appelée **trappe** (simple
  ouverture dans le support, pas de pièce à imprimer) ; souder les fils avant de coller le potentiomètre. Extrémité 1 → GND (XLR 1), extrémité 2 → +5 V
  (XLR 2), curseur → XLR 3. Sens inversé : corriger dans le firmware.

## Palonnier (F3, J3) — modèles Fusion « Support encodeur » et « Mecanique palonier » (chariot)

- **Capteur** : encodeur rotatif incrémental **E38S6G5** (Ø 38, axe 6 mm) avec une **poulie crantée GT2** sur son axe.
- **Mécanique** de type imprimante 3D, pièces standard : profilé alu **V-slot 20 × 20** ; à une extrémité, le
  « Support encodeur » (imprimé) porte l'encodeur ; un **chariot** roule sur le V-slot, fixé sur **l'un des deux
  câbles** de la commande de palonnier, et entraîne une **courroie crantée GT2** qui fait tourner l'encodeur.
- **Pas de fin de course** (décidé le 20/12/2026 ; le « Support End stop » du modèle n'est pas utilisé) : butées
  **mécaniques** sur le palonnier et **calibration**. Les efforts aux pieds sont importants : les butées doivent être
  sur le palonnier ou les câbles, jamais sur le chariot ni la courroie (sinon la courroie saute des dents).
- **Poulie** de l'encodeur : très petite (la courroie passe dans les fentes du V-slot), nombre de dents inconnu ;
  sans importance, la calibration relève la course. L'encodeur fait plusieurs tours : le firmware doit gérer des
  butées et non un retour à 0 (LOG-03).
- **Position** : un encodeur oublie sa position hors tension ; mise sous tension palonnier au neutre, et recentrage
  depuis l'instrument (RETOUR sur la page COMMANDES, CC,CTR) si la courroie a sauté (LOG-04).
- **Câblage** : comme les aérofreins (4 fils +5 V, GND, A, B).

## Largage (F5, J5) — aucune pièce modélisée

- **Capteur** : interrupteur de **fin de course d'imprimante 3D**, fixé à l'endroit où le câble de largage fait
  basculer le crochet.
- **Câblage** selon le modèle :
  - microrupteur nu (bornes C / NO / NC) : **C → GND (XLR 1)**, **NO → signal (XLR 3)** ; broche 2 (+5 V) non utilisée.
    Appuyé = 0 V (tirage interne de D4) ;
  - petite carte « endstop » 3 fils avec LED (VCC / GND / SIG) : **VCC → +5 V (XLR 2)**, **GND → XLR 1**,
    **SIG → XLR 3**. Selon la carte, appuyé peut donner 5 V au lieu de 0 V : inverser dans le firmware.
- Bouton 1 du joystick (contact momentané, rien d'autre à convertir).
