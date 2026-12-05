"""
Source unique de la conception du shield XLR (schéma + PCB).

Les deux générateurs (gen_sch.py, gen_pcb.py) lisent ce fichier :
modifier le câblage ICI, puis régénérer, pour garder schéma et PCB cohérents.

Convention XLR 5 (tous les connecteurs) :
  pin 1 = GND, pin 2 = +5V_SENS (après polyfuse), pin 3/4/5 = signaux, G = masse du boîtier XLR.
Chaîne d'un signal : XLR -> net "X_<SIG>" (côté câble, protégé ESD) -> 220 ohms -> net "<SIG>" (côté Arduino).
"""
import uuid

PROJECT = "xlr_shield"
NS = uuid.UUID("6f1c2b0e-4a52-4d2e-9a77-5b1f3c9d2e10")


def uid(*parts):
    """UUID déterministe : schéma et PCB retrouvent les mêmes identifiants."""
    return str(uuid.uuid5(NS, "/".join(parts)))


ROOT_UUID = uid("root-sheet")

# ---------------------------------------------------------------------------
# Signaux : (nom, broche Arduino, connecteur, pin XLR, description)
# ---------------------------------------------------------------------------
SIGNALS = [
    ("AXIS_X",   "A0",  "J1", "3", "Potentiomètre profondeur"),
    ("AXIS_RX",  "A1",  "J2", "3", "Potentiomètre gauchissement"),
    ("ENC_Y_A",  "D2",  "J3", "3", "Encodeur palonnier voie A"),
    ("ENC_Y_B",  "D3",  "J3", "4", "Encodeur palonnier voie B"),
    ("ENC_Z_A",  "D7",  "J4", "3", "Encodeur aérofreins voie A"),
    ("ENC_Z_B",  "D8",  "J4", "4", "Encodeur aérofreins voie B"),
    ("BTN_0",    "D4",  "J5", "3", "Bouton joystick #0"),
    ("INST_RX",  "D0",  "J6", "4", "Faux instrument -> Leonardo (Serial1 RX)"),
    ("BTN_CAL",  "D5",  "J6", "5", "Bouton de calibration"),
    ("SPARE_A2", "A2",  "J7", "3", "Réserve 1, signal 1"),
    ("SPARE_A4", "A4",  "J7", "4", "Réserve 1, signal 2"),
    ("SPARE_A3", "A3",  "J8", "3", "Réserve 2, signal 1"),
    ("SPARE_A5", "A5",  "J8", "4", "Réserve 2, signal 2"),
]
# Ligne TX vers l'instrument (3,3 V) : pont diviseur au lieu de la 220 ohms.
TX_SIGNAL = ("INST_TX", "D1", "J6", "3", "Leonardo -> faux instrument (Serial1 TX, 3,3 V)")

# Numéro de pin du symbole MCU_Module:Arduino_Leonardo pour chaque broche
ARDUINO_PIN = {
    "A0": "9", "A1": "10", "A2": "11", "A3": "12", "A4": "13", "A5": "14",
    "D0": "15", "D1": "16", "D2": "17", "D3": "18", "D4": "19", "D5": "20",
    "D6": "21", "D7": "22", "D8": "23", "D9": "24", "D10": "25", "D11": "26",
    "D12": "27", "D13": "28",
}

XLR = [
    # ref, faisceau / libellé sérigraphie
    ("J1", "F1 PROFONDEUR"),
    ("J2", "F2 GAUCHISSEMENT"),
    ("J3", "F3 PALONNIER"),
    ("J4", "F4 AEROFREINS"),
    ("J5", "F5 BOUTON"),
    ("J6", "F6 INSTRUMENT"),
    ("J7", "F7 RESERVE 1"),
    ("J8", "F8 RESERVE 2"),
]

FP_R = "Resistor_SMD:R_0805_2012Metric"
FP_C = "Capacitor_SMD:C_0805_2012Metric"


