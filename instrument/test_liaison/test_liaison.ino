/*
  ptg82 Simu - instrument : firmware de TEST DE LA LIAISON SÉRIE avec la Leonardo
  Protocole v1 (documentation complète, § A4). À utiliser avec controler/test_liaison_leonardo sur la Leonardo.

  Au démarrage : animation de 10 s du club (PTG 82, Planeurs Tarn et Garonne), un appui sur un bouton la passe.

  En haut de l'écran : nom de la page, mode de la Leonardo (NORM / CALIB) et état de la liaison
  (rond plein = liaison OK, « ? » clignotant = aucune trame valide depuis 1 s).

  Pages, choisies avec la molette SÉLECTEUR (de gauche à droite) :
    1. COMMANDES : profondeur (X), gauchissement (RX), palonnier (Y), aérofreins (Z) reçus dans les trames AX,
       valeur et barre ; en calibration, butées reçues (trames CL) marquées au-dessus de chaque barre ;
       case LARG = bouton de largage.
       VALIDER = lancer la CALIBRATION GUIDÉE (CC,CAL) : 5 étapes, une consigne par commande avec sa barre et sa
       course relevée ; VALIDER = étape suivante, à la dernière CC,SAV (enregistrer) ; RETOUR = CC,ANN (annuler).
       Hors calibration, RETOUR = CC,CTR (recentrer).
    2. LIAISON : trames reçues valides et en erreur, trames envoyées, paramètres ZM / INV / VOL (lus par PG à
       l'arrivée sur la page), dernière réponse. VALIDER = PS,VOL (volume + 1, de 0 à 3).
    3. VERSIONS : firmware du boîtier (annoncé par HI), de l'instrument, protocole, date de compilation.
    4. DEBUG : journal de la Leonardo (trames LG) ; VALIDER = défilement (dernières lignes), RETOUR = pause ;
       en pause, la molette RÉGLAGE remonte dans le journal (à droite = lignes les plus récentes).
  Moniteur série USB (115200) : trames envoyées et reçues (sauf AX, CL, ST, LG, KA).

  Sûreté : sans trame valide pendant 1 s, « ? » ; HI renvoyé toutes les 2 s tant que la Leonardo n'a pas répondu.

  Arduino IDE : carte « Waveshare RP2040 Zero » (arduino-pico), bibliothèque « U8g2 ».
  Câblage : voir test_cablage.ino (écran SH1106 sur GP6/GP7, Serial1 TX GP0 / RX GP1, buzzer GP5...).
*/
#include <Arduino.h>
#include <Wire.h>
#include <U8g2lib.h>
#include "protocole.h"

U8G2_SH1106_128X64_NONAME_F_2ND_HW_I2C ecran(U8G2_R0, U8X8_PIN_NONE);

const uint32_t BAUDS = 38400;            // pas 115200 : la Leonardo (16 MHz) y émet à 117647 bauds (+2,1 %), trop d'erreurs ; 38400 : +0,2 %
const uint8_t PIN_SDA = 6, PIN_SCL = 7, PIN_TX = 0, PIN_RX = 1;
const uint32_t I2C_HZ = 400000;          // écran : 400 kHz pour une animation fluide (revenir à 100000 si l'image se brouille)
const uint8_t PIN_SELECTEUR = 26, PIN_REGLAGE = 27, PIN_VALIDER = 15, PIN_RETOUR = 10, PIN_BUZZER = 5;
const char *FW_VERSION = "T6";           // T = programme de test ; changer à chaque nouvelle version

enum Page { COMMANDES, LIAISON, VERSIONS, DEBUG, NB_PAGES };
const char *NOMS_PAGES[NB_PAGES] = {"COMMANDES", "LIAISON", "VERSIONS", "DEBUG"};
const char *NOMS_AXES[4] = {"X", "RX", "Y", "Z"};
const char *LIBELLES_AXES[4] = {"PROF X", "GAUC RX", "PALO Y", "AERO Z"};

ProtoLecteur lecteur;
uint32_t dernierRecu = 0, dernierEnvoi = 0, dernierHI = 0, nbEnvoyes = 0;
bool hiRecu = false;
char fwLeo[8] = "?", protoLeo[8] = "?";
int axes[4] = {0, 0, 0, 0}, boutons = 0;
int calMin[4] = {0, 0, 0, 0}, calMax[4] = {0, 0, 0, 0};
char mode = '?';
int calValide = 0;
int zm = -1, inv = -1, vol = -1;
char derniereReponse[22] = "-";
bool ecranOk = false;

