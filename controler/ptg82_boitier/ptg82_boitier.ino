/*
  ptg82 Simu — FIRMWARE DU BOÎTIER (Arduino Leonardo + shield XLR)            version 1.0
  ===================================================================================================
  Joystick USB pour le simulateur de planeur du club PTG 82, avec liaison série vers le faux instrument.

  Entrées (shield XLR) :
    F1 PROFONDEUR    A0         potentiomètre      -> axe X
    F2 GAUCHISSEMENT A1         potentiomètre      -> axe RX
    F3 PALONNIER     D2 / D3    encodeur (A / B)   -> axe Y   (neutre = position à la mise sous tension)
    F4 AÉROFREINS    D7 / D8    encodeur (A / B)   -> axe Z   (rentrés = position à la mise sous tension)
    F5 LARGAGE       D4         fin de course      -> bouton 1 (bouton de jeu uniquement)
    SW1 / J6 br. 5   D5         bouton de calibration
    F6 INSTRUMENT    D0 / D1    liaison série 38400 bauds, protocole v1 (documentation complète, § A4)

  Encodeurs : le compteur part de 0 à la mise sous tension (palonnier au neutre, aérofreins rentrés).
  Pas de retour à 0 après un tour : la valeur reste en butée au-delà de la course calibrée.

  Calibration (relevé des butées, enregistré en EEPROM avec une somme de contrôle) :
    - depuis l'instrument : page COMMANDES, calibration guidée (VALIDER) ;
    - sans instrument : appui court sur SW1 -> calibration ; bouger toutes les commandes d'une butée à
      l'autre ; appui court sur SW1 -> enregistrement. SW1 maintenu 2 s : annule (en calibration) ou
      recentre les encodeurs (hors calibration).
    Un axe qu'on n'a pas bougé pendant la calibration garde son ancienne calibration.

  Bibliothèques : Joystick (MHeironimus, archive dans controler/), Encoder (Paul Stoffregen).
  Arduino IDE : carte « Arduino Leonardo ».
*/
#include <Joystick.h>
#include <Encoder.h>
#include <EEPROM.h>
#include "protocole.h"

const char *FW_VERSION = "1.0";          // affichée sur la page VERSIONS de l'instrument

// ===================== Brochage =====================
const uint8_t PIN_X = A0, PIN_RX = A1;
const uint8_t PIN_LARGAGE = 4, PIN_CAL = 5, PIN_LED = 13;
Encoder encY(2, 3);                       // palonnier : D2 et D3, deux interruptions
Encoder encZ(7, 8);                       // aérofreins : D7 (interruption) et D8
const uint32_t BAUDS = 38400;            // pas 115200 : à 16 MHz la Leonardo émettrait 2 % trop vite

// ===================== Joystick =====================
Joystick_ Joystick(JOYSTICK_DEFAULT_REPORT_ID, JOYSTICK_TYPE_JOYSTICK,
                   1, 0,                                  // 1 bouton, pas de chapeau
                   true, true, true, true,                // X, Y, Z, RX
                   false, false, false, false, false, false, false);

enum { AX_X, AX_RX, AX_Y, AX_Z, NB_AXES };
const char *NOMS_AXES[NB_AXES] = {"X", "RX", "Y", "Z"};

// ===================== Réglages =====================
const int POT_COURSE_MINI = 100;          // course minimale (points ADC) pour accepter une calibration de potentiomètre
const long ENC_COURSE_MINI = 40;          // idem pour un encodeur (impulsions × 4)
const long ENC_COURSE_DEFAUT = 400;       // course supposée tant qu'aucune calibration n'est enregistrée
const long ENC_COURSE_REF = 200;          // affichage « course 100 % » sur l'instrument à partir de cette course
const uint16_t DUREE_APPUI_LONG = 2000;   // ms

// ===================== EEPROM =====================
const uint32_t EE_MAGIC = 0x32475450UL;   // "PTG2"
struct Memoire {
  uint32_t magic;
  long mini[NB_AXES], maxi[NB_AXES];      // potentiomètres : valeurs ADC ; encodeurs : impulsions par rapport au zéro
  uint8_t valide;                         // 1 bit par axe : calibration présente
  uint8_t zm, inv, vol;                   // paramètres réglables depuis l'instrument
  uint16_t crc;
} mem;

uint16_t crc16(const uint8_t *p, size_t n) {
  uint16_t c = 0xFFFF;
  while (n--) {
    c ^= *p++;
    for (uint8_t k = 0; k < 8; k++) c = (c & 1) ? (c >> 1) ^ 0xA001 : c >> 1;
  }
  return c;
}

