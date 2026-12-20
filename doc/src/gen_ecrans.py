"""
Génère les images des écrans du faux instrument pour la documentation (doc/img/ecran_*.png).

Reproduit le dessin du firmware instrument/test_liaison/test_liaison.ino (écran OLED 128 × 64) :
mêmes positions, mêmes textes. Les polices u8g2 sont remplacées par Consolas sans lissage.
Usage : python doc/src/gen_ecrans.py
"""
import math
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.normpath(os.path.join(HERE, "..", "img"))
F6x10 = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 10)
F5x7 = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 8)
FB18 = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 19)
ECHELLE = 5
ENCRE = (120, 200, 255)          # écran OLED bleu / blanc
FOND = (8, 10, 16)

LIBELLES = ["PROF X", "GAUC RX", "PALO Y", "AERO Z"]
CONSIGNES = [("Manche : tirer et", "pousser à fond"), ("Manche : à fond à", "gauche et à droite"),
             ("Palonnier : à fond", "des deux côtés"), ("Aérofreins : rentrer", "puis sortir à fond"),
             ("Palonnier au neutre,", "aérofreins rentrés")]


class Ecran:
    def __init__(self):
        self.im = Image.new("1", (128, 64), 0)
        self.d = ImageDraw.Draw(self.im)
        self.d.fontmode = "1"

    def txt(self, x, y_base, t, f=F6x10):
        # u8g2 positionne le texte par sa ligne de base
        asc = f.getmetrics()[0]
        self.d.text((x, y_base - asc + 1), t, font=f, fill=1)

    def hline(self, x, y, w):
        self.d.line([(x, y), (x + w - 1, y)], fill=1)

    def vline(self, x, y, h):
        self.d.line([(x, y), (x, y + h - 1)], fill=1)

    def frame(self, x, y, w, h):
        self.d.rectangle([x, y, x + w - 1, y + h - 1], outline=1)

    def box(self, x, y, w, h):
        if w > 0:
            self.d.rectangle([x, y, x + w - 1, y + h - 1], fill=1)

    def disc(self, x, y, r):
        self.d.ellipse([x - r, y - r, x + r, y + r], fill=1)

    def sauver(self, nom):
        im = self.im.convert("L").resize((128 * ECHELLE, 64 * ECHELLE), Image.NEAREST)
        rgb = Image.new("RGB", im.size, FOND)
        rgb.paste(Image.new("RGB", im.size, ENCRE), mask=im)
        cadre = Image.new("RGB", (rgb.width + 40, rgb.height + 40), (40, 44, 52))
        cadre.paste(rgb, (20, 20))
        cadre.save(os.path.join(IMG, nom))
        print("écrit :", nom)


def entete(e, page, mode="N", liaison=True, debug_defil=True):
    e.txt(0, 9, page)
    if page == "DEBUG":
        e.txt(40, 9, "> DEFIL" if debug_defil else "|| PAUSE")
    else:
        e.txt(86, 9, {"C": "CALIB", "N": "NORM"}.get(mode, "-"))
    if liaison:
        e.disc(123, 5, 3)
    else:
        e.txt(120, 9, "?")
    e.hline(0, 11, 128)


