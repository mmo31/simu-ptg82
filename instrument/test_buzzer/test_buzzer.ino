/*
  ptg82 Simu shield — test du buzzer de l'instrument (RP2040-Zero)
    buzzer piézo PASSIF : + -> GP5 (100 Ω en série conseillé), - -> GND
    écran SH1106 : SDA -> GP6, SCK -> GP7   |   potentiomètres : SÉLECTEUR -> GP26, RÉGLAGE -> GP27

  SÉLECTEUR = menu factice de 8 lignes : un « tic » à chaque changement de ligne.
  RÉGLAGE   = vitesse verticale simulée, de -5 à +5 m/s (milieu = 0) :
              montée > +0,2 m/s : bips de plus en plus aigus et rapprochés ;
              descente < -2 m/s : son grave continu ;
              entre les deux : silence (comme un vrai variomètre).
  Les tics du menu passent devant le son du vario pendant 1 s.
*/
#include <Wire.h>
#include <U8g2lib.h>

const uint8_t PIN_BUZZER = 5, PIN_SELECTEUR = 26, PIN_REGLAGE = 27;
U8G2_SH1106_128X64_NONAME_F_2ND_HW_I2C ecran(U8G2_R0, U8X8_PIN_NONE);

const char *MENU[] = {"Calibration", "Ecran", "Vario", "Volume", "Liaison", "Debug", "A propos", "Quitter"};
const int NB = 8;

int lireMoyenne(uint8_t pin) {
  uint32_t s = 0;
  for (int i = 0; i < 16; i++) s += analogRead(pin);
  return s / 16;
}

void setup() {
  Serial.begin(115200);
  analogReadResolution(12);
  pinMode(PIN_BUZZER, OUTPUT);
  Wire1.setSDA(6);
  Wire1.setSCL(7);
  ecran.begin();
  tone(PIN_BUZZER, 1000, 80);          // bip de démarrage
  delay(120);
  tone(PIN_BUZZER, 1500, 80);
  delay(120);
}

void loop() {
  static int ligne = -1;
  static uint32_t dernierTic = 0, debutCycle = 0;
  static int etatSon = 0;              // 0 silence, 1 bip en cours, 2 continu
  uint32_t n = millis();

  // --- menu : position du SÉLECTEUR avec un peu d'hystérésis
  int sel = lireMoyenne(PIN_SELECTEUR);
  int cible = constrain(sel * NB / 4096, 0, NB - 1);
  if (ligne < 0) ligne = cible;
  else if (cible != ligne) {
    int centre = (ligne * 4096 + 2048) / NB;          // ne change que si on s'éloigne franchement
    if (abs(sel - centre) > 4096 / NB * 6 / 10) {
      ligne = cible;
      tone(PIN_BUZZER, 2200, 6);                      // tic
      dernierTic = n;
      etatSon = 0;
    }
  }

  // --- vario simulé par le RÉGLAGE
  float vz = (lireMoyenne(PIN_REGLAGE) - 2048) * 5.0f / 2048;
  if (n - dernierTic > 1000) {
    if (vz > 0.2f) {
      uint32_t periode = constrain((int)(600 - 90 * vz), 120, 600);   // plus ça monte, plus c'est rapproché
      uint32_t freq = 600 + 180 * vz;                                   // et aigu
      uint32_t t = (n - debutCycle) % periode;
      if (t < periode / 2) { if (etatSon != 1) { tone(PIN_BUZZER, freq); etatSon = 1; } }
      else if (etatSon != 0) { noTone(PIN_BUZZER); etatSon = 0; }
    } else if (vz < -2.0f) {
      if (etatSon != 2) { tone(PIN_BUZZER, 300 + 25 * vz); etatSon = 2; }   // grave continu
    } else if (etatSon != 0) {
      noTone(PIN_BUZZER);
      etatSon = 0;
      debutCycle = n;
    }
  }

  // --- écran
  ecran.clearBuffer();
  ecran.setFont(u8g2_font_6x10_tf);
  for (int k = -1; k <= 1; k++) {                       // 3 lignes du menu, la sélection au milieu
    int i = ligne + k;
    if (i < 0 || i >= NB) continue;
    int y = 22 + k * 11;
    if (k == 0) { ecran.drawBox(0, y - 9, 128, 11); ecran.setDrawColor(0); }
    ecran.setCursor(4, y); ecran.printf("%d %s", i + 1, MENU[i]);
    ecran.setDrawColor(1);
  }
  ecran.drawHLine(0, 38, 128);
  ecran.setCursor(0, 50);
  ecran.printf("Vario %+4.1f m/s %s", vz, vz > 0.2f ? "BIP" : (vz < -2.0f ? "GRAVE" : ""));
  ecran.drawFrame(0, 54, 128, 9);
  int x = 64 + (int)(vz * 12.4f);
  if (x >= 64) ecran.drawBox(64, 56, x - 64, 5); else ecran.drawBox(x, 56, 64 - x, 5);
  ecran.drawVLine(64, 53, 11);
  ecran.sendBuffer();
  delay(10);
}
