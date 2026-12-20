/*
  ptg82 Simu - instrument : firmware de TEST DU CÂBLAGE (pas le firmware final, cf. BACKLOG LOG-16 / ECR-03)

  Matériel : RP2040-Zero (Waveshare) + écran OLED 1,3" I2C 128 x 64 (« 1.3 IIC V2.2 », 4 broches)
    Écran VCC -> 3V3   GND -> GND   SDA -> GP6   SCK -> GP7        (I2C1 = Wire1, adresse 0x3C en général)
    XLR J6    1 -> GND  2 -> 5V     3 (TX Leonardo) -> GP1 (RX)   4 (RX Leonardo) -> GP0 (TX)
              5 = non utilisé côté instrument (D5 de la Leonardo, tirée à 5 V) : fil isolé, JAMAIS relié au RP2040
    Commandes de menu : potentiomètres entre 3V3 et GND, curseurs SÉLECTEUR -> GP26, RÉGLAGE -> GP27
                        boutons VALIDER -> GP15, RETOUR -> GP10 (autre cosse à GND, pull-up interne)
    Buzzer piézo passif : + -> GP5 (100 Ω en série), - -> GND
    Connecteurs 3 broches sous la carte : A = 5V/GND/3V3, B = GP27/GP26/GP15, C = GP0/GP1/GP2, D = GP5/GP6/GP7,
    E = GP12/GP11/GP10 (GP11 et GP12 en réserve).

  Ce que fait le programme :
    - cherche l'écran sur le bus I2C et affiche son adresse (aussi sur le moniteur série USB, 115200) ;
    - envoie « PING n » sur Serial1 (GP0) toutes les 500 ms ;
    - compte les octets reçus sur Serial1 (GP1) et affiche la dernière ligne reçue ;
    - affiche la position des 2 molettes (0..4095, avec une barre) et l'état des 2 boutons ;
    - buzzer : bip aigu à l'appui sur VALIDER, bip grave sur RETOUR, compteur d'appuis à l'écran
      (un rebond de contact se voit : le compteur saute de plus de 1 pour un seul appui).
  Test de la liaison série sans la Leonardo : relier GP0 et GP1 par un fil (XLR débranché) ;
  l'écran doit afficher « RX » qui augmente et « PING n » comme dernière ligne.

  Arduino IDE :
    - gestionnaire de cartes : URL https://github.com/earlephilhower/arduino-pico/releases/download/global/package_rp2040_index.json
      puis installer « Raspberry Pi Pico/RP2040/RP2350 » (Earle F. Philhower) ;
    - carte : « Waveshare RP2040 Zero » ;
    - bibliothèque : « U8g2 » (olikraus).
*/
#include <Arduino.h>
#include <Wire.h>
#include <U8g2lib.h>

// Écran du projet : contrôleur SH1106 (vérifié le 20/12/2026). Pour un autre module : si l'image est décalée de 2 pixels ou
// qu'une bande de pixels parasites apparaît à droite, c'est un SSD1306 : décommenter la ligne suivante.
// #define CONTROLEUR_SSD1306

#ifdef CONTROLEUR_SSD1306
U8G2_SSD1306_128X64_NONAME_F_2ND_HW_I2C ecran(U8G2_R0, U8X8_PIN_NONE);
#else
U8G2_SH1106_128X64_NONAME_F_2ND_HW_I2C ecran(U8G2_R0, U8X8_PIN_NONE);
#endif

const uint8_t PIN_SDA = 6, PIN_SCL = 7;               // I2C1 (Wire1), d'où les constructeurs « 2ND_HW_I2C »
const uint8_t PIN_TX = 0, PIN_RX = 1;                 // UART0 = Serial1
const uint8_t PIN_SELECTEUR = 26, PIN_REGLAGE = 27;   // ADC0, ADC1
const uint8_t PIN_VALIDER = 15, PIN_RETOUR = 10;
const uint8_t PIN_BUZZER = 5;
const uint32_t BAUDS = 115200;                        // même vitesse que celle prévue côté Leonardo (LOG-16)

uint8_t adresse = 0;
uint32_t nbPing = 0, nbRx = 0, dernierPing = 0;
char ligne[22] = "", derniere[22] = "-";
uint8_t lg = 0;
uint32_t nbValider = 0, nbRetour = 0;

uint8_t chercherEcran() {
  for (uint8_t a = 0x3C; a <= 0x3D; a++) {
    Wire1.beginTransmission(a);
    if (Wire1.endTransmission() == 0) return a;
  }
  return 0;
}