void enregistrer() {
  mem.magic = EE_MAGIC;
  mem.crc = crc16((const uint8_t *)&mem, sizeof(mem) - sizeof(mem.crc));
  EEPROM.put(0, mem);
}

void charger() {
  EEPROM.get(0, mem);
  if (mem.magic != EE_MAGIC || mem.crc != crc16((const uint8_t *)&mem, sizeof(mem) - sizeof(mem.crc))) {
    memset(&mem, 0, sizeof(mem));          // EEPROM vierge ou abîmée : pas de calibration, réglages par défaut
    mem.zm = 2; mem.inv = 0; mem.vol = 2;
  }
}

// ===================== État =====================
ProtoLecteur lecteur;
char mode = 'N';                          // N = normal, C = calibration
long brut[NB_AXES];                       // potentiomètres filtrés (0..1023), encodeurs (impulsions)
long calMin[NB_AXES], calMax[NB_AXES];    // relevé en cours de calibration
int axes[NB_AXES];                        // valeurs envoyées au PC (0..1023)
bool largage = false;

// ===================== Journal (USB + trame LG vers la page DEBUG) =====================
void journal(const char *texte) {
  if (Serial) Serial.println(texte);
  char b[48] = "LG,";
  uint8_t n = 3;
  for (const char *c = texte; *c && n < 43; c++) b[n++] = *c == ',' ? ';' : (*c == '$' || *c == '*') ? ' ' : *c;
  b[n] = 0;
  protoEnvoyer(Serial1, b);
}

void envoyer(const char *corps, bool trace = true) {
  protoEnvoyer(Serial1, corps);
  if (trace) {
    char b[48];
    snprintf(b, sizeof(b), "> %s", corps);
    journal(b);
  }
}

void envoyerHI() {
  char b[16];
  snprintf(b, sizeof(b), "HI,%s,%d", FW_VERSION, PROTO_VERSION);
  envoyer(b);
}

void envoyerST() {
  char b[16];
  snprintf(b, sizeof(b), "ST,%c,%d", mode, mem.valide == 0x0F ? 1 : 0);
  envoyer(b);
}

void reponse(const char *type, const char *cmd, int code = -1) {
  char b[24];
  if (code < 0) snprintf(b, sizeof(b), "%s,%s", type, cmd);
  else snprintf(b, sizeof(b), "%s,%s,%d", type, cmd, code);
  envoyer(b);
}

// ===================== Calibration =====================
void debutCalibration() {
  mode = 'C';
  for (uint8_t i = 0; i < NB_AXES; i++) calMin[i] = calMax[i] = brut[i];
  journal("calibration : debut");
  envoyerST();
}

void finCalibration(bool garder) {
  if (garder) {
    for (uint8_t i = 0; i < NB_AXES; i++) {
      long course = calMax[i] - calMin[i];
      bool assez = i <= AX_RX ? course >= POT_COURSE_MINI : course >= ENC_COURSE_MINI;
      char b[40];
      snprintf(b, sizeof(b), "cal %s %ld..%ld %s", NOMS_AXES[i], calMin[i], calMax[i], assez ? "OK" : "garde");
      journal(b);
      if (!assez) continue;               // axe non bougé : l'ancienne calibration est conservée
      mem.mini[i] = calMin[i];
      mem.maxi[i] = calMax[i];
      mem.valide |= 1 << i;
    }
    enregistrer();
  }
  journal(garder ? "calibration : enregistree" : "calibration : annulee");
  mode = 'N';
  envoyerST();
}

void recentrer() {
  encY.write(0);
  encZ.write(0);
  journal("encodeurs recentres");
}

// ===================== Calcul des axes =====================
long borne(long v, long a, long b) { return v < a ? a : v > b ? b : v; }

// Potentiomètre : butées calibrées -> 0..1023
int axePot(uint8_t i) {
  long a = 0, b = 1023;
  if (mode == 'C') { a = calMin[i]; b = calMax[i]; }
  else if (mem.valide & (1 << i)) { a = mem.mini[i]; b = mem.maxi[i]; }
  if (b - a < 10) return brut[i];
  return borne((brut[i] - a) * 1023 / (b - a), 0, 1023);
}

// Palonnier : zéro = neutre = 512 ; chaque côté a sa propre course
int axePalonnier() {
  long a = -ENC_COURSE_DEFAUT, b = ENC_COURSE_DEFAUT, v = brut[AX_Y];
  if (mode == 'C') { a = calMin[AX_Y]; b = calMax[AX_Y]; }
  else if (mem.valide & (1 << AX_Y)) { a = mem.mini[AX_Y]; b = mem.maxi[AX_Y]; }
  if (v >= 0) return b > 0 ? borne(512 + v * 511 / b, 512, 1023) : 512;
  return a < 0 ? borne(512 - v * 512 / a, 0, 512) : 512;
}

