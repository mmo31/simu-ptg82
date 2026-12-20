# Achats hors PCB — ptg82 Simu shield

> Relevé du 28/11/2026 à partir de recherches web. **Les prix sont indicatifs, ils changent souvent : vérifie toujours le panier réel au moment de commander.**
> Hors périmètre : le PCB et ses composants CMS (commandés et soudés chez JLCPCB), ainsi que les encodeurs (déjà en possession).
> Supposé déjà en possession, à confirmer : Arduino Leonardo, 2 potentiomètres 10 kΩ, bouton joystick #0.

## Liste à acheter

| # | Article | Qté | Prix unitaire indicatif | Remarque |
|---|---|---|---|---|
| 1 | **Neutrik NC5FAH**, embase XLR 5 femelle coudée pour PCB | 8 | 4,2 à 5,5 € | **Vraie Neutrik obligatoire** : les copies ont un autre perçage. Neutrik la classe « phase out », avec la NC5FAH1 comme successeur, mais il reste beaucoup de stock (Mouser > 8 000). |
| 2 | **Neutrik NC5MXX**, fiche XLR 5 mâle pour câble | 6 (+2 en option pour les réserves) | ≈ 6,4 € | ✅ **Déjà en possession**, plus à acheter. |
| 3 | **Câble Sommer Binary 434** (4 × 0,34 mm² + blindage, câble DMX), vendu au mètre | ≈ 10 m | ≈ 2,0 à 2,4 €/m | Mesure les longueurs réelles. L'estimation compte 6 faisceaux d'environ 1,5 m. |
| 4 | **Waveshare RP2040-LCD-1.28**, version **non tactile** | 1 | 16 à 33 € selon le site | Le faux instrument. |
| 5 | Bouton poussoir de panneau Ø 12 ou 16 mm, contact NO | 1 | 2 à 5 € | Bouton de calibration en façade. |
| 6 | Kit de barrettes empilables Arduino R3 (« stackable headers ») | 1 | 1,5 à 3 € | Ses broches longues permettent de surélever le shield si le jack de la Leonardo le touche (à vérifier avec le gabarit). |
| 7 | Entretoises + vis M3 (laiton ou nylon), longueur ≥ 15 mm | ~10 | kit ≈ 8 à 12 € | 5 trous de fixation au boîtier + 4 trous de la Leonardo. |
| 8 | Gaine thermorétractable (assortiment) | 1 | ≈ 5 à 8 € | |

## ✅ Choix retenu (28/11/2026) : commande Mouser

Les **fiches mâles XLR sont déjà en possession** : elles sont retirées du panier.

**1. Mouser.fr.** Importer `hardware/mouser_panier.csv` avec l'outil *BOM Tool* de Mouser (menu Services/Outils → BOM Tool → importer le fichier ; colonnes : référence fabricant, fabricant, quantité).

| Référence | Qté | Estimation |
|---|---|---|
| Neutrik NC5FAH | 8 | ≈ 40 € |
| SparkFun PRT-11417 (barrettes empilables) | 1 | ≈ 3 € |
| **À ajouter à la main** : bouton de panneau Ø 16 mm, contact NO, cosses à souder (filtres Mouser : *Pushbutton Switches → Panel Mount → SPST-NO → Momentary → 16 mm*) | 1 | ≈ 3 à 8 € |
| **À ajouter à la main** : entretoises M3 femelle/femelle de 20 mm (Würth, gamme 9702…) + vis M3 | 10 + 20 | ≈ 5 à 10 € |
| **Total** | | **≈ 50 à 60 €**, prix DDP. **À la limite du seuil de port offert (50 à 75 € selon Mouser)** : si le panier affiche des frais de port (≈ 20 €), ajoute ce qui peut servir plus tard (2 NC5FAH de rechange, bouton de rechange, etc.) plutôt que de payer le port. |

Points à contrôler dans le panier Mouser :
- la référence est bien **NC5FAH**, pas la NC5FAH1, que je n'ai pas pu vérifier ;
- le stock est réel et le délai affiché est correct ;
- le total affiché est **TTC, port compris**.

**2. Thomann.fr** : 10 m de **Sommer Binary 434** (≈ 22 €) + gaine thermorétractable. Frais de port à vérifier, une petite commande peut en payer. Les entretoises sont aussi disponibles en dépannage chez Audiophonics (M3 × 20 femelle/femelle, lot de 10 ≈ 1,80 €).

**3. Écran** : ✅ 20/12/2026 : l'écran rond GC9A01 est perdu, remplacé par un **OLED 1,3" I2C** (« 1.3 IIC V2.2 ») déjà en possession. ✅ **RP2040-Zero reçus** (lot de 6, non soudés). ✅ Buzzer piézo passif (instrument, GP5) : en possession.

## Paniers proposés (analyse initiale)

### Panier A — recommandé : 3 commandes européennes, XLR reçus avant de commander le PCB