// Calibration guidée (page COMMANDES) : -1 = pas en cours, 0..3 = une commande à la fois, 4 = enregistrement
const int NB_ETAPES = 5;
int etapeCal = -1;
uint32_t tDemandeCal = 0, messageJusqua = 0;
char message[26] = "";
const char *CONSIGNES[NB_ETAPES][2] = {
  {"Manche : tirer et", "pousser à fond"},
  {"Manche : à fond à", "gauche et à droite"},
  {"Palonnier : à fond", "des deux côtés"},
  {"Aérofreins : rentrer", "puis sortir à fond"},
  {"Palonnier au neutre,", "aérofreins rentrés"}};

// Animation de démarrage
const uint32_t DUREE_INTRO = 10000;
bool intro = true;
uint32_t debutIntro = 0;

// États des boutons (globaux : la fin de l'animation les initialise pour qu'un appui ne compte pas deux fois)
bool eV = false, eR = false;
uint32_t dV = 0, dR = 0;

// Journal de la Leonardo (trames LG) : mémoire circulaire des NB_LOG dernières lignes
const int NB_LOG = 64, LG_LIGNE = 44, NB_VISIBLES = 6;
char journal[NB_LOG][LG_LIGNE];
uint32_t nbLog = 0;                       // nombre total de lignes reçues
bool defilement = true;
uint32_t finPause = 0;                    // nbLog au moment de la pause

void ajouterLog(const char *texte) {
  char *l = journal[nbLog % NB_LOG];
  strncpy(l, texte, LG_LIGNE - 1);
  l[LG_LIGNE - 1] = 0;
  nbLog++;
}

// L'écran répond-il sur le bus I2C ? S'il réapparaît (démarrage plus lent que le RP2040, alimentation par F6),
// on le réinitialise.
void verifierEcran() {
  Wire1.beginTransmission(0x3C);
  bool present = Wire1.endTransmission() == 0;
  if (present && !ecranOk) ecran.begin();
  if (present != ecranOk) Serial.printf("ecran %s\n", present ? "present" : "ABSENT");
  ecranOk = present;
}

void envoyer(const char *corps) {
  protoEnvoyer(Serial1, corps);
  nbEnvoyes++;
  dernierEnvoi = millis();
  if (strcmp(corps, "KA")) Serial.printf("envoi  $%s\n", corps);
}

void envoyerHI() {
  char b[16];
  snprintf(b, sizeof(b), "HI,%s,%d", FW_VERSION, PROTO_VERSION);
  envoyer(b);
  dernierHI = millis();
}

int indiceAxe(const char *nom) {
  for (int i = 0; i < 4; i++) if (!strcmp(nom, NOMS_AXES[i])) return i;
  return -1;
}

