/*
  ptg82 Simu - Leonardo : firmware de TEST DE LA LIAISON SÉRIE avec le faux instrument
  Protocole v1 (documentation complète, § A4). Ce n'est PAS le firmware du joystick : le PC ne voit pas de
  joystick pendant ce test. Recharger controler-with-calibration.ino ensuite.

  Ce que fait le programme :
    - envoie HI au démarrage, AX 25 fois par seconde, ST 2 fois par seconde (et à chaque changement),
      CL 10 fois par seconde et par axe en mode calibration ;
    - axes : X = A0 (F1 profondeur) et RX = A1 (F2 gauchissement) lus pour de vrai (valeurs quelconques si rien
      n'est branché) ; Y et Z SIMULÉS (va-et-vient lent) pour voir bouger l'écran sans encodeurs ;
      bouton 1 = largage D4 (F5) ;
    - répond à l'instrument : HI, KA, CC (CAL, SAV, ANN, CTR), PG / PS (ZM, INV, VOL) ;
      la calibration est simulée : butées relevées en mémoire, rien n'est écrit en EEPROM ;
    - journal (trames reçues « < », envoyées « > », sauf AX/CL/ST/KA trop nombreuses, et un bilan toutes les
      2 s) sur le moniteur série USB (115200 bauds) ET vers l'instrument (trames LG, page DEBUG) ;
      la LED L (D13) clignote à chaque trame valide reçue.

  Test sans l'instrument : relier D0 et D1 par un fil ; la Leonardo reçoit ses propres trames
  (« recu HI », « recu ST »...) et le compteur d'erreurs reste à 0.

  Arduino IDE : carte « Arduino Leonardo », aucune bibliothèque à installer.
*/
#include "protocole.h"

const uint32_t BAUDS = 38400;            // pas 115200 : la Leonardo (16 MHz) y émet à 117647 bauds (+2,1 %), trop d'erreurs ; 38400 : +0,2 %
const uint8_t PIN_LARGAGE = 4, PIN_LED = 13;
const char *FW_VERSION = "T4";           // T = programme de test ; affiché sur la page VERSIONS de l'instrument

ProtoLecteur lecteur;
char mode = 'N';                          // N = normal, C = calibration
bool calValide = false;
int zm = 2, inv = 0, vol = 2;             // paramètres (ZM zone morte, INV inversions, VOL volume)
int axes[4];                              // X, RX, Y, Z (0..1023)
int calMin[4], calMax[4];
const char *NOMS_AXES[4] = {"X", "RX", "Y", "Z"};
long origineSimu = 0;                     // décalage du va-et-vient simulé (CC,CTR le remet au centre)
uint32_t nbEnvoyes = 0, ledJusqua = 0;

// Une ligne de journal : sur le moniteur série USB ET vers l'instrument (trame LG, page DEBUG).
// Dans le texte envoyé, ',' devient ';' et '$' / '*' deviennent ' ' (caractères réservés du protocole).
void journal(const char *texte) {
  Serial.println(texte);
  char b[48] = "LG,";
  uint8_t n = 3;
  for (const char *c = texte; *c && n < sizeof(b) - 1; c++) {
    b[n++] = *c == ',' ? ';' : (*c == '$' || *c == '*') ? ' ' : *c;
  }
  b[n] = 0;
  protoEnvoyer(Serial1, b);
}

void envoyer(const char *corps, bool trace = true) {
  protoEnvoyer(Serial1, corps);
  nbEnvoyes++;
  if (trace) {
    char b[48];
    snprintf(b, sizeof(b), "> %s", corps);
    journal(b);
  }
}

void envoyerST() {
  char b[16];
  snprintf(b, sizeof(b), "ST,%c,%d", mode, calValide ? 1 : 0);
  envoyer(b);
}

void envoyerPR(const char *nom, int v) {
  char b[24];
  snprintf(b, sizeof(b), "PR,%s,%d", nom, v);
  envoyer(b);
}

void erreur(const char *cmd, int code) {
  char b[24];
  snprintf(b, sizeof(b), "ER,%s,%d", cmd, code);
  envoyer(b);
}

void ok(const char *cmd) {
  char b[16];
  snprintf(b, sizeof(b), "OK,%s", cmd);
  envoyer(b);
}

// Va-et-vient 0..1023..0, période en ms
int triangle(uint32_t t, uint32_t periode) {
  uint32_t p = t % periode;
  long v = (long)p * 2046 / periode;
  return v <= 1023 ? v : 2046 - v;
}

void lireAxes() {
  static int filtreX = 512, filtreRX = 512;
  int x = analogRead(A0), rx = analogRead(A1);
  if (abs(x - filtreX) > zm) filtreX = x;
  if (abs(rx - filtreRX) > zm) filtreRX = rx;
  uint32_t t = millis() - origineSimu;
  int brut[4] = {filtreX, filtreRX, triangle(t + 2000, 8000), triangle(t + 6000, 12000)};
  for (uint8_t i = 0; i < 4; i++) {
    int v = brut[i];
    if (mode == 'C') { calMin[i] = min(calMin[i], v); calMax[i] = max(calMax[i], v); }
    if (inv & (1 << i)) v = 1023 - v;
    axes[i] = v;
  }
}