// Aérofreins : zéro = rentrés = 0 ; course = butée la plus éloignée du zéro (quel que soit le sens de rotation)
int axeAerofreins() {
  long a = 0, b = ENC_COURSE_DEFAUT, v = brut[AX_Z];
  if (mode == 'C') { a = calMin[AX_Z]; b = calMax[AX_Z]; }
  else if (mem.valide & (1 << AX_Z)) { a = mem.mini[AX_Z]; b = mem.maxi[AX_Z]; }
  long course = -a > b ? a : b;
  if (mode != 'C' && !(mem.valide & (1 << AX_Z)) && v < 0) course = -ENC_COURSE_DEFAUT;   // sens inconnu
  if (course == 0) return 0;
  return borne(v * 1023 / course, 0, 1023);
}

void lireEntrees() {
  for (uint8_t i = 0; i <= AX_RX; i++) {
    int v = analogRead(i == AX_X ? PIN_X : PIN_RX);
    if (abs(v - brut[i]) > mem.zm) brut[i] = v;          // zone morte : supprime le tremblement
  }
  brut[AX_Y] = encY.read();
  brut[AX_Z] = encZ.read();
  if (mode == 'C')
    for (uint8_t i = 0; i < NB_AXES; i++) { calMin[i] = min(calMin[i], brut[i]); calMax[i] = max(calMax[i], brut[i]); }

  int v[NB_AXES] = {axePot(AX_X), axePot(AX_RX), axePalonnier(), axeAerofreins()};
  for (uint8_t i = 0; i < NB_AXES; i++) axes[i] = (mem.inv & (1 << i)) ? 1023 - v[i] : v[i];
  largage = digitalRead(PIN_LARGAGE) == LOW;
}

// Bouton SW1 (D5) : appui court = calibration / enregistrement ; appui long = annuler / recentrer
void boutonCalibration(uint32_t t) {
  static bool etat = false, longTraite = false;
  static uint32_t debut = 0, dernierChangement = 0;
  bool lu = digitalRead(PIN_CAL) == LOW;
  if (lu != etat && t - dernierChangement > 20) {
    etat = lu;
    dernierChangement = t;
    if (etat) { debut = t; longTraite = false; }
    else if (!longTraite) {                                   // relâché avant 2 s : appui court
      if (mode == 'N') debutCalibration(); else finCalibration(true);
    }
  }
  if (etat && !longTraite && t - debut >= DUREE_APPUI_LONG) {
    longTraite = true;
    if (mode == 'C') finCalibration(false); else recentrer();
  }
}

// ===================== Trames de l'instrument =====================
void traiterTrame() {
  ProtoLecteur &l = lecteur;
  if (!l.type("KA")) {
    char b[48] = "< ";
    for (uint8_t i = 0; i < l.nbChamps; i++) {
      if (i) strncat(b, ",", sizeof(b) - strlen(b) - 1);
      strncat(b, l.champs[i], sizeof(b) - strlen(b) - 1);
    }
    journal(b);
  }
  if (l.type("HI")) {
    static uint32_t dernierHI = 0;
    if (dernierHI && millis() - dernierHI < 1000) return;
    dernierHI = millis();
    envoyerHI();
    envoyerST();
  } else if (l.type("CC")) {
    const char *c = l.texte(1);
    if (!strcmp(c, "CAL")) {
      if (mode == 'C') { reponse("ER", c, 2); return; }
      reponse("OK", c);
      debutCalibration();
    } else if (!strcmp(c, "SAV") || !strcmp(c, "ANN")) {
      if (mode != 'C') { reponse("ER", c, 2); return; }
      reponse("OK", c);
      finCalibration(c[0] == 'S');
    } else if (!strcmp(c, "CTR")) {
      recentrer();
      reponse("OK", c);
    } else {
      reponse("ER", c, 1);
    }
  } else if (l.type("PG") || l.type("PS")) {
    const char *nom = l.texte(1);
    uint8_t *p = !strcmp(nom, "ZM") ? &mem.zm : !strcmp(nom, "INV") ? &mem.inv : !strcmp(nom, "VOL") ? &mem.vol : nullptr;
    int maxi = !strcmp(nom, "ZM") ? 20 : !strcmp(nom, "INV") ? 15 : 3;
    if (!p) { reponse("ER", l.champs[0], 1); return; }
    if (l.type("PS")) {
      long v = l.entier(2);
      if (l.nbChamps < 3 || v < 0 || v > maxi) { reponse("ER", "PS", 3); return; }
      *p = v;
      enregistrer();
    }
    char b[24];
    snprintf(b, sizeof(b), "PR,%s,%d", nom, *p);
    envoyer(b);
  }
}