void traiterTrame() {
  ProtoLecteur &l = lecteur;
  dernierRecu = millis();
  if (l.type("AX")) {
    for (int i = 0; i < 4; i++) axes[i] = l.entier(i + 1);
    boutons = l.entier(5);
    return;
  }
  if (l.type("CL")) {
    int i = indiceAxe(l.texte(1));
    if (i >= 0) { calMin[i] = l.entier(2); calMax[i] = l.entier(3); }
    return;
  }
  if (l.type("ST")) {
    mode = l.texte(1)[0];
    calValide = l.entier(2);
    bool recent = millis() - tDemandeCal < 1500;          // ST peut arriver avant la prise en compte de CC,CAL
    if (mode == 'N' && etapeCal >= 0 && !recent) etapeCal = -1;   // calibration terminée ailleurs
    if (mode == 'C' && etapeCal < 0 && !recent) etapeCal = 0;     // calibration lancée par SW1 du boîtier
    return;
  }
  if (l.type("LG")) {                     // le découpage a coupé le texte aux virgules : on le recolle
    char b[LG_LIGNE] = "";
    for (uint8_t i = 1; i < l.nbChamps; i++) {
      if (i > 1) strncat(b, ",", sizeof(b) - strlen(b) - 1);
      strncat(b, l.champs[i], sizeof(b) - strlen(b) - 1);
    }
    ajouterLog(b);
    return;
  }
  Serial.print("recu   ");
  for (uint8_t i = 0; i < l.nbChamps; i++) { if (i) Serial.print(','); Serial.print(l.champs[i]); }
  Serial.println();
  if (l.type("HI")) {
    hiRecu = true;
    strncpy(fwLeo, l.texte(1), sizeof(fwLeo) - 1);
    strncpy(protoLeo, l.texte(2), sizeof(protoLeo) - 1);
  } else if (l.type("PR")) {
    if (!strcmp(l.texte(1), "ZM")) zm = l.entier(2);
    else if (!strcmp(l.texte(1), "INV")) inv = l.entier(2);
    else if (!strcmp(l.texte(1), "VOL")) vol = l.entier(2);
  }
  if (l.type("OK") || l.type("ER") || l.type("PR")) {
    snprintf(derniereReponse, sizeof(derniereReponse), "%s,%s%s%s", l.champs[0], l.texte(1),
             l.nbChamps > 2 ? "," : "", l.texte(2));
    if (l.type("ER")) tone(PIN_BUZZER, 300, 150);
  }
  if (l.type("OK") && (!strcmp(l.texte(1), "SAV") || !strcmp(l.texte(1), "ANN"))) {
    strcpy(message, l.texte(1)[0] == 'S' ? "Calibration enregistrée" : "Calibration annulée");
    messageJusqua = millis() + 3000;
    if (l.texte(1)[0] == 'S') { tone(PIN_BUZZER, 1500, 60); }
  }
}

// Bouton avec anti-rebond : renvoie true une seule fois par appui
bool appui(uint8_t pin, bool &etat, uint32_t &depuis) {
  bool lu = digitalRead(pin) == LOW;
  uint32_t t = millis();
  if (lu != etat && t - depuis > 25) {
    etat = lu;
    depuis = t;
    return lu;
  }
  return false;
}

// Page choisie par la molette SÉLECTEUR : 4 zones égales, avec une marge (hystérésis) entre deux zones
int lirePage(int page) {
  int sel = analogRead(PIN_SELECTEUR);
  const int zone = 4096 / NB_PAGES, marge = 150;
  int centre = page * zone + zone / 2;
  if (abs(sel - centre) <= zone / 2 + marge) return page;
  return constrain(sel / zone, 0, NB_PAGES - 1);
}

void setup() {
  Serial.begin(115200);
  Wire1.setSDA(PIN_SDA);
  Wire1.setSCL(PIN_SCL);
  Wire1.setClock(I2C_HZ);
  Wire1.begin();
  ecran.setI2CAddress(0x3C * 2);
  ecran.setBusClock(I2C_HZ);
  delay(500);                             // laisser l'écran démarrer (alimentation par F6)
  verifierEcran();
  Serial1.setTX(PIN_TX);
  Serial1.setRX(PIN_RX);
  Serial1.setFIFOSize(1024);              // l'envoi d'une image à l'écran bloque ~90 ms : 32 octets par défaut
  Serial1.begin(BAUDS);                   // ne suffisent pas (la Leonardo envoie ~1 ko/s), des trames étaient perdues
  analogReadResolution(12);
  pinMode(PIN_VALIDER, INPUT_PULLUP);
  pinMode(PIN_RETOUR, INPUT_PULLUP);
  pinMode(PIN_BUZZER, OUTPUT);
  envoyerHI();
  debutIntro = millis();
}

// --- Animation de démarrage -------------------------------------------------------------------------------------
// Planeur vu de dessus, nez vers +x, en pixels à l'échelle 1 : grandes ailes fines, fuselage effilé, empennage en T.
const int8_t TRIANGLES_PLANEUR[][6] = {
  {2, 0, 1, -22, 0, -22}, {2, 0, 0, -22, -2, 0},           // aile gauche
  {2, 0, 1, 22, 0, 22}, {2, 0, 0, 22, -2, 0},              // aile droite
  {12, 0, 5, -2, 5, 2},                                    // avant du fuselage (verrière)
  {-12, -6, -14, -6, -14, 6}, {-12, -6, -14, 6, -12, 6}};  // stabilisateur