def commandes(nom, axes, mode="N", cal=None, larg=False, message=None, liaison=True):
    e = Ecran()
    entete(e, "COMMANDES", mode, liaison)
    x0, lg = 62, 64
    for i in range(4):
        y = 21 + 10 * i
        e.txt(0, y, LIBELLES[i], F5x7)
        e.txt(38, y, "%4d" % axes[i], F5x7)
        e.frame(x0, y - 6, lg + 2, 6)
        e.box(x0 + 1, y - 5, axes[i] * lg // 1023, 4)
        if cal:
            e.vline(x0 + 1 + cal[i][0] * lg // 1023, y - 8, 2)
            e.vline(x0 + 1 + cal[i][1] * lg // 1023, y - 8, 2)
    e.txt(0, 63, "LARG", F5x7)
    e.frame(22, 57, 6, 6)
    if larg:
        e.box(23, 58, 4, 4)
    if message:
        e.txt(32, 63, message, F5x7)
    else:
        e.txt(36, 63, "VAL:enr RET:annul" if mode == "C" else "VAL:calib RET:ctr", F5x7)
    e.sauver(nom)


def calibration(nom, etape, valeur=0, cmin=0, cmax=-1):
    e = Ecran()
    entete(e, "COMMANDES", "C")
    e.txt(0, 22, CONSIGNES[etape][0])
    e.txt(0, 32, CONSIGNES[etape][1])
    if etape < 4:
        e.frame(0, 37, 128, 9)
        e.box(1, 38, valeur * 126 // 1023, 7)
        course = 0
        if cmax >= cmin:
            e.vline(1 + cmin * 126 // 1023, 34, 3)
            e.vline(1 + cmax * 126 // 1023, 34, 3)
            course = (cmax - cmin) * 100 // 1023
        e.txt(0, 54, "%s %4d  course %d%%" % (LIBELLES[etape], valeur, course), F5x7)
    else:
        e.txt(0, 46, "Courses relevées.", F5x7)
    e.txt(0, 63, "%d/5  VAL:%s RET:annul" % (etape + 1, "suite" if etape < 4 else "enreg."), F5x7)
    e.sauver(nom)


def liaison(nom):
    e = Ecran()
    entete(e, "LIAISON")
    e.txt(0, 23, "recu 18342 err 0")
    e.txt(0, 34, "envoye 1204 cal 1")
    e.txt(0, 45, "ZM 2 INV 0 VOL 2")
    e.txt(0, 56, "> OK,VOL")
    e.txt(0, 64, "VAL: volume +1", F5x7)
    e.sauver(nom)


def versions(nom):
    e = Ecran()
    entete(e, "VERSIONS")
    e.txt(0, 23, "Boitier    fw 1.0")
    e.txt(0, 34, "Instrument fw 1.0")
    e.txt(0, 45, "Protocole  1 / 1")
    e.txt(0, 58, "compile Dec 20 2026", F5x7)
    e.sauver(nom)


def debug(nom, defil=True):
    e = Ecran()
    entete(e, "DEBUG", debug_defil=defil)
    lignes = ["N e0 X512 RX498 Y0 Z0", "< PG,VOL", "> PR,VOL,2", "< CC,CTR", "encodeurs recentres",
              "N e0 X515 RX498 Y0 Z0"]
    for k, l in enumerate(lignes):
        e.txt(0, 20 + 9 * k, l, F5x7)
    e.sauver(nom)


# --- Animation de démarrage (même dessin que dessinerIntro) -----------------------------------------------------
TRI = [(2, 0, 1, -22, 0, -22), (2, 0, 0, -22, -2, 0), (2, 0, 1, 22, 0, 22), (2, 0, 0, 22, -2, 0),
       (12, 0, 5, -2, 5, 2), (-12, -6, -14, -6, -14, 6), (-12, -6, -14, 6, -12, 6)]


def intro(nom, t):
    e = Ecran()
    d = e.d

    def planeur(cx, cy, cap, ech):
        c, s = math.cos(cap) * ech, math.sin(cap) * ech
        p = lambda x, y: (round(cx + x * c - y * s), round(cy + x * s + y * c))
        for a in TRI:
            d.polygon([p(a[0], a[1]), p(a[2], a[3]), p(a[4], a[5])], fill=1, outline=1)
        d.line([p(12, 0), p(-14, 0)], fill=1)

    def nuage(x, y):
        for a, b, r in ((x, y, 4), (x + 6, y - 3, 5), (x + 13, y, 4)):
            d.ellipse([a - r, b - r, a + r, b + r], outline=1)
        d.line([(x, y + 4), (x + 13, y + 4)], fill=1)

    for k in range(3):
        nuage(140 - ((t // 120 + k * 50) % 170), 7 + 2 * k)
    cx, cy, r, t1 = 108, 28, 10, 3500
    a = (t - t1) * 6.2832 / 2500
    planeur(cx + r * math.sin(a), cy + r * math.cos(a), -a, 0.5)
    d.text((2, 20), "PTG 82", font=FB18, fill=1)
    e.txt(2, 52, "Planeurs Tarn et Garonne", F5x7)
    e.hline(0, 63, t * 128 // 10000)
    e.sauver(nom)


if __name__ == "__main__":
    intro("ecran_intro.png", 8200)
    commandes("ecran_commandes.png", [498, 530, 505, 12])
    commandes("ecran_commandes_largage.png", [610, 402, 760, 1011], larg=True)
    commandes("ecran_sans_liaison.png", [0, 0, 0, 0], mode="?", liaison=False)
    calibration("ecran_calib_1.png", 0, 820, 96, 931)
    calibration("ecran_calib_4.png", 3, 300, 8, 300)
    calibration("ecran_calib_5.png", 4)
    commandes("ecran_calib_ok.png", [512, 509, 511, 3], message="Calibration enregistrée")
    liaison("ecran_liaison.png")
    versions("ecran_versions.png")
    debug("ecran_debug.png")