// Valeurs des encodeurs pour l'instrument pendant la calibration (échelle 0..1023, butées relevées)
void envoyerCL(uint8_t i) {
  long mn, mx, br;
  if (i <= AX_RX) { mn = calMin[i]; mx = calMax[i]; br = brut[i]; }
  else if (i == AX_Y) {                   // neutre au milieu, ENC_COURSE_REF de chaque côté = plein écran
    mn = borne(512 + calMin[i] * 511 / ENC_COURSE_REF, 0, 1023);
    mx = borne(512 + calMax[i] * 511 / ENC_COURSE_REF, 0, 1023);
    br = axes[i];
  } else {                                // rentré à gauche
    long c = max(-calMin[i], calMax[i]);
    mn = 0;
    mx = borne(c * 1023 / ENC_COURSE_REF, 0, 1023);
    br = axes[i];
  }
  char b[40];
  snprintf(b, sizeof(b), "CL,%s,%ld,%ld,%ld", NOMS_AXES[i], mn, mx, br);
  envoyer(b, false);
}

// ===================== Setup / loop =====================
void setup() {
  Serial.begin(115200);                   // USB : journal (le joystick fonctionne sans moniteur ouvert)
  Serial1.begin(BAUDS);
  pinMode(0, INPUT_PULLUP);               // RX tirée au niveau haut : instrument absent = aucune trame parasite
  pinMode(PIN_LARGAGE, INPUT_PULLUP);
  pinMode(PIN_CAL, INPUT_PULLUP);
  pinMode(PIN_LED, OUTPUT);
  const uint8_t ENC_PINS[] = {2, 3, 7, 8};
  for (uint8_t p : ENC_PINS) pinMode(p, INPUT_PULLUP);      // encodeurs à collecteur ouvert

  charger();
  for (uint8_t i = 0; i <= AX_RX; i++) brut[i] = analogRead(i == AX_X ? PIN_X : PIN_RX);
  recentrer();

  Joystick.setXAxisRange(0, 1023);
  Joystick.setYAxisRange(0, 1023);
  Joystick.setZAxisRange(0, 1023);
  Joystick.setRxAxisRange(0, 1023);
  Joystick.begin(false);                  // envoi groupé, seulement quand une valeur change

  delay(300);
  envoyerHI();
  char b[40];
  snprintf(b, sizeof(b), "ptg82 boitier v%s cal %X", FW_VERSION, mem.valide);
  journal(b);
}

void loop() {
  uint32_t t = millis();

  while (Serial1.available())
    if (lecteur.recevoir(Serial1.read())) traiterTrame();

  boutonCalibration(t);
  lireEntrees();

  // Joystick : rapport USB dès qu'une valeur change
  static int dernier[NB_AXES] = {-1, -1, -1, -1};
  static bool dernierLargage = false;
  bool change = largage != dernierLargage;
  for (uint8_t i = 0; i < NB_AXES; i++) change |= axes[i] != dernier[i];
  if (change) {
    Joystick.setXAxis(axes[AX_X]);
    Joystick.setRxAxis(axes[AX_RX]);
    Joystick.setYAxis(axes[AX_Y]);
    Joystick.setZAxis(axes[AX_Z]);
    Joystick.setButton(0, largage);
    Joystick.sendState();
    memcpy(dernier, axes, sizeof(axes));
    dernierLargage = largage;
  }

  // Instrument
  static uint32_t tAX = 0, tST = 0, tCL = 0, tLog = 0;
  if (t - tAX >= 40) {                    // 25 / s
    tAX = t;
    char b[40];
    snprintf(b, sizeof(b), "AX,%d,%d,%d,%d,%d", axes[0], axes[1], axes[2], axes[3], largage ? 1 : 0);
    envoyer(b, false);
  }
  if (t - tST >= 500) {
    tST = t;
    protoEnvoyer(Serial1, mode == 'C' ? "ST,C,0" : (mem.valide == 0x0F ? "ST,N,1" : "ST,N,0"));
  }
  if (mode == 'C' && t - tCL >= 25) {     // un axe à la fois : 10 / s par axe
    tCL = t;
    static uint8_t i = 0;
    envoyerCL(i);
    i = (i + 1) % NB_AXES;
  }
  if (t - tLog >= 5000) {                 // état toutes les 5 s (page DEBUG de l'instrument)
    tLog = t;
    char b[48];
    snprintf(b, sizeof(b), "%c e%lu X%ld RX%ld Y%ld Z%ld", mode, lecteur.nbErreurs, brut[0], brut[1], brut[2], brut[3]);
    journal(b);
  }

  // LED L : allumée fixe en calibration, éteinte sinon
  digitalWrite(PIN_LED, mode == 'C');
}