void planeur(float cx, float cy, float cap, float echelle) {
  float c = cos(cap) * echelle, s = sin(cap) * echelle;
  auto px = [&](float x, float y) { return (int)lround(cx + x * c - y * s); };
  auto py = [&](float x, float y) { return (int)lround(cy + x * s + y * c); };
  for (auto &t : TRIANGLES_PLANEUR)
    ecran.drawTriangle(px(t[0], t[1]), py(t[0], t[1]), px(t[2], t[3]), py(t[2], t[3]), px(t[4], t[5]), py(t[4], t[5]));
  ecran.drawLine(px(12, 0), py(12, 0), px(-14, 0), py(-14, 0));   // fuselage
}

void nuage(int x, int y) {
  ecran.drawCircle(x, y, 4);
  ecran.drawCircle(x + 6, y - 3, 5);
  ecran.drawCircle(x + 13, y, 4);
  ecran.drawHLine(x, y + 4, 14);
}

// t = temps écoulé depuis le début (ms). 0-3,5 s : le planeur traverse l'écran et monte (il rapetisse) ;
// ensuite il spirale dans un thermique (avec les bips du variomètre) pendant que le nom du club s'écrit.
void dessinerIntro(uint32_t t) {
  ecran.clearBuffer();
  for (int k = 0; k < 3; k++) {                       // nuages qui dérivent lentement vers la gauche
    int x = 140 - (int)((t / 120 + k * 50) % 170);
    nuage(x, 7 + 2 * k);                              // bande du haut : ne recouvre pas le texte
  }
  const float CX = 108, CY = 28, RAYON = 10;          // centre du thermique
  const uint32_t T1 = 3500;
  if (t < T1) {
    float f = t / (float)T1;
    float x = -25 + f * (CX + 25);
    float y = CY + RAYON + 4 * sin(f * 6.28f) * (1 - f);
    float cap = -0.25f * cos(f * 6.28f) * (1 - f);    // léger tangage de la trajectoire
    planeur(x, y, cap, f < 0.6f ? 0.8f : 0.8f - (f - 0.6f) / 0.4f * 0.3f);
  } else {
    float a = (t - T1) * 6.2832f / 2500;              // un tour en 2,5 s
    planeur(CX + RAYON * sin(a), CY + RAYON * cos(a), -a, 0.5f);
    int x = min(2, -90 + (int)((t - T1) / 8));        // « PTG 82 » glisse depuis la gauche
    ecran.setFont(u8g2_font_helvB18_tr);
    ecran.drawStr(x, 36, "PTG 82");
    if (t > 5000) {                                   // nom du club, lettre par lettre
      const char *nom = "Planeurs Tarn et Garonne";
      char b[32];
      int n = min((int)strlen(nom), (int)((t - 5000) / 80));
      strncpy(b, nom, n);
      b[n] = 0;
      ecran.setFont(u8g2_font_5x7_tf);
      ecran.drawStr(2, 52, b);
    }
    static uint32_t dernierBip = 0;                   // variomètre : bips de plus en plus aigus
    if (t - dernierBip >= 350) {
      dernierBip = t;
      tone(PIN_BUZZER, 700 + (t - T1) * 500 / (DUREE_INTRO - T1), 35);
    }
  }
  ecran.drawHLine(0, 63, t * 128 / DUREE_INTRO);      // progression
  ecran.sendBuffer();
}

// --- Dessin des pages ------------------------------------------------------------------------------------------
void entete(int page, bool liaison, uint32_t t) {
  ecran.setFont(u8g2_font_6x10_tf);
  ecran.drawStr(0, 9, NOMS_PAGES[page]);
  if (page == DEBUG) ecran.drawStr(40, 9, defilement ? "> DEFIL" : "|| PAUSE");
  else ecran.drawStr(86, 9, mode == 'C' ? "CALIB" : mode == 'N' ? "NORM" : "-");
  if (liaison) ecran.drawDisc(123, 5, 3);
  else if ((t / 300) % 2) ecran.drawStr(120, 9, "?");
  ecran.drawHLine(0, 11, 128);
}