| Site | Contenu | Sous-total estimé | Frais de port |
|---|---|---|---|
| **Mouser.fr** | 8 × NC5FAH, kit de barrettes empilables (SparkFun PRT-11417), bouton de panneau, entretoises M3 | ≈ 55 à 65 € | **Offerts au-dessus d'un seuil de 50 à 75 €** (les pages Mouser se contredisent ; sinon ≈ 20 €). Prix rendus DDP, sans surprise de douane. |
| **Thomann.fr** | 6 à 8 × NC5MXX, 10 m de Sommer Binary 434, gaine | ≈ 60 à 75 € | À vérifier au panier (souvent offerts au-dessus d'un seuil, ≈ 69 € selon une source tierce). |
| **Tinytronics (NL)** ou **Grobotronics** | RP2040-LCD-1.28 | 16 à 20 € | ≈ 5 à 10 € (envoi depuis l'UE, à vérifier) |
| **Total** | | **≈ 135 à 165 €** | |

Avantages :
- tu reçois les XLR **avant** de commander le PCB, et tu les testes sur le gabarit imprimé ;
- tout part de l'UE ou en DDP, donc pas de frais de douane surprise.

### Panier B — tout en un seul colis avec le PCB (JLCPCB + LCSC)

| Site | Contenu | Sous-total estimé | Frais de port |
|---|---|---|---|
| **LCSC** (même expédition que JLCPCB) | 8 × NC5FAH (réf. LCSC C368501, 226 en stock au relevé), RP2040-LCD-1.28 (C5374683), barrettes, bouton, entretoises | ≈ 55 à 70 € | Partagés avec le PCB, mais **depuis juillet 2026 l'UE taxe tous les colis hors UE**, et la France ajoute 2 € par code douanier sous 150 €. |
| **Thomann.fr** | Fiches NC5MXX, câble, gaine | ≈ 60 à 75 € | idem panier A |
| **Total** | | **≈ 125 à 150 € + douane** | |

Avantages : un envoi de moins. Il serait même possible de faire souder les XLR par JLC (assemblage traversant, en option payante).

Inconvénients :
- **les XLR n'arrivent qu'avec le PCB**, donc pas de vérification préalable ;
- frais de douane en plus.

### À éviter : Amazon ou AliExpress pour les XLR
Le risque de copies est élevé, et le perçage d'une copie ne correspond pas à l'empreinte du PCB. Amazon reste acceptable pour l'écran Waveshare (25 à 33 €, plus cher) et pour le kit d'entretoises.

## Recommandation

**Panier A**, et **acheter les 8 XLR d'un coup** :
- il en faut 8 de toute façon ;
- acheter un seul XLR coûterait autant en frais de port que le connecteur ;
- si l'empreinte s'avérait fausse, c'est le PCB qu'on corrige, et les connecteurs restent utilisables.

## Sources (relevé du 28/11/2026)

- [Neutrik NC5FAH — page produit (phase out, successeur NC5FAH1)](https://www.neutrik.com/de/produkt/nc5fah)
- [Mouser NC5FAH](https://www.mouser.com/ProductDetail/Neutrik/NC5FAH?qs=JfNPhaIww3Jo8umm7Mfi2w%3D%3D)
- [Farnell FR NC5FAH](https://fr.farnell.com/neutrik/nc5fah/connector-xlr-jack-tht-r-a-5way/dp/8020418)
- [Bürklin NC5FAH](https://www.buerklin.com/en/p/neutrik/xlr-connectors/nc5fah/80F5133)
- [SOS Electronic NC5FAH](https://www.soselectronic.com/en-us/products/neutrik/nc5fah-52974)
- [LCSC NC5FAH (C368501)](https://www.lcsc.com/product-detail/Circular-Connectors-Cable-Connectors_Neutrik-NC5FAH_C368501.html)
- [Thomann NC5 MXX](https://www.thomann.fr/neutrik_nc5_mxx.htm)
- [Thomann Sommer DMX 4x0,34](https://www.thomann.de/ie/sommer_cable_dmx_kabel_schwarz_4x034mm.htm)
- [Tinytronics RP2040-LCD-1.28](https://www.tinytronics.nl/en/development-boards/microcontroller-boards/others/waveshare-rp2040-lcd-1.28-board-with-1.28-inch-round-display-and-imu)
- [Grobotronics RP2040 1.28"](https://grobotronics.com/waveshare-rp2040-board-with-1-28-round-lcd.html?sl=en)
- [LCSC RP2040-LCD-1.28 (C5374683)](https://www.lcsc.com/product-detail/Development-Boards-Kits_Waveshare-RP2040-LCD-1-28_C5374683.html)
- [SparkFun Stackable Header Kit R3](https://www.sparkfun.com/arduino-stackable-header-kit-r3.html)
- [LCSC — livraison offerte (seuil 399 $)](https://www.lcsc.com/faqs/notice/free-shipping)
- [DHL — nouvelles règles douanières UE 2026](https://www.dhl.com/fr-en/home/important-information/2026/new-customs-rules.html)