void setup() {
  Serial.begin(115200);                   // USB, pour le diagnostic
  Wire1.setSDA(PIN_SDA);
  Wire1.setSCL(PIN_SCL);
  Wire1.setClock(100000);                 // 100 kHz : tolère une ligne sans résistance de tirage
  Wire1.begin();
  Serial1.setTX(PIN_TX);
  Serial1.setRX(PIN_RX);
  Serial1.begin(BAUDS);
  analogReadResolution(12);
  pinMode(PIN_VALIDER, INPUT_PULLUP);
  pinMode(PIN_RETOUR, INPUT_PULLUP);
  pinMode(PIN_BUZZER, OUTPUT);
  tone(PIN_BUZZER, 1000, 80);             // bip de démarrage

  adresse = chercherEcran();
  if (adresse) {
    ecran.setI2CAddress(adresse * 2);     // U8g2 attend l'adresse sur 8 bits
    ecran.setBusClock(100000);
    ecran.begin();
  }
}

// Valeur d'une molette (0..4095) en chiffres et en barre
void barre(int y, const char *nom, int v) {
  char buf[12];
  snprintf(buf, sizeof(buf), "%s %4d", nom, v);
  ecran.drawStr(0, y, buf);
  ecran.drawFrame(56, y - 7, 72, 7);
  ecran.drawBox(57, y - 6, (long)v * 70 / 4095, 5);
}

// Nom d'un bouton suivi d'une case, pleine quand il est appuyé
void caseBouton(int x, int y, const char *nom, bool appuye) {
  ecran.drawStr(x, y, nom);
  int xc = x + 6 * strlen(nom) + 3;
  ecran.drawFrame(xc, y - 7, 7, 7);
  if (appuye) ecran.drawBox(xc + 1, y - 6, 5, 5);
}

void loop() {
  uint32_t t = millis();
  int sel = analogRead(PIN_SELECTEUR), reg = analogRead(PIN_REGLAGE);
  bool valider = digitalRead(PIN_VALIDER) == LOW, retour = digitalRead(PIN_RETOUR) == LOW;
  static bool avValider = false, avRetour = false;      // pas d'anti-rebond : on veut voir les rebonds
  if (valider && !avValider) { nbValider++; tone(PIN_BUZZER, 1800, 40); }
  if (retour && !avRetour) { nbRetour++; tone(PIN_BUZZER, 600, 60); }
  avValider = valider; avRetour = retour;

  if (t - dernierPing >= 500) {
    dernierPing = t;
    Serial1.print("PING ");
    Serial1.println(++nbPing);
    Serial.printf("ecran I2C : %s 0x%02X | TX %lu | RX %lu | SEL %4d REG %4d | VALIDER %d (%lu) RETOUR %d (%lu) | %s\n",
                  adresse ? "trouve" : "ABSENT", adresse, nbPing, nbRx, sel, reg, valider, nbValider, retour, nbRetour, derniere);
  }

  while (Serial1.available()) {
    char c = Serial1.read();
    nbRx++;
    if (c == '\n' || c == '\r') {
      if (lg) { ligne[lg] = 0; strcpy(derniere, ligne); lg = 0; }
    } else if (lg < sizeof(ligne) - 1 && c >= 32 && c < 127) {
      ligne[lg++] = c;
    }
  }

  static uint32_t dernierAffichage = 0;
  if (adresse && t - dernierAffichage >= 50) {
    dernierAffichage = t;
    char buf[24];
    ecran.clearBuffer();
    ecran.setFont(u8g2_font_7x13B_tf);
    ecran.drawStr(0, 12, "PTG 82  TEST");
    ecran.drawFrame(120, 4, 8, 8);        // carré qui clignote : la boucle tourne
    if ((t / 500) % 2) ecran.drawBox(122, 6, 4, 4);
    ecran.drawHLine(0, 15, 128);
    ecran.setFont(u8g2_font_6x10_tf);
    snprintf(buf, sizeof(buf), "I2C %02X TX%lu RX%lu", adresse, nbPing, nbRx);
    ecran.drawStr(0, 25, buf);
    barre(35, "SEL", sel);
    barre(45, "REG", reg);
    caseBouton(0, 55, "VAL", valider);
    snprintf(buf, sizeof(buf), "%lu", nbValider);
    ecran.drawStr(34, 55, buf);
    caseBouton(66, 55, "RET", retour);
    snprintf(buf, sizeof(buf), "%lu", nbRetour);
    ecran.drawStr(100, 55, buf);
    ecran.drawStr(0, 64, derniere);
    ecran.sendBuffer();
  }
}