// Calibration guidée : consigne, barre de la commande concernée avec les butées relevées, course en %
void pageCalibration() {
  ecran.setFont(u8g2_font_6x10_tf);
  ecran.drawUTF8(0, 22, CONSIGNES[etapeCal][0]);
  ecran.drawUTF8(0, 32, CONSIGNES[etapeCal][1]);
  ecran.setFont(u8g2_font_5x7_tf);
  char b[32];
  if (etapeCal < 4) {
    int i = etapeCal;
    ecran.drawFrame(0, 37, 128, 9);
    ecran.drawBox(1, 38, (long)constrain(axes[i], 0, 1023) * 126 / 1023, 7);
    int course = 0;
    if (calMax[i] >= calMin[i]) {
      ecran.drawVLine(1 + (long)calMin[i] * 126 / 1023, 34, 3);    // butées relevées par la Leonardo
      ecran.drawVLine(1 + (long)calMax[i] * 126 / 1023, 34, 3);
      course = (calMax[i] - calMin[i]) * 100L / 1023;
    }
    snprintf(b, sizeof(b), "%s %4d  course %d%%", LIBELLES_AXES[i], axes[i], course);
    ecran.drawStr(0, 54, b);
  } else {
    ecran.drawUTF8(0, 46, "Courses relevées.");
  }
  snprintf(b, sizeof(b), "%d/%d  VAL:%s RET:annul", etapeCal + 1, NB_ETAPES, etapeCal < 4 ? "suite" : "enreg.");
  ecran.drawStr(0, 63, b);
}

void pageCommandes() {
  if (mode == 'C' && etapeCal >= 0) { pageCalibration(); return; }
  ecran.setFont(u8g2_font_5x7_tf);
  const int x0 = 62, lg = 64;
  for (int i = 0; i < 4; i++) {
    int y = 21 + 10 * i;
    char b[8];
    ecran.drawStr(0, y, LIBELLES_AXES[i]);
    snprintf(b, sizeof(b), "%4d", axes[i]);
    ecran.drawStr(38, y, b);
    ecran.drawFrame(x0, y - 6, lg + 2, 6);
    ecran.drawBox(x0 + 1, y - 5, (long)constrain(axes[i], 0, 1023) * lg / 1023, 4);
    if (mode == 'C' && calMax[i] >= calMin[i]) {           // butées relevées en calibration
      ecran.drawVLine(x0 + 1 + (long)calMin[i] * lg / 1023, y - 8, 2);
      ecran.drawVLine(x0 + 1 + (long)calMax[i] * lg / 1023, y - 8, 2);
    }
  }
  ecran.drawStr(0, 63, "LARG");
  ecran.drawFrame(22, 57, 6, 6);
  if (boutons & 1) ecran.drawBox(23, 58, 4, 4);
  if (millis() < messageJusqua) ecran.drawUTF8(32, 63, message);
  else ecran.drawStr(36, 63, mode == 'C' ? "VAL:enr RET:annul" : "VAL:calib RET:ctr");
}

void pageLiaison() {
  char b[26];
  snprintf(b, sizeof(b), "recu %lu err %lu", lecteur.nbOk, lecteur.nbErreurs);
  ecran.drawStr(0, 23, b);
  snprintf(b, sizeof(b), "envoye %lu cal %d", nbEnvoyes, calValide);
  ecran.drawStr(0, 34, b);
  snprintf(b, sizeof(b), "ZM %d INV %d VOL %d", zm, inv, vol);
  ecran.drawStr(0, 45, b);
  snprintf(b, sizeof(b), "> %s", derniereReponse);
  ecran.drawStr(0, 56, b);
  ecran.setFont(u8g2_font_5x7_tf);
  ecran.drawStr(0, 64, "VAL: volume +1");
}

void pageVersions() {
  char b[26];
  snprintf(b, sizeof(b), "Boitier    fw %s", fwLeo);
  ecran.drawStr(0, 23, b);
  snprintf(b, sizeof(b), "Instrument fw %s", FW_VERSION);
  ecran.drawStr(0, 34, b);
  snprintf(b, sizeof(b), "Protocole  %s / %d", protoLeo, PROTO_VERSION);
  ecran.drawStr(0, 45, b);
  ecran.setFont(u8g2_font_5x7_tf);
  snprintf(b, sizeof(b), "compile %s", __DATE__);   // date de compilation du firmware de l'instrument
  ecran.drawStr(0, 58, b);
}

