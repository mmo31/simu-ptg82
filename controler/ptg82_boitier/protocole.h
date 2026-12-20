// ptg82 Simu - protocole série Leonardo <-> faux instrument, spécification v1
// (documentation complète, § A4). Fichier IDENTIQUE dans les deux programmes :
//   controler/test_liaison_leonardo/protocole.h  et  instrument/test_liaison/protocole.h
//
// Trame : $CORPS*CS\n   CORPS = TYPE,champ1,champ2,...   CS = OU exclusif des caractères de CORPS (2 chiffres hexa)
// Tout ce qui précède '$' est ignoré ; '\r' est ignoré ; trame > 64 caractères ou somme fausse = ignorée.
#pragma once
#include <Arduino.h>

#define PROTO_VERSION 1
#define PROTO_LG_MAX 64
#define PROTO_NB_CHAMPS 10

inline uint8_t protoSomme(const char *s) {
  uint8_t x = 0;
  while (*s) x ^= (uint8_t)*s++;
  return x;
}

// Envoie une trame complète ; corps sans '$' ni somme, par ex. "AX,512,498,511,0,0"
inline void protoEnvoyer(Stream &port, const char *corps) {
  static const char hexa[] = "0123456789ABCDEF";
  uint8_t x = protoSomme(corps);
  port.write('$');
  port.print(corps);
  port.write('*');
  port.write(hexa[x >> 4]);
  port.write(hexa[x & 15]);
  port.write('\n');
}

// Reconstitue les trames caractère par caractère, sans jamais attendre
struct ProtoLecteur {
  char tampon[PROTO_LG_MAX + 1];
  uint8_t lg = 0;
  bool dansTrame = false;
  uint32_t nbOk = 0, nbErreurs = 0;
  char *champs[PROTO_NB_CHAMPS];
  uint8_t nbChamps = 0;

  // Renvoie true quand une trame valide vient d'être complétée : champs[0] = type, champs[1..] = valeurs
  bool recevoir(char c) {
    if (c == '$') { dansTrame = true; lg = 0; return false; }
    if (!dansTrame || c == '\r') return false;
    if (c == '\n') { dansTrame = false; return terminer(); }
    if (lg >= PROTO_LG_MAX) { dansTrame = false; nbErreurs++; return false; }
    tampon[lg++] = c;
    return false;
  }

  bool terminer() {
    tampon[lg] = 0;
    char *etoile = strrchr(tampon, '*');
    if (!etoile || strlen(etoile) != 3) { nbErreurs++; return false; }
    *etoile = 0;
    if (protoSomme(tampon) != (uint8_t)strtoul(etoile + 1, nullptr, 16)) { nbErreurs++; return false; }
    nbChamps = 0;
    char *p = tampon;
    while (nbChamps < PROTO_NB_CHAMPS) {
      champs[nbChamps++] = p;
      char *v = strchr(p, ',');
      if (!v) break;
      *v = 0;
      p = v + 1;
    }
    nbOk++;
    return true;
  }

  bool type(const char *t) const { return strcmp(champs[0], t) == 0; }
  const char *texte(uint8_t i) const { return i < nbChamps ? champs[i] : ""; }
  long entier(uint8_t i) const { return i < nbChamps ? atol(champs[i]) : 0; }
};