uint32_t nbEcho = 0, nbInstrument = 0;   // trames de la Leonardo revenues (AX, ST, CL) / trames de l'instrument

void traiterTrame() {
  ProtoLecteur &l = lecteur;
  if (l.type("AX") || l.type("ST") || l.type("CL")) nbEcho++;   // seule la Leonardo envoie ces types
  else nbInstrument++;
  // KA (1 / s) pas dans le journal, ni AX / CL / ST (reçues seulement en test D0 relié à D1)
  if (!l.type("KA") && !l.type("AX") && !l.type("CL") && !l.type("ST")) {
    char b[48] = "< ";
    for (uint8_t i = 0; i < l.nbChamps; i++) {
      if (i) strncat(b, ",", sizeof(b) - strlen(b) - 1);
      strncat(b, l.champs[i], sizeof(b) - strlen(b) - 1);
    }
    journal(b);
  }
  if (l.type("HI")) {
    static uint32_t dernierHI = 0;        // au plus une réponse par seconde (sinon, D0 relié à D1, la Leonardo
    if (dernierHI && millis() - dernierHI < 1000) return;   // se répondrait à elle-même sans fin)
    dernierHI = millis();
    char b[16];
    snprintf(b, sizeof(b), "HI,%s,%d", FW_VERSION, PROTO_VERSION);
    envoyer(b);
    envoyerST();
  } else if (l.type("CC")) {
    const char *c = l.texte(1);
    if (!strcmp(c, "CAL")) {
      if (mode == 'C') { erreur(c, 2); return; }
      mode = 'C';
      for (uint8_t i = 0; i < 4; i++) { calMin[i] = 1023; calMax[i] = 0; }
      ok(c); envoyerST();
    } else if (!strcmp(c, "SAV") || !strcmp(c, "ANN")) {
      if (mode != 'C') { erreur(c, 2); return; }
      mode = 'N';
      if (c[0] == 'S') calValide = true;
      ok(c); envoyerST();
    } else if (!strcmp(c, "CTR")) {
      origineSimu = millis();
      ok(c);
    } else {
      erreur(c, 1);
    }
  } else if (l.type("PG") || l.type("PS")) {
    const char *nom = l.texte(1);
    int *p = !strcmp(nom, "ZM") ? &zm : !strcmp(nom, "INV") ? &inv : !strcmp(nom, "VOL") ? &vol : nullptr;
    int maxi = !strcmp(nom, "ZM") ? 20 : !strcmp(nom, "INV") ? 15 : 3;
    if (!p) { erreur(l.champs[0], 1); return; }
    if (l.type("PS")) {
      long v = l.entier(2);
      if (l.nbChamps < 3 || v < 0 || v > maxi) { erreur("PS", 3); return; }
      *p = v;
    }
    envoyerPR(nom, *p);
  }
  // KA, et types inconnus : rien à répondre
}

void setup() {
  Serial.begin(115200);                   // USB : journal (ne bloque pas si le moniteur est fermé)
  Serial1.begin(BAUDS);
  pinMode(0, INPUT_PULLUP);               // RX (D0) tirée au niveau haut : une ligne en l'air ne capte plus rien
  pinMode(PIN_LARGAGE, INPUT_PULLUP);
  pinMode(PIN_LED, OUTPUT);
  delay(300);
  char b[16];
  snprintf(b, sizeof(b), "HI,%s,%d", FW_VERSION, PROTO_VERSION);
  envoyer(b);
}

void loop() {
  uint32_t t = millis();

  while (Serial1.available()) {
    if (lecteur.recevoir(Serial1.read())) {
      ledJusqua = t + 30;
      traiterTrame();
    }
  }
  digitalWrite(PIN_LED, t < ledJusqua);

  lireAxes();

  static uint32_t tAX = 0, tST = 0, tCL = 0, tLog = 0;
  if (t - tAX >= 40) {                    // 25 / s
    tAX = t;
    char b[40];
    int bouton = digitalRead(PIN_LARGAGE) == LOW ? 1 : 0;
    snprintf(b, sizeof(b), "AX,%d,%d,%d,%d,%d", axes[0], axes[1], axes[2], axes[3], bouton);
    envoyer(b, false);
  }
  if (t - tST >= 500) { tST = t; protoEnvoyer(Serial1, mode == 'C' ? "ST,C,0" : (calValide ? "ST,N,1" : "ST,N,0")); }
  if (mode == 'C' && t - tCL >= 25) {     // un axe à la fois : 4 axes x 10 / s
    tCL = t;
    static uint8_t i = 0;
    char b[40];
    snprintf(b, sizeof(b), "CL,%s,%d,%d,%d", NOMS_AXES[i], calMin[i], calMax[i], axes[i]);
    envoyer(b, false);
    i = (i + 1) % 4;
  }
  if (t - tLog >= 2000) {
    tLog = t;
    char b[48];
    snprintf(b, sizeof(b), "%c ok%lu e%lu i%lu X%d RX%d Y%d Z%d", mode, lecteur.nbOk, lecteur.nbErreurs,
             nbInstrument, axes[0], axes[1], axes[2], axes[3]);
    journal(b);
  }
}