void pageDebug() {
  ecran.setFont(u8g2_font_5x7_tf);
  uint32_t fin = nbLog;                   // indice (exclu) de la dernière ligne affichée
  if (!defilement) {
    uint32_t premier = nbLog > (uint32_t)NB_LOG ? nbLog - NB_LOG : 0;       // plus ancienne ligne encore en mémoire
    if (finPause < premier + NB_VISIBLES) finPause = min(nbLog, premier + NB_VISIBLES);   // pause trop ancienne
    uint32_t reculMax = finPause - premier > (uint32_t)NB_VISIBLES ? finPause - premier - NB_VISIBLES : 0;
    uint32_t recul = (uint32_t)(4095 - analogRead(PIN_REGLAGE)) * reculMax / 4095;   // RÉGLAGE à droite = plus récent
    fin = finPause - recul;
  }
  if (nbLog == 0) { ecran.drawStr(0, 22, "(aucun journal recu)"); return; }
  for (int k = 0; k < NB_VISIBLES; k++) {
    long i = (long)fin - NB_VISIBLES + k;
    if (i < 0 || i < (long)nbLog - NB_LOG) continue;     // ligne inexistante ou déjà écrasée
    ecran.drawStr(0, 20 + 9 * k, journal[i % NB_LOG]);   // 25 caractères visibles par ligne
  }
}

void loop() {
  while (Serial1.available()) {
    if (lecteur.recevoir(Serial1.read())) traiterTrame();
  }
  uint32_t t = millis();                  // lue APRÈS les trames : sinon dernierRecu > t et la différence
  bool liaison = dernierRecu && t - dernierRecu < 1000;   // (non signée) devient énorme
  if (!liaison) hiRecu = false;
  if (!hiRecu && t - dernierHI >= 2000) envoyerHI();
  if (t - dernierEnvoi >= 1000) envoyer("KA");

  if (intro) {
    bool bouton = digitalRead(PIN_VALIDER) == LOW || digitalRead(PIN_RETOUR) == LOW;
    if (t - debutIntro < DUREE_INTRO && !bouton) {
      static uint32_t derniereImage = 0;
      if (ecranOk && t - derniereImage >= 40) { derniereImage = t; dessinerIntro(t - debutIntro); }
      return;
    }
    intro = false;                        // fin de l'animation : un bouton encore appuyé ne doit pas agir
    eV = digitalRead(PIN_VALIDER) == LOW;
    eR = digitalRead(PIN_RETOUR) == LOW;
    noTone(PIN_BUZZER);
  }

  static int page = COMMANDES;
  int nouvelle = lirePage(page);
  if (nouvelle != page) {
    page = nouvelle;
    tone(PIN_BUZZER, 2200, 6);
    if (page == LIAISON) { envoyer("PG,ZM"); envoyer("PG,INV"); envoyer("PG,VOL"); }
  }

  if (appui(PIN_VALIDER, eV, dV)) {
    tone(PIN_BUZZER, 1800, 40);
    if (page == COMMANDES) {
      if (mode != 'C') { envoyer("CC,CAL"); etapeCal = 0; tDemandeCal = t; }
      else if (etapeCal < 0) etapeCal = 0;
      else if (etapeCal < NB_ETAPES - 1) etapeCal++;
      else { envoyer("CC,SAV"); etapeCal = -1; tDemandeCal = t; }
    } else if (page == LIAISON) {
      char b[16];
      snprintf(b, sizeof(b), "PS,VOL,%d", vol < 0 ? 0 : (vol + 1) % 4);
      envoyer(b);
    } else if (page == DEBUG) defilement = true;
  }
  if (appui(PIN_RETOUR, eR, dR)) {
    tone(PIN_BUZZER, 600, 60);
    if (page == COMMANDES) {
      if (mode == 'C') { envoyer("CC,ANN"); etapeCal = -1; tDemandeCal = t; }
      else envoyer("CC,CTR");
    }
    else if (page == DEBUG && defilement) { defilement = false; finPause = nbLog; }
  }

  static uint32_t dernierControle = 0;
  if (t - dernierControle >= 1000) { dernierControle = t; verifierEcran(); }
  static uint32_t dernierAffichage = 0;
  if (!ecranOk || t - dernierAffichage < 100) return;   // 10 images / s
  dernierAffichage = t;
  ecran.clearBuffer();
  entete(page, liaison, t);
  switch (page) {
    case COMMANDES: pageCommandes(); break;
    case LIAISON: pageLiaison(); break;
    case VERSIONS: pageVersions(); break;
    default: pageDebug(); break;
  }
  ecran.sendBuffer();
}