def build():
    """Retourne la liste des composants : dict(ref, lib, value, fp, pins{num: net|None}, fields, sch(x,y,rot))."""
    comps = []

    def add(ref, lib, value, fp, pins, sch, fields=None, desc=""):
        comps.append(dict(ref=ref, lib=lib, value=value, fp=fp, pins=pins,
                          sch=sch, fields=fields or {}, desc=desc, uuid=uid("sym", ref)))

    # --- Arduino Leonardo -------------------------------------------------
    ard = {str(n): None for n in range(1, 33)}
    ard.update({"5": "+5V", "6": "GND", "7": "GND", "29": "GND"})
    for name, pin, *_ in SIGNALS + [TX_SIGNAL]:
        ard[ARDUINO_PIN[pin]] = name
    add("ARD1", "MCU_Module:Arduino_Leonardo", "Arduino_Leonardo",
        "xlr_shield:Arduino_Leonardo_Shield", ard, (73.66, 101.6, 0),
        desc="Arduino Leonardo (shield empilé)")

    # --- Connecteurs XLR ------------------------------------------------
    sig_by_pin = {(c, p): n for n, _, c, p, _ in SIGNALS + [TX_SIGNAL]}
    for i, (ref, label) in enumerate(XLR):
        pins = {"1": "GND", "2": "+5V_SENS", "G": "GND"}
        for p in ("3", "4", "5"):
            n = sig_by_pin.get((ref, p))
            pins[p] = ("X_" + n) if n else None
        col, row = divmod(i, 4)
        add(ref, "Connector_Audio:XLR5_Ground", "XLR5_F " + label,
            "Connector_Audio:Jack_XLR_Neutrik_NC5FAH_Horizontal", pins,
            (330.2 + col * 50.8, 50.8 + row * 55.88, 0),
            fields={"MPN": "Neutrik NC5FAH (ou équivalent)"}, desc=label)

    # --- Résistances série 220 ohms ---------------------------------------
    for i, (name, *_rest) in enumerate(SIGNALS):
        add("R%d" % (i + 1), "Device:R", "220", FP_R,
            {"1": "X_" + name, "2": name}, (157.48, 30.48 + i * 10.16, 90),
            fields={"LCSC": "C17557"})

    # --- Pont diviseur TX (5 V -> 3,3 V) ----------------------------------
    add("R14", "Device:R", "1k", FP_R, {"1": "INST_TX", "2": "X_INST_TX"},
        (157.48, 175.26, 90), fields={"LCSC": "C17513"})
    add("R15", "Device:R", "2k", FP_R, {"1": "X_INST_TX", "2": "GND"},
        (172.72, 187.96, 0), fields={"LCSC": "C17604"})

    # --- Protection ESD (4 x SRV05-4, 14 lignes) ---------------------------
    # Regroupement géographique (lignes de connecteurs voisins sur le PCB)
    esd_groups = [
        ["X_AXIS_X", "X_AXIS_RX", "X_ENC_Y_A", "X_ENC_Y_B"],     # J1, J2, J3 (bord bas)
        ["X_ENC_Z_A", "X_ENC_Z_B", "X_SPARE_A3", "X_SPARE_A5"],  # J4 (bas) + J8 (droite)
        ["X_SPARE_A2", "X_SPARE_A4", "X_INST_TX", "X_INST_RX"],  # J7 + J6 (droite)
        ["X_BTN_CAL", "X_BTN_0", None, None],                    # J6 + J5 (droite)
    ]
    io_pins = ["1", "3", "4", "6"]
    for u in range(4):
        pins = {"2": "GND", "5": "+5V_SENS"}
        for k, p in enumerate(io_pins):
            pins[p] = esd_groups[u][k]
        add("U%d" % (u + 1), "Power_Protection:SRV05-4", "SRV05-4",
            "Package_TO_SOT_SMD:SOT-23-6", pins, (243.84, 38.1 + u * 45.72, 0),
            fields={"MPN": "ProTek SRV05-4-P-T7", "LCSC": "C85364"})

    # --- Alimentation capteurs ------------------------------------------
    add("F1", "Device:Polyfuse", "300mA hold", "Fuse:Fuse_1812_4532Metric",
        {"1": "+5V", "2": "+5V_SENS"}, (45.72, 200.66, 90),
        fields={"MPN": "TECHFUSE mSMD030 (1812, 0,3 A)", "LCSC": "C18331"})
    for i in range(4):
        add("C%d" % (i + 1), "Device:C", "100nF", FP_C, {"1": "+5V_SENS", "2": "GND"},
            (66.04 + i * 10.16, 220.98, 0), fields={"LCSC": "C49678"})
    add("C5", "Device:C", "10uF", FP_C, {"1": "+5V_SENS", "2": "GND"},
        (106.68, 220.98, 0), fields={"LCSC": "C15850"})

    # --- LED témoin ---------------------------------------------------------
    add("R16", "Device:R", "1k", FP_R, {"1": "+5V_SENS", "2": "LED_A"},
        (127.0, 213.36, 0), fields={"LCSC": "C17513"})
    add("D1", "Device:LED", "LED verte", "LED_SMD:LED_0805_2012Metric",
        {"2": "LED_A", "1": "GND"}, (127.0, 231.14, 90),
        fields={"MPN": "KENTO KT-0805G", "LCSC": "C2297"})

    # --- Bouton de calibration sur la carte ---------------------------------
    add("SW1", "Switch:SW_Push", "CALIBRATION", "Button_Switch_THT:SW_PUSH_6mm_H5mm",
        {"1": "BTN_CAL", "2": "GND"}, (157.48, 220.98, 0))

    # --- Drapeau d'alimentation pour l'ERC --------------------------------
    add("#FLG01", "power:PWR_FLAG", "PWR_FLAG", "", {"1": "GND"}, (45.72, 241.3, 0))
    return comps


def nets(comps):
    out = {}
    for c in comps:
        for p, n in c["pins"].items():
            if n:
                out.setdefault(n, []).append((c["ref"], p))
    return out


if __name__ == "__main__":
    cs = build()
    for n, members in sorted(nets(cs).items()):
        print("%-12s %s" % (n, " ".join("%s.%s" % m for m in members)))
