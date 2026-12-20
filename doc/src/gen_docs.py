"""
Génère les documents PDF du projet ptg82 Simu shield :
  doc/ptg82_montage_cablage.pdf          guide de montage, nomenclature, connecteurs et câblage
  doc/ptg82_manuel_utilisation.pdf       manuel d'utilisation
  doc/ptg82_fabrication_instrument.pdf   fabrication du faux instrument (RP2040-Zero + OLED I2C)
  doc/ptg82_digitaliseurs.pdf            capteurs des commandes de vol : mécanique et câblage
  doc/ptg82_documentation_complete.pdf   tout en un : fonctionnement, protocole, mode d'emploi, fabrication,
                                         digitaliseurs, structure du dépôt git

Usage : python doc/src/gen_docs.py   (reportlab requis : pip install reportlab)
Les images sont dans doc/img/ (rendus KiCad et captures Fusion).
"""
import os

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.graphics.shapes import Circle, Drawing, Line, Rect, String
import io
import math
import re

from PIL import Image as PILImage
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

HERE = os.path.dirname(os.path.abspath(__file__))
DOC = os.path.normpath(os.path.join(HERE, ".."))
IMG = os.path.join(DOC, "img")
DATE = "20/12/2026"
VERSION = "v1"

# --- Polices (Segoe UI : accents, flèches, Ω, ≈) ---------------------------------
FONTS = r"C:\Windows\Fonts"
pdfmetrics.registerFont(TTFont("UI", os.path.join(FONTS, "segoeui.ttf")))
pdfmetrics.registerFont(TTFont("UI-B", os.path.join(FONTS, "segoeuib.ttf")))
pdfmetrics.registerFont(TTFont("Mono", os.path.join(FONTS, "consola.ttf")))
pdfmetrics.registerFontFamily("UI", normal="UI", bold="UI-B", italic="UI", boldItalic="UI-B")

BLEU = colors.HexColor("#1F3A5F")
GRIS = colors.HexColor("#F2F4F7")
LIGNE = colors.HexColor("#C9D1DB")
ORANGE = colors.HexColor("#FFF4E0")
ORANGE_B = colors.HexColor("#E8A33D")
VERT = colors.HexColor("#E9F6EC")
VERT_B = colors.HexColor("#4CAF6A")

S = {
    "titre": ParagraphStyle("titre", fontName="UI-B", fontSize=24, leading=30, textColor=BLEU, alignment=TA_CENTER),
    "sous": ParagraphStyle("sous", fontName="UI", fontSize=13, leading=18, textColor=colors.HexColor("#4A5A70"), alignment=TA_CENTER),
    "h1": ParagraphStyle("h1", fontName="UI-B", fontSize=16, leading=21, textColor=BLEU, spaceBefore=10, spaceAfter=6, keepWithNext=1),
    "h1t": ParagraphStyle("h1t", fontName="UI-B", fontSize=16, leading=21, textColor=BLEU, spaceBefore=10, spaceAfter=6),
    "partie": ParagraphStyle("partie", fontName="UI-B", fontSize=24, leading=30, textColor=BLEU, alignment=TA_CENTER),
    "h2": ParagraphStyle("h2", fontName="UI-B", fontSize=12.5, leading=17, textColor=BLEU, spaceBefore=8, spaceAfter=4, keepWithNext=1),
    "p": ParagraphStyle("p", fontName="UI", fontSize=10, leading=14, spaceAfter=5),
    "li": ParagraphStyle("li", fontName="UI", fontSize=10, leading=14, leftIndent=14, bulletIndent=4, spaceAfter=2),
    "cell": ParagraphStyle("cell", fontName="UI", fontSize=8.8, leading=11.5),
    "cellb": ParagraphStyle("cellb", fontName="UI-B", fontSize=8.8, leading=11.5, textColor=colors.white),
    "cap": ParagraphStyle("cap", fontName="UI", fontSize=8.5, leading=11, textColor=colors.HexColor("#5A6676"), alignment=TA_CENTER, spaceAfter=8),
    "code": ParagraphStyle("code", fontName="Mono", fontSize=8.8, leading=11.5, leftIndent=8, backColor=GRIS, borderPadding=5, spaceBefore=4, spaceAfter=8),
}
LARGEUR = A4[0] - 36 * mm


def P(t, st="p"):
    return Paragraph(t, S[st])


PREFIXE = ""   # lettre de partie ajoutée devant les numéros de section (document complet)


def _num(t):
    return re.sub(r"^(\d+)", PREFIXE + r"\1", t) if PREFIXE else t


def H1(t):
    return P(_num(t), "h1")


def H2(t):
    return P(_num(t), "h2")


def L(*items):
    return [Paragraph(i, S["li"], bulletText="•") for i in items]


def N(*items):
    return [Paragraph(i, S["li"], bulletText="%d." % (k + 1)) for k, i in enumerate(items)]


def code(t):
    return Paragraph(t.replace("\n", "<br/>").replace(" ", "&nbsp;"), S["code"])


def T(rows, widths, head=True, zebra=True):
    """Tableau : rows = liste de lignes (chaînes), widths en fractions de la largeur utile."""
    data = []
    for i, r in enumerate(rows):
        data.append([Paragraph(str(c), S["cellb"] if (head and i == 0) else S["cell"]) for c in r])
    t = Table(data, colWidths=[w * LARGEUR for w in widths], repeatRows=1 if head else 0)
    st = [("GRID", (0, 0), (-1, -1), 0.5, LIGNE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if head:
        st.append(("BACKGROUND", (0, 0), (-1, 0), BLEU))
    if zebra:
        for i in range(1 if head else 0, len(rows)):
            if i % 2 == 0:
                st.append(("BACKGROUND", (0, i), (-1, i), GRIS))
    t.setStyle(TableStyle(st))
    return [t, Spacer(1, 6)]


def boite(titre, texte, fond=ORANGE, bord=ORANGE_B):
    contenu = [Paragraph("<b>%s</b>" % titre, S["p"])]
    contenu += [Paragraph(x, S["p"]) for x in (texte if isinstance(texte, list) else [texte])]
    t = Table([[contenu]], colWidths=[LARGEUR])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), fond), ("LINEBEFORE", (0, 0), (0, -1), 3, bord),
                           ("LEFTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 5)]))
    return [t, Spacer(1, 8)]


def attention(texte, titre="Attention"):
    return boite(titre, texte)


def astuce(texte, titre="Bon à savoir"):
    return boite(titre, texte, VERT, VERT_B)


def I(nom, largeur=0.8, legende=None):
    chemin = os.path.join(IMG, nom)
    src = PILImage.open(chemin)
    w, h = src.size
    source = chemin
    if src.mode in ("RGBA", "LA", "P"):
        # Transparence aplatie sur fond blanc : certaines imprimantes n'impriment pas les pages qui contiennent
        # des images transparentes (alors que l'écran les affiche).
        rgba = src.convert("RGBA")
        fond = PILImage.new("RGB", src.size, "white")
        fond.paste(rgba, mask=rgba.split()[3])
        source = io.BytesIO()
        fond.save(source, "PNG")
        source.seek(0)
    lw = largeur * LARGEUR
    out = [Image(source, width=lw, height=lw * h / w)]
    if legende:
        out.append(P(legende, "cap"))
    return [KeepTogether(out)]


DEPOT = "https://github.com/mmo31/simu-ptg82"


def sources():
    """Encadré : où trouver les fichiers sources (dépôt git public)."""
    lien = '<link href="%s" color="#1F4E79"><u>%s</u></link>' % (DEPOT, DEPOT)
    return [P("Fichiers sources : tout est dans le dépôt git", "h1t"),
            P("Tous les fichiers du projet sont libres et disponibles dans le dépôt public " + lien +
              " (bouton « Code → Download ZIP » pour tout télécharger sans compte GitHub) :")] + \
           T([["Quoi", "Où dans le dépôt"],
               ["Ces documents PDF et leur générateur", "doc/ (source : doc/src/gen_docs.py)"],
               ["Carte électronique (shield XLR, KiCad)", "hardware/kicad/"],
               ["Boîtier principal : pièces à imprimer (.stl), plans 3D (.step, Fusion .f3d), couvercle (.dxf)",
                "hardware/boitier/"],
               ["Boîtier du faux instrument (.stl, .step)", "hardware/instrument/"],
               ["Capteurs des commandes de vol : plans 3D, pièces à imprimer, câblage", "hardware/commandes/"],
               ["Nomenclature et achats", "hardware/achats.md, hardware/bom-lcsc.md"],
               ["Firmware de l'Arduino Leonardo", "controler/"],
               ["Programmes du faux instrument (.ino + .uf2 prêts à flasher)", "instrument/"],
               ["Reste à faire", "BACKLOG.md"]], [0.6, 0.4])


def page_de_garde(titre, sous_titre, image):
    out = [Spacer(1, 30 * mm), P("ptg82 Simu shield", "sous"), Spacer(1, 4 * mm), P(titre, "titre"),
           Spacer(1, 4 * mm), P(sous_titre, "sous"), Spacer(1, 14 * mm)]
    out += I(image, 0.85)
    out += [Spacer(1, 12 * mm),
            P("Interface des commandes de vol du simulateur de planeur ASK-21<br/>"
              "Arduino Leonardo + shield 8 connecteurs XLR 5 broches", "sous"),
            Spacer(1, 6 * mm), P("Version %s du %s" % (VERSION, DATE), "sous"), PageBreak()]
    out += sources() + [PageBreak()]
    out += table_des_matieres()
    return out


NIVEAUX_SEUL = {"h1": 0, "h2": 1}                     # document seul : chapitres et sections
NIVEAUX_COMPLET = {"partie": 0, "h1": 1}             # document complet : parties et chapitres


def construire(nom_fichier, titre_court, histoire, niveaux=NIVEAUX_SEUL):
    def pied(canvas, doc):
        canvas.saveState()
        canvas.setFont("UI", 8)
        canvas.setFillColor(colors.HexColor("#7A8596"))
        if doc.page > 1:
            canvas.drawString(18 * mm, 10 * mm, "ptg82 Simu shield — %s" % titre_court)
            canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, "%s · page %d" % (DATE, doc.page))
            canvas.setStrokeColor(LIGNE)
            canvas.line(18 * mm, 14 * mm, A4[0] - 18 * mm, 14 * mm)
        canvas.restoreState()

    chemin = os.path.join(DOC, nom_fichier)
    doc = DocAvecTDM(chemin, niveaux, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                     topMargin=16 * mm, bottomMargin=20 * mm,
                     title="ptg82 Simu shield — " + titre_court, author="ptg82")
    doc.multiBuild(histoire, onFirstPage=pied, onLaterPages=pied)
    print("écrit :", chemin)


class DocAvecTDM(SimpleDocTemplate):
    """Enregistre les titres (style -> niveau) pour la table des matières et les signets du PDF."""

    def __init__(self, chemin, niveaux, **kw):
        self.niveaux = niveaux
        self.n_titre = 0
        self.niveau_prec = -1
        SimpleDocTemplate.__init__(self, chemin, **kw)

    def handle_documentBegin(self):
        self.n_titre = 0
        self.niveau_prec = -1
        SimpleDocTemplate.handle_documentBegin(self)

    def afterFlowable(self, f):
        if not isinstance(f, Paragraph):
            return
        niveau = self.niveaux.get(f.style.name)
        if niveau is None:
            return
        niveau = min(niveau, self.niveau_prec + 1)        # pas de saut de niveau dans les signets
        self.niveau_prec = niveau
        self.n_titre += 1
        cle = "t%d" % self.n_titre
        texte = f.getPlainText()
        self.canv.bookmarkPage(cle)
        self.canv.addOutlineEntry(texte, cle, level=niveau, closed=niveau > 0)
        self.notify("TOCEntry", (niveau, texte, self.page, cle))


def table_des_matieres(niveaux_visibles=2):
    tdm = TableOfContents()
    tdm.dotsMinLevel = 0
    tdm.levelStyles = [
        ParagraphStyle("tdm0", fontName="UI-B", fontSize=10.5, leading=15, leftIndent=0, firstLineIndent=0,
                       spaceBefore=5, textColor=BLEU),
        ParagraphStyle("tdm1", fontName="UI", fontSize=9.5, leading=12.5, leftIndent=14, firstLineIndent=0),
        ParagraphStyle("tdm2", fontName="UI", fontSize=8.8, leading=11.5, leftIndent=28, firstLineIndent=0,
                       textColor=colors.HexColor("#4A5A70")),
    ][:niveaux_visibles]
    return [P("Table des matières", "h1t"), tdm, PageBreak()]


# =====================================================================================
# Données communes
# =====================================================================================
CONNECTEURS = [
    # J, faisceau, gravure, fonction, pin 3, pin 4, pin 5, capteur
    ("J1", "F1", "PROFONDEUR", "Profondeur (axe X)", "A0 — curseur", "—", "—", "Potentiomètre 10 kΩ"),
    ("J2", "F2", "GAUCHISSEMENT", "Gauchissement (axe RX)", "A1 — curseur", "—", "—", "Potentiomètre 10 kΩ"),
    ("J3", "F3", "PALONNIER", "Palonnier (axe Y)", "D2 — voie A", "D3 — voie B", "—", "Encodeur E38S6G5"),
    ("J4", "F4", "AÉROFREINS", "Aérofreins (axe Z)", "D7 — voie A", "D8 — voie B", "—", "Encodeur E38S6G5"),
    ("J5", "F5", "LARGAGE", "Largage (bouton 1)", "D4 — contact", "—", "—", "Fin de course (contact NO)"),
    ("J6", "F6", "INSTRUMENT", "Faux instrument", "D1 — TX Leonardo → instrument (3,3 V)",
     "D0 — RX instrument → Leonardo", "D5 — bouton de calibration", "RP2040-Zero + OLED 1,3\" I2C"),
    ("J7", "F7", "RÉSERVE 1", "Réserve", "A2", "A4", "—", "Potentiomètre et/ou bouton"),
    ("J8", "F8", "RÉSERVE 2", "Réserve", "A3", "A5", "—", "Potentiomètre et/ou bouton"),
]


# --- Schéma des broches d'une fiche XLR 5 ----------------------------------------------
# Position des 5 contacts relevée sur le modèle Neutrik NC5FAH (arc de rayon ≈ 4,3 mm, ouvert en
# haut côté levier). Vue de face de l'embase femelle = vue côté soudure de la fiche mâle :
# broche 1 en haut à droite, puis 2, 3, 4, 5 dans le sens des aiguilles d'une montre.
ANGLES_COTE_SOUDURE = {1: 10, 2: -40, 3: -90, 4: -140, 5: 170}
ROLE_BROCHE = {1: "GND + blindage", 2: "+5 V", 3: "signal", 4: "signal", 5: "signal"}
COUL_BROCHE = {1: "#3A3A3A", 2: "#C62828", 3: "#1F5FA8", 4: "#1F5FA8", 5: "#1F5FA8"}


def vue_xlr(titre, sous_titre, miroir, avec_roles, roles=None):
    """Vue d'une fiche XLR 5 mâle. miroir=False : côté soudure ; True : côté broches (face avant)."""
    W, H = 235, 245
    d = Drawing(W, H)
    cx, cy, R, r = W / 2, 125, 78, 50          # corps, insert ; 1 mm ≈ 11,5 pt
    d.add(Circle(cx, cy, R, fillColor=colors.HexColor("#D9DDE3"), strokeColor=colors.HexColor("#6B7380"), strokeWidth=1.5))
    d.add(Circle(cx, cy, r + 8, fillColor=colors.HexColor("#F4F1E8"), strokeColor=colors.HexColor("#8A8170"), strokeWidth=1))
    # détrompeur / levier en haut
    d.add(Rect(cx - 9, cy + R - 14, 18, 18, fillColor=colors.HexColor("#6B7380"), strokeColor=None))
    d.add(String(cx, cy + R + 9, "haut (verrou / détrompeur)", fontName="UI", fontSize=8, textAnchor="middle",
                 fillColor=colors.HexColor("#4A5A70")))
    for n, a in ANGLES_COTE_SOUDURE.items():
        a = 180 - a if miroir else a
        x, y = cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))
        d.add(Circle(x, y, 12, fillColor=colors.HexColor(COUL_BROCHE[n]), strokeColor=colors.white, strokeWidth=1.5))
        d.add(String(x, y - 4.5, str(n), fontName="UI-B", fontSize=13, textAnchor="middle", fillColor=colors.white))
        if avec_roles:
            lx, ly = cx + (R + 16) * math.cos(math.radians(a)), cy + (R + 16) * math.sin(math.radians(a))
            d.add(Line(x + 12 * math.cos(math.radians(a)), y + 12 * math.sin(math.radians(a)),
                       cx + (R + 4) * math.cos(math.radians(a)), cy + (R + 4) * math.sin(math.radians(a)),
                       strokeColor=colors.HexColor("#8A93A0"), strokeWidth=0.6))
            anchor = "start" if math.cos(math.radians(a)) > 0.3 else ("end" if math.cos(math.radians(a)) < -0.3 else "middle")
            d.add(String(lx, ly - 3, (roles or ROLE_BROCHE)[n], fontName="UI", fontSize=7.5, textAnchor=anchor))
    # sens de numérotation
    d.add(String(cx, 14, sous_titre, fontName="UI", fontSize=8, textAnchor="middle", fillColor=colors.HexColor("#4A5A70")))
    d.add(String(cx, 0, titre, fontName="UI-B", fontSize=9.5, textAnchor="middle", fillColor=BLEU))
    return d


def schema_broches_xlr(roles=None):
    t = Table([[vue_xlr("Côté soudure (cosses) — pour souder",
                        "1 → 5 dans le sens des aiguilles d'une montre", False, True, roles),
                vue_xlr("Côté broches (face avant)",
                        "1 → 5 dans le sens inverse des aiguilles d'une montre", True, False)]],
              colWidths=[LARGEUR * 0.55, LARGEUR * 0.45])
    t.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "BOTTOM")]))
    return [t, Spacer(1, 8)]


# =====================================================================================
# Document 1 : montage et câblage
# =====================================================================================
def doc_montage(seul=True):
    h = page_de_garde("Guide de montage et de câblage",
                      "Nomenclature · soudure · connecteurs · faisceaux · boîtier", "boitier_ferme.png") if seul else []

    # ---------------------------------------------------------------- 1. Présentation
    h += [H1("1. Vue d'ensemble")]
    h += [P("Le boîtier transforme les commandes de vol réelles du fuselage en un <b>joystick USB</b> reconnu "
            "directement par Windows et le simulateur, sans pilote. Il contient :")]
    h += L("une <b>Arduino Leonardo</b> (USB natif, vue par le PC comme un joystick) ;",
           "le <b>shield XLR</b> empilé au-dessus, qui porte 8 embases XLR 5 broches femelles, la protection "
           "des entrées, le fusible réarmable des capteurs, un bouton de calibration et une LED ;",
           "un <b>boîtier imprimé en 3D</b> en 3 pièces : fond, façade en L, couvercle.")
    h += [P("Chaque capteur du cockpit est relié par son propre câble (« faisceau » F1 à F8) terminé par une "
            "fiche XLR 5 mâle. Le nom de chaque connecteur est gravé sous l'embase sur le boîtier.")]
    h += T([["Élément", "Rôle"],
            ["Capteurs (cockpit)", "2 potentiomètres (profondeur, gauchissement), 2 encodeurs (palonnier, aérofreins), "
             "1 fin de course (largage), faux instrument (avec ses commandes de menu), 2 entrées de réserve"],
            ["Faisceaux F1 à F8", "1 câble par capteur (câble réseau souple), fiche XLR 5 mâle côté boîtier"],
            ["Shield XLR", "Embases J1 à J8, résistances série 220 Ω, protection ESD, polyfuse 300 mA, SW1, LED D1"],
            ["Arduino Leonardo", "Lit les capteurs et les envoie au PC en USB (HID joystick)"],
            ["PC", "Voit un joystick « Arduino Leonardo » : axes X, RX, Y, Z et bouton 1"]], [0.25, 0.75])
    h += I("pcb_iso.png", 0.85, "Le shield XLR vu de dessus (rendu KiCad, sans les embases XLR). "
                                "La Leonardo se place dessous, à gauche.")
    h += [PageBreak()]

    # ---------------------------------------------------------------- 2. Nomenclature
    h += [H1("2. Nomenclature (BOM)")]
    h += [H2("2.1 Carte shield — composants montés par JLCPCB")]
    h += [P("Commande JLCPCB W2026120518572672 : PCB 2 couches 165 × 130 mm, vert, HASL sans plomb, "
            "composants CMS soudés en usine (face dessus).")]
    h += T([["Repère", "Désignation", "Qté", "Référence (LCSC)"],
            ["R1 à R13", "Résistance 220 Ω en série sur chaque signal (0805)", "13", "C17557"],
            ["R14, R15", "Pont diviseur 1 kΩ / 2 kΩ : TX 5 V → 3,3 V vers l'instrument", "2", "C17513, C17604"],
            ["R16", "Résistance 1 kΩ de la LED", "1", "C17513"],
            ["U1 à U4", "Protection ESD 4 voies SRV05-4 (SOT-23-6), 14 lignes protégées", "4", "C85364"],
            ["C1 à C4", "Découplage 100 nF (0805)", "4", "C49678"],
            ["C5", "Réservoir 10 µF sur le +5 V capteurs (0805)", "1", "C15850"],
            ["F1", "Polyfuse 300 mA de maintien (1812) sur le +5 V capteurs", "1", "C18331"],
            ["D1", "LED verte (0805) : +5 V capteurs présent", "1", "C2297"]],
           [0.13, 0.55, 0.07, 0.25])
    h += [H2("2.2 Composants à souder soi-même")]
    h += T([["Repère", "Désignation", "Qté", "Référence"],
            ["J1 à J8", "Embase XLR 5 broches femelle, coudée, pour PCB", "8", "Neutrik NC5FAH (vraie Neutrik : les copies ont un autre perçage)"],
            ["ARD1", "Barrettes empilables Arduino R3 (10 + 8 + 6 + 8 broches)", "1 kit", "SparkFun PRT-11417"],
            ["SW1", "Bouton poussoir 6 × 6 mm traversant (calibration)", "1", "Omron B3F-1000"],
            ["—", "Arduino Leonardo", "1", "A000057"]],
           [0.13, 0.45, 0.08, 0.34])
    h += [H2("2.3 Boîtier et visserie")]
    h += T([["Pièce", "Qté", "Remarque"],
            ["boitier_fond.stl", "1", "Imprimé à plat, plancher sur le plateau"],
            ["boitier_facade.stl", "1", "Façade en L des 8 XLR, imprimée debout sur sa tranche basse"],
            ["boitier_couvercle.stl", "1", "Imprimé à plat, gravure vers le haut"],
            ["Vis auto-taraudeuses 2,5 à 2,9 mm × 8 mm", "16", "Collerettes des XLR à travers la façade (2 par connecteur)"],
            ["Vis M3 × 10 auto-taraudeuses", "5", "Shield sur les 5 colonnes du fond"],
            ["Vis M3 × 8 auto-taraudeuses", "8", "Couvercle"]],
           [0.38, 0.08, 0.54])
    h += [H2("2.4 Côté cockpit et faisceaux")]
    h += T([["Désignation", "Qté", "Remarque"],
            ["Fiche XLR 5 mâle pour câble (Neutrik NC5MXX)", "6 à 8", "1 par faisceau utilisé"],
            ["Câble réseau Cat5e U/UTP <b>souple</b> (multibrins, cordons de brassage coupés)", "≈ 15 m", "Jusqu'à 4 m par capteur : mesurer"],
            ["Potentiomètre 10 kΩ linéaire", "2", "Profondeur, gauchissement"],
            ["Encodeur incrémental E38S6G5 (sortie NPN collecteur ouvert, 5 à 24 V)", "2", "Palonnier, aérofreins"],
            ["Fin de course d'imprimante 3D (contact NO)", "1", "Largage, actionné en butée de la commande"],
            ["Écran OLED 1,3\" I2C 128 × 64 (4 broches) + RP2040-Zero", "1 + 1", "Faux instrument, voir le document de fabrication"],
            ["Potentiomètre linéaire (B10K) + bouton poussoir NO", "2 + 2", "Commandes de menu de l'instrument, câblées sur le RP2040"],
            ["Bouton poussoir de panneau Ø 12 ou 16 mm, contact NO", "1", "Calibration, à côté de l'instrument"],
            ["Gaine thermorétractable, repères de couleur", "—", "1 couleur par faisceau"]],
           [0.55, 0.1, 0.35])
    h += [PageBreak()]

    # ---------------------------------------------------------------- 3. Soudure
    h += [H1("3. Préparation et soudure de la carte")]
    h += [H2("3.1 Avant de souder")]
    h += N("Contrôle visuel des CMS soudés par JLC (U1 à U4 orientés, aucun pont de soudure).",
           "À l'ohmmètre : <b>pas de court-circuit entre +5 V et GND</b> (broches 5V et GND de la rangée power).",
           "Continuité GND entre la rangée power et la broche 1 d'une empreinte XLR.")
    h += [H2("3.2 Ordre de soudure")]
    h += N("<b>Barrettes empilables</b> (rangées ARD1). Le corps des barrettes est posé sur le <b>dessus</b> du "
           "shield ; les broches longues traversent la carte et s'enfichent <b>par dessous</b> dans les connecteurs "
           "femelles de la Leonardo. Enficher d'abord les barrettes dans la Leonardo, poser le shield dessus, puis "
           "souder : l'alignement est garanti.",
           "<b>SW1</b> (bouton de calibration), bien à plat.",
           "<b>Embases XLR J1 à J8</b>. Les plaquer contre la carte, collerette alignée sur le bord de la carte "
           "(les 2 plots plastique entrent dans les trous non métallisés). Souder d'abord une broche, vérifier "
           "l'équerrage, puis les 5 broches et la patte de masse G.")
    h += attention(["Écart entre les cartes : <b>10,9 mm</b> (face inférieure du shield → face supérieure de la "
                    "Leonardo), sans rangée de rehausse. Le boîtier est dessiné pour cette valeur.",
                    "Le jack d'alimentation de la Leonardo touche le dessous du shield : c'est normal. La zone "
                    "correspondante du shield est sans cuivre nu."])
    h += [H2("3.3 Premier test électrique")]
    h += N("Shield seul sur la Leonardo, <b>aucun faisceau branché</b>, USB vers le PC.",
           "La <b>LED D1 s'allume</b> (verte) : le +5 V capteurs est présent après le polyfuse.",
           "Au voltmètre sur une embase : broche 1 / broche 2 = 5 V environ.",
           "Windows détecte un joystick « Arduino Leonardo » (voir le manuel d'utilisation).")
    h += I("pcb_dessus.png", 0.62, "Repérage des composants sur le shield (vue de dessus).")
    h += [PageBreak()]

    # ---------------------------------------------------------------- 4. Connecteurs
    h += [H1("4. Les connecteurs en détail")]
    h += [H2("4.1 Convention commune à toutes les embases XLR 5")]
    h += T([["Broche", "Rôle", "Détail"],
            ["1", "GND (masse)", "Masse commune, et blindage du câble (côté boîtier uniquement)"],
            ["2", "+5 V capteurs", "Pris après le polyfuse F1 (300 mA pour l'ensemble des 8 connecteurs)"],
            ["3, 4, 5", "Signaux", "Selon le connecteur, voir 4.2. Chaque signal passe par 220 Ω et une protection ESD"],
            ["Corps (G)", "GND", "Le boîtier métallique de l'embase est relié à la masse"]],
           [0.12, 0.2, 0.68])
    h += [P("Embases <b>femelles</b> sur le boîtier, fiches <b>mâles</b> sur les câbles : aucune broche sous tension "
            "n'est accessible. Les numéros de broche sont moulés sur l'isolant de chaque connecteur, côté soudure "
            "et côté contact : <b>toujours se fier à ces numéros</b>.")]
    h += [H2("4.2 Affectation de chaque connecteur")]
    rows = [["Embase", "Gravure", "Fonction", "Broche 3", "Broche 4", "Broche 5", "Capteur"]]
    for j, f, grav, fct, p3, p4, p5, capt in CONNECTEURS:
        rows.append(["%s / %s" % (j, f), grav, fct, p3, p4, p5, capt])
    h += T(rows, [0.095, 0.175, 0.14, 0.17, 0.15, 0.12, 0.15])
    h += [P("Broches 1 et 2 : GND et +5 V sur toutes les embases (voir 4.1). Un tiret signifie « non connecté ».")]
    h += I("face_xlr_bas.png", 0.75, "Façade bas : J1 à J4 (de gauche à droite).")
    h += I("face_xlr_droite.png", 0.75, "Façade droite : J8, J7, J6, J5 (de gauche à droite, vue de face).")
    h += [H2("4.3 Protections et circuits particuliers")]
    h += L("<b>Résistance série 220 Ω</b> sur chaque signal : limite le courant en cas d'erreur de câblage. "
           "Sans effet sur la mesure d'un potentiomètre de 10 kΩ ni sur les encodeurs.",
           "<b>SRV05-4</b> : diodes de protection contre les décharges électrostatiques sur les 14 lignes de signal.",
           "<b>Polyfuse F1 300 mA</b> : en cas de court-circuit sur un câble, il coupe le +5 V des capteurs "
           "(LED D1 éteinte) puis se réarme seul une fois le défaut supprimé et l'USB débranché une minute.",
           "<b>J6 broche 3</b> : la sortie TX de la Leonardo (5 V) passe par un pont 1 kΩ / 2 kΩ pour donner "
           "3,3 V, compatible avec le RP2040. La broche 4 (RX) accepte directement le 3,3 V du RP2040.",
           "<b>Bouton de calibration</b> : SW1 sur la carte et la broche 5 de J6 sont en parallèle sur D5. "
           "On peut donc calibrer avec ou sans l'instrument.",
           "<b>Pull-up</b> : les entrées des encodeurs, du largage et des boutons utilisent les résistances de "
           "rappel internes de la Leonardo. Aucune résistance n'est à ajouter côté capteur.")
    h += [PageBreak()]

    # ---------------------------------------------------------------- 5. Faisceaux
    h += [H1("5. Câblage des faisceaux")]
    h += [H2("5.1 Règles communes")]
    h += L("<b>1 capteur = 1 câble</b>, fiche XLR 5 mâle côté boîtier. Pour les capteurs (F1 à F5) : câble "
           "réseau Cat5e souple, <b>4 fils blancs sur la broche 1</b>, orange sur 2, vert sur 3, bleu sur 4 "
           "(détail par capteur dans « Les digitaliseurs »).",
           "Câble blindé (cas du faisceau F6) : blindage relié à la broche 1.",
           "Repérer chaque câble aux deux extrémités (F1…F8) avec une gaine de couleur.",
           "Noter les couleurs de fils réellement utilisées dans le tableau 5.8 et le garder avec le boîtier.",
           "Après fabrication, tester chaque faisceau broche par broche à l'ohmmètre (continuité et absence de "
           "court-circuit entre broches voisines).")
    h += [H2("5.2 Numérotation des broches d'une fiche XLR 5 mâle")]
    h += [P("Les 5 cosses sont disposées en arc de cercle, ouvert vers le <b>haut</b> (côté verrou et rainure "
            "du détrompeur). Pour souder, on regarde la fiche <b>côté cosses</b> : la <b>broche 1 est en haut à "
            "droite</b>, puis 2, 3 (en bas, au centre), 4, et la <b>broche 5 en haut à gauche</b>, dans le sens des "
            "aiguilles d'une montre. Vue côté broches, l'ordre est inversé (miroir).")]
    h += schema_broches_xlr()
    h += T([["Broche", "Rôle (tous les faisceaux)", "Fil à souder"],
            ["1", "GND (masse)", "Fil de masse + tresse de blindage du câble"],
            ["2", "+5 V", "Alimentation du capteur"],
            ["3, 4, 5", "Signaux", "Selon le faisceau : voir les tableaux 5.3 à 5.7"]], [0.15, 0.35, 0.5])
    h += attention(["Les numéros 1 à 5 sont moulés sur l'isolant de la fiche Neutrik NC5MXX, à côté de chaque "
                    "cosse : <b>les lire avant de souder</b>. Ils font foi en cas de doute sur le schéma.",
                    "Enfiler le capot, le manchon et le serre-câble sur le câble <b>avant</b> de souder."],
                   titre="Avant de souder")
    h += astuce(["Étamer d'abord les 5 cosses et les extrémités des fils (dénudées sur 3 à 4 mm).",
                 "Souder dans l'ordre <b>3, 4, 2, 5, 1</b> : on commence par la cosse du bas et on finit par celles "
                 "du haut, les plus accessibles. Le blindage, torsadé avec le fil de masse, va en dernier sur la 1.",
                 "Couvrir chaque cosse d'une gaine thermorétractable de 2 à 3 mm, puis contrôler à l'ohmmètre "
                 "l'absence de contact entre cosses voisines."], titre="Méthode de soudure")
    h += [H2("5.3 F1 profondeur et F2 gauchissement — potentiomètres 10 kΩ")]
    h += T([["Broche XLR", "Potentiomètre", "Arduino"],
            ["1", "Extrémité « mini »", "GND"],
            ["2", "Extrémité « maxi »", "+5 V"],
            ["3", "Curseur (patte du milieu)", "A0 (F1) / A1 (F2)"],
            ["4, 5", "non connectées", "—"]], [0.2, 0.45, 0.35])
    h += astuce("Si l'axe varie à l'envers, inverser les deux extrémités (broches 1 et 2) côté potentiomètre, "
                "ou inverser l'axe dans le simulateur.")
    h += [H2("5.4 F3 palonnier et F4 aérofreins — encodeurs E38S6G5")]
    h += T([["Broche XLR", "Fil encodeur (couleurs usuelles, à vérifier sur l'étiquette)", "Arduino"],
            ["1", "Noir (0 V) + blindage du câble", "GND"],
            ["2", "Rouge (VCC 5 à 24 V)", "+5 V"],
            ["3", "Vert (voie A)", "D2 (F3) / D7 (F4)"],
            ["4", "Blanc (voie B)", "D3 (F3) / D8 (F4)"],
            ["5", "non connectée — isoler le fil jaune (top zéro Z) s'il existe", "—"]], [0.15, 0.6, 0.25])
    h += L("Encodeurs à sortie NPN collecteur ouvert (versions « G24N ») : ils fonctionnent en 5 V, les pull-up "
           "internes de la Leonardo suffisent.",
           "Si l'axe tourne à l'envers, permuter A et B (broches 3 et 4).",
           "Lire l'étiquette pour connaître la résolution réelle (PPR). Le firmware suppose 200 PPR.")
    h += [H2("5.5 F5 largage — fin de course")]
    h += T([["Broche XLR", "Fin de course", "Arduino"],
            ["1", "Commun (COM / C)", "GND"],
            ["3", "Contact normalement ouvert (NO)", "D4"],
            ["2", "+5 V, seulement pour un module avec LED", "+5 V"]], [0.15, 0.6, 0.25])
    h += [P("Le contact se ferme quand la commande de largage arrive en butée : le PC voit le <b>bouton 1</b> enfoncé. "
            "Avec un module 3 fils (VCC, GND, SIG), vérifier que la sortie SIG passe bien à 0 V quand le levier est "
            "actionné ; sinon, utiliser directement le micro-rupteur (COM + NO).")]
    h += [H2("5.6 F6 faux instrument — RP2040-Zero + écran OLED I2C")]
    h += T([["Broche XLR J6", "Signal", "Côté instrument"],
            ["1", "GND (tresse du câble, reliée aux deux bouts sur ce faisceau)", "GND du RP2040-Zero"],
            ["2", "+5 V", "Broche 5V du RP2040-Zero (son régulateur fournit le 3,3 V)"],
            ["3", "TX Leonardo (D1), 3,3 V", "GP1 (RX du RP2040)"],
            ["4", "RX Leonardo (D0)", "GP0 (TX du RP2040)"],
            ["5", "Bouton de calibration (D5)", "Non utilisé côté instrument : fil isolé (calibration par SW1)"]], [0.17, 0.33, 0.5])
    h += [P("Câblage écran OLED 1,3\" I2C (« 1.3 IIC V2.2 ») → RP2040-Zero, fils soudés :")]
    h += T([["Écran", "VCC", "GND", "SCK", "SDA"],
            ["RP2040-Zero", "3V3 (pas 5V)", "GND", "GP7", "GP6"]], [0.2] + [0.2] * 4)
    h += [P("L'instrument porte aussi ses propres <b>commandes de menu</b> : 2 potentiomètres (SÉLECTEUR sur GP26, "
            "RÉGLAGE sur GP27, alimentés en 3,3 V) et 2 boutons (VALIDER sur GP15, RETOUR sur GP10), raccordés par "
            "5 connecteurs 3 broches soudés sous le RP2040.")]
    h += [P("Détails, contrôles et firmware de test : <b>document « Fabrication du faux instrument »</b> "
            "(<font face='Mono'>doc/ptg82_fabrication_instrument.pdf</font>).")]
    h += [H2("5.7 F7 et F8 — réserves")]
    h += [P("Deux signaux par connecteur, reliés à des entrées analogiques de la Leonardo (utilisables aussi en "
            "entrées logiques) : J7 broche 3 = A2, broche 4 = A4 ; J8 broche 3 = A3, broche 4 = A5. On peut y "
            "câbler un potentiomètre (comme F1 : extrémités sur 1 et 2, curseur sur 3 ou 4) ou un bouton entre "
            "la broche 3 ou 4 et la broche 1. <b>Il faut ajouter leur lecture dans le firmware.</b> Les commandes "
            "de menu (potentiomètres et boutons) sont sur l'instrument, pas ici.")]
    h += [H2("5.8 Relevé des couleurs de fils (à remplir)")]
    h += T([["Faisceau", "Broche 1", "Broche 2", "Broche 3", "Broche 4", "Broche 5", "Longueur"]] +
           [["F%d" % i, "", "", "", "", "", ""] for i in range(1, 9)], [0.16] + [0.14] * 6)
    h += [PageBreak()]

    # ---------------------------------------------------------------- 6. Boîtier
    h += [H1("6. Assemblage dans le boîtier")]
    h += [H2("6.1 Impression")]
    h += T([["Pièce", "Orientation", "Remarques"],
            ["Fond (176 × 139 × 55 mm)", "Plancher sur le plateau", "Plateau d'au moins 180 × 140 mm"],
            ["Façade en L (171 × 135 × 53 mm)", "Debout sur sa tranche basse", "La languette du bas (1,2 mm) s'imprime en premier"],
            ["Couvercle (176 × 139 × 2,5 mm)", "À plat, gravure vers le haut", "Changement de filament sur les 0,5 derniers mm pour colorer « PTG 82 »"]],
           [0.32, 0.27, 0.41])
    h += [P("Réglages conseillés : PETG ou PLA, 3 périmètres, 20 % de remplissage, sans support. Les gravures "
            "(0,5 mm) peuvent être colorées avec l'outil de peinture multi-filament du trancheur.")]
    h += [H2("6.2 Montage")]
    h += N("Shield soudé et empilé sur la Leonardo (écart 10,9 mm).",
           "<b>Visser la façade en L sur les 8 XLR</b> : 2 vis par connecteur, à travers la façade dans les trous "
           "de la collerette Neutrik. Le levier de verrouillage de chaque XLR passe dans l'encoche haute.",
           "<b>Descendre l'ensemble</b> (façade + shield + Leonardo) dans le fond, par le dessus. La languette sous "
           "la façade et à ses deux extrémités glisse dans la rainure du fond. La prise micro-USB et le jack de la "
           "Leonardo se présentent devant leurs découpes (« USB », « ALIM ») ; la Leonardo repose sur ses 4 plots.",
           "<b>Visser le shield</b> sur les 5 colonnes (vis M3 × 10).",
           "Contrôler : LED et bouton SW1 sous les trous du couvercle, aucun effort sur les XLR.",
           "<b>Visser le couvercle</b> (8 vis M3 × 8).")
    h += I("boitier_ouvert.png", 0.78, "Boîtier sans couvercle : la façade en L porte les 8 XLR, le shield "
                                       "est vissé sur les colonnes du fond.")
    h += attention("La façade est maintenue par les XLR (eux-mêmes soudés au shield) et par la languette. Ne pas "
                   "forcer sur une fiche XLR boîtier ouvert : visser le shield sur ses colonnes avant de brancher.")
    h += I("boitier_ouvert_usb.png", 0.7, "Côté gauche : passages USB et ALIM de la Leonardo.")

    # ---------------------------------------------------------------- 7. Firmware
    h += [H1("7. Firmware : adaptation obligatoire au shield")]
    h += [P("Le shield a déplacé l'encodeur des aérofreins de D0/D1 vers <b>D7/D8</b>, pour libérer la liaison "
            "série de l'instrument. Le firmware actuel (<font face='Mono'>controler/controler-with-calibration.ino</font>) "
            "lit encore D0/D1 : <b>l'axe Z ne fonctionnera pas</b> tant que ces deux lignes ne sont pas modifiées :")]
    h += [code("const uint8_t ENC_Z_A = 7;   // était 0\nconst uint8_t ENC_Z_B = 8;   // était 1")]
    h += [P("Autres évolutions prévues (BACKLOG, phase 5) : calibration par le bouton dédié D5 (LOG-07), butées "
            "des encodeurs au lieu du retour à 0 (LOG-03), recentrage (LOG-04), lecture des réserves, protocole "
            "de l'instrument (LOG-16).")]
    h += [H2("Téléversement")]
    h += N("Arduino IDE, carte « Arduino Leonardo ».",
           "Bibliothèques : <b>Joystick</b> (MHeironimus, zip fourni dans <font face='Mono'>controler/</font>) et "
           "<b>Encoder</b> (Paul Stoffregen, gestionnaire de bibliothèques).",
           "Brancher l'USB par le passage latéral : inutile d'ouvrir le boîtier.")

    # ---------------------------------------------------------------- 8. Récap broches
    h += [H1("8. Annexe : broches de la Leonardo")]
    h += T([["Broche", "Usage", "Connecteur"],
            ["A0", "Potentiomètre profondeur (axe X)", "J1 broche 3"],
            ["A1", "Potentiomètre gauchissement (axe RX)", "J2 broche 3"],
            ["D2 / D3", "Encodeur palonnier, voies A / B (axe Y)", "J3 broches 3 / 4"],
            ["D7 / D8", "Encodeur aérofreins, voies A / B (axe Z)", "J4 broches 3 / 4"],
            ["D4", "Largage (bouton 1)", "J5 broche 3"],
            ["D1 (TX) / D0 (RX)", "Liaison série Serial1 avec l'instrument", "J6 broches 3 / 4"],
            ["D5", "Bouton de calibration", "J6 broche 5 + SW1"],
            ["A2 / A4", "Réserve 1", "J7 broches 3 / 4"],
            ["A3 / A5", "Réserve 2", "J8 broches 3 / 4"],
            ["D6, D9 à D13", "Libres", "—"]], [0.2, 0.5, 0.3])
    h += [P("Fichiers sources : schéma et PCB KiCad dans <font face='Mono'>hardware/kicad/</font> (câblage décrit "
            "dans <font face='Mono'>scripts/design.py</font>), boîtier dans <font face='Mono'>hardware/boitier/</font> "
            "(<font face='Mono'>cad_boitier.py</font>, fichiers STL/STEP et export Fusion 360).")]
    if not seul:
        return h
    construire("ptg82_montage_cablage.pdf", "Montage et câblage", h)


# =====================================================================================
# Document 2 : manuel d'utilisation
# =====================================================================================
def doc_manuel(seul=True):
    h = page_de_garde("Manuel d'utilisation", "Branchement · calibration · réglage du simulateur · dépannage",
                      "boitier_ferme.png") if seul else []

    h += [H1("1. Présentation")]
    h += [P("Le boîtier ptg82 relie les commandes de vol du fuselage d'ASK-21 au PC. Windows le reconnaît "
            "comme un <b>joystick USB</b> nommé « Arduino Leonardo », sans pilote à installer.")]
    h += T([["Commande du cockpit", "Connecteur", "Vu par le PC comme", "Valeurs"],
            ["Manche — profondeur", "F1 PROFONDEUR", "Axe X", "0 à 1023"],
            ["Manche — gauchissement", "F2 GAUCHISSEMENT", "Axe X de rotation (RX)", "0 à 1023"],
            ["Palonnier", "F3 PALONNIER", "Axe Y", "0 à 1023"],
            ["Aérofreins", "F4 AÉROFREINS", "Axe Z", "0 à 1023"],
            ["Largage (en butée de la commande)", "F5 LARGAGE", "Bouton 1", "appuyé / relâché"],
            ["Faux instrument", "F6 INSTRUMENT", "— (liaison interne)", "—"],
            ["Réserves", "F7 / F8", "non utilisées pour l'instant", "—"]], [0.3, 0.22, 0.28, 0.2])
    h += I("boitier_ouvert_usb.png", 0.68, "Côté gauche : prise USB (vers le PC) et passage du jack d'alimentation.")

    h += [H1("2. Mise en service")]
    h += N("Brancher chaque faisceau sur le connecteur dont la gravure porte le même nom et le même numéro "
           "(F1 sur PROFONDEUR F1, etc.). Pousser la fiche jusqu'au déclic du verrou.",
           "Mettre les commandes en <b>position de repos</b> : palonnier au neutre, aérofreins rentrés (voir 3.3).",
           "Brancher un câble <b>micro-USB de données</b> (pas un câble de charge seule) entre la prise « USB » et le PC.",
           "La <b>LED verte</b>, visible par le petit trou du couvercle, s'allume : les capteurs sont alimentés.",
           "Windows installe le périphérique automatiquement en quelques secondes.")
    h += [H2("Vérifier le fonctionnement")]
    h += N("Touche Windows + R, taper <font face='Mono'>joy.cpl</font>, Entrée.",
           "Sélectionner « Arduino Leonardo », puis <b>Propriétés</b>.",
           "Bouger chaque commande : la croix (X/Y), les barres Z et RX et le bouton 1 doivent réagir.")
    h += [H2("Débrancher un faisceau")]
    h += [P("Appuyer sur le levier « PUSH » au-dessus de l'embase et tirer la fiche. Il est préférable de "
            "débrancher l'USB avant de modifier les branchements.")]
    h += [PageBreak()]

    h += [H1("3. Calibration")]
    h += [P("La calibration enregistre la course réelle de chaque commande (butée mini et butée maxi), pour que "
            "chaque axe utilise toute la plage 0 à 1023. Elle est mémorisée dans la Leonardo et conservée après "
            "débranchement. À faire à la première utilisation et après toute intervention mécanique sur les commandes.")]
    h += astuce("Avec le faux instrument et le firmware définitif, la calibration est <b>guidée à l'écran</b>, "
                "commande par commande : voir § 5.4. La procédure ci-dessous est celle du firmware actuel, sans "
                "instrument.", "Calibration guidée")
    h += [H2("3.1 Procédure (firmware actuel)")]
    h += N("Commandes branchées, boîtier reconnu par le PC.",
           "<b>Maintenir la commande de largage en butée 5 secondes</b> (fin de course appuyé) : la carte passe en "
           "mode calibration. Pendant ce mode, le bouton n'est plus envoyé au PC.",
           "Toujours en maintenant le largage, ou après l'avoir relâché, <b>amener chaque commande d'une butée à "
           "l'autre</b> : manche à fond avant / arrière, à fond gauche / droite, palonnier à fond des deux côtés, "
           "aérofreins rentrés puis sortis.",
           "Relâcher le largage s'il est encore tenu.",
           "Faire <b>un appui court</b> sur le largage (appuyer puis relâcher) : les valeurs sont enregistrées et le "
           "boîtier revient en fonctionnement normal.")
    h += attention(["En vol, <b>ne pas laisser la commande de largage en butée plus de 5 secondes</b> : cela lance la "
                    "calibration (le bouton 1 cesse alors d'être envoyé au PC et les axes se figent jusqu'à "
                    "l'appui court de validation).",
                    "Une prochaine version du firmware déplacera la calibration sur le <b>bouton dédié</b> "
                    "(SW1 accessible par le grand trou du couvercle, ou bouton de l'instrument)."])
    h += [H2("3.2 Bouton de calibration dédié (à venir)")]
    h += [P("Le grand trou du couvercle donne accès au bouton SW1 de la carte (avec un stylet ou un doigt). Le "
            "bouton du faux instrument est relié au même signal. Ils seront actifs dès la mise à jour du firmware "
            "(tâche LOG-07) ; avec le firmware actuel, ils n'ont pas d'effet.")]
    h += [H2("3.3 Particularité des encodeurs (palonnier, aérofreins)")]
    h += [P("Les encodeurs mesurent un <b>déplacement</b>, pas une position absolue : à chaque mise sous tension, "
            "la position courante devient la référence. Pour retrouver les mêmes réglages d'une séance à l'autre :")]
    h += L("<b>brancher l'USB toujours avec le palonnier au neutre et les aérofreins rentrés</b> ;",
           "faire la calibration dans ces mêmes conditions de départ ;",
           "si un axe semble décalé, débrancher l'USB, remettre la commande au repos, rebrancher.")
    h += astuce("Sans calibration enregistrée, un encodeur couvre la plage complète en un tour, puis repart de 0 "
                "(saut de 1023 à 0). Faire une calibration supprime ce comportement dans la course utile.")

    h += [H1("4. Réglage dans le simulateur")]
    h += [P("Dans le menu des commandes du simulateur (Condor, etc.), choisir le périphérique « Arduino Leonardo » "
            "et affecter :")]
    h += T([["Fonction", "Axe / bouton à affecter", "Conseil"],
            ["Profondeur", "Axe X", "Inverser dans le simulateur si le manche tiré fait piquer"],
            ["Gauchissement (ailerons)", "Axe RX (rotation X)", "Inverser si nécessaire"],
            ["Palonnier (direction)", "Axe Y", "Zone morte faible conseillée"],
            ["Aérofreins", "Axe Z", "Aérofreins rentrés = une extrémité de la course"],
            ["Largage du câble", "Bouton 1", "Contact fermé en butée de la commande"]], [0.28, 0.3, 0.42])
    h += [P("La sensibilité et les courbes se règlent dans le simulateur. Les zones mortes matérielles sont "
            "minimes (potentiomètres : 2 points sur 1023).")]

    h += manuel_instrument()

    h += [H1("6. Dépannage")]
    h += T([["Symptôme", "Cause probable", "Que faire"],
            ["LED verte éteinte", "USB non branché, câble défectueux, ou polyfuse déclenché par un court-circuit sur un faisceau",
             "Débrancher tous les faisceaux et l'USB, attendre 1 minute, rebrancher l'USB seul (LED allumée ?), puis "
             "rebrancher les faisceaux un par un pour trouver le fautif"],
            ["Le PC ne voit pas le joystick", "Câble de charge seule, port USB", "Essayer un autre câble (données) et un autre port"],
            ["Un axe ne bouge pas", "Faisceau débranché ou sur le mauvais connecteur, fil coupé",
             "Vérifier la gravure, le verrouillage, tester le câble à l'ohmmètre"],
            ["Aérofreins (axe Z) inertes", "Firmware non adapté au shield (encodeur lu sur D0/D1)",
             "Mettre à jour le firmware (D7/D8), voir le guide de montage § 7"],
            ["Axe inversé", "Sens de câblage", "Inverser dans le simulateur, ou permuter les fils (voir guide de montage)"],
            ["Axe qui n'atteint pas les extrémités", "Calibration absente ou ancienne", "Refaire la calibration (§ 3)"],
            ["Palonnier ou aérofreins décalés", "USB branché commande hors position de repos",
             "Débrancher, remettre au neutre / rentré, rebrancher"],
            ["Saut brutal de 1023 à 0 sur un encodeur", "Pas de calibration enregistrée", "Faire la calibration"],
            ["Les axes se figent et le bouton 1 ne répond plus", "Largage maintenu plus de 5 s : mode calibration",
             "Faire un appui court sur le largage pour sortir (les valeurs balayées sont enregistrées) puis "
             "refaire une calibration complète si besoin"],
            ["Valeurs qui tremblent", "Fil de masse mal soudé, signal hors de sa paire torsadée",
             "Contrôler la fiche : 4 blancs sur la broche 1, un signal par paire (voir « Les digitaliseurs »)"],
            ["« ? » clignote en haut à droite de l'instrument", "Pas de liaison avec le boîtier",
             "Vérifier que F6 est sur INSTRUMENT, l'USB du boîtier branché, et la version du firmware (page VERSIONS)"],
            ["Écran de l'instrument noir", "Instrument non alimenté ou écran qui a démarré trop tard",
             "Vérifier F6 ; débrancher et rebrancher l'USB du boîtier"],
            ["« err » augmente sur la page LIAISON", "Parasites sur le câble F6, mauvais contact",
             "Contrôler les soudures de F6 ; éloigner le câble des moteurs et alimentations"]], [0.24, 0.33, 0.43])

    h += [H1("7. Caractéristiques")]
    h += T([["Caractéristique", "Valeur"],
            ["Liaison PC", "USB 2.0 (micro-USB), périphérique HID joystick, sans pilote"],
            ["Axes", "4 axes (X, RX, Y, Z), résolution 0 à 1023"],
            ["Boutons", "1 utilisé (largage)"],
            ["Alimentation", "Par l'USB, 5 V"],
            ["Courant disponible pour les capteurs", "300 mA au total (fusible réarmable)"],
            ["Connecteurs", "8 × XLR 5 broches femelles Neutrik NC5FAH, à verrouillage"],
            ["Dimensions", "≈ 176 × 139 × 58 mm (couvercle compris)"],
            ["Calibration", "Mémorisée dans la Leonardo (EEPROM), conservée hors tension"]], [0.4, 0.6])
    h += [P("Entretien : aucun. Pour mettre à jour le firmware, brancher l'USB par le passage latéral, sans ouvrir "
            "le boîtier (voir le guide de montage § 7).")]
    if not seul:
        return h
    construire("ptg82_manuel_utilisation.pdf", "Manuel d'utilisation", h)


# =====================================================================================
# Document 3 : fabrication de l'instrument (RP2040-Zero + OLED 1,3" I2C)
# =====================================================================================
# Brochage du RP2040-Zero, vu de dessus (composants visibles), USB-C en haut
RP_GAUCHE = ["5V", "GND", "3V3", "GP29", "GP28", "GP27", "GP26", "GP15", "GP14"]
RP_DROITE = ["GP0", "GP1", "GP2", "GP3", "GP4", "GP5", "GP6", "GP7", "GP8"]
C_5V, C_GND, C_3V3, C_SER, C_I2C, C_CMD = "#C62828", "#3A3A3A", "#E07B00", "#1F5FA8", "#2E8B57", "#7B3FA0"
RP_BAS = ["GP13", "GP12", "GP11", "GP10", "GP9"]        # pastilles du bas, de gauche à droite
# Connecteurs 3 broches soudés sous la carte : (rangée, index de la 1re broche, lettre, nom)
RP_CONNECTEURS = [("G", 0, "A", "ALIM"), ("G", 5, "B", "COMMANDES"), ("D", 0, "C", "SÉRIE"),
                  ("D", 5, "D", "ÉCRAN"), ("B", 1, "E", "BOUTONS")]
RP_LIENS = {  # broche -> (texte, couleur)
    "5V": ("XLR broche 2 (+5 V)", C_5V),
    "GND": ("épissure GND : tresse, écran, commandes", C_GND),
    "3V3": ("épissure 3V3 : écran, potentiomètres", C_3V3),
    "GP26": ("curseur potentiomètre SÉLECTEUR", C_CMD),
    "GP27": ("curseur potentiomètre RÉGLAGE", C_CMD),
    "GP15": ("bouton VALIDER", C_CMD),
    "GP10": ("bouton RETOUR", C_CMD),
    "GP5": ("buzzer + (100 Ω)", C_CMD),
    "GP0": ("XLR 4 (TX → RX Leonardo)", C_SER),
    "GP1": ("XLR 3 (RX ← TX Leonardo)", C_SER),
    "GP6": ("écran SDA", C_I2C),
    "GP7": ("écran SCK", C_I2C),
}


def schema_rp2040():
    W, H = LARGEUR, 345
    d = Drawing(W, H)
    bx, bw, top, pas = W / 2 - 90, 230, 292, 22
    y_bas = top - 8 * pas - 34                       # rangée des pastilles GP13..GP9
    d.add(Rect(bx, y_bas - 12, bw, top + 18 - (y_bas - 12), rx=6, ry=6, fillColor=colors.HexColor("#1E1E24"),
               strokeColor=None))
    d.add(Rect(bx + bw / 2 - 17, top + 8, 34, 18, rx=4, ry=4, fillColor=colors.HexColor("#B8BEC6"),
               strokeColor=colors.HexColor("#6B7380")))
    d.add(String(bx + bw / 2, top + 30, "USB-C", fontName="UI-B", fontSize=8, textAnchor="middle"))
    d.add(String(bx + bw / 2, top - 3 * pas - 3, "RP2040-Zero", fontName="UI-B", fontSize=9, textAnchor="middle",
                 fillColor=colors.white))
    d.add(String(bx + bw / 2, top - 3 * pas - 14, "vu de dessus", fontName="UI", fontSize=7, textAnchor="middle",
                 fillColor=colors.HexColor("#C9D1DB")))
    jaune = colors.HexColor("#FFD36B")
    xb = [bx + bw / 2 + (k - 2) * pas for k in range(5)]

    def cadre(x0, y0, w, h, texte, xt, yt):
        d.add(Rect(x0, y0, w, h, rx=4, ry=4, fillColor=colors.HexColor("#2C2C36"),
                   strokeColor=colors.HexColor("#F2F2F2"), strokeWidth=1))
        d.add(Rect(xt - 27, yt - 3.5, 54, 12, rx=3, ry=3, fillColor=jaune, strokeColor=None))
        d.add(String(xt, yt, texte, fontName="UI-B", fontSize=6.5, textAnchor="middle", fillColor=colors.HexColor("#1E1E24")))

    for rangee, i0, lettre, nom in RP_CONNECTEURS:
        if rangee == "B":
            x0 = xb[i0] - 9
            cadre(x0, y_bas - 9, 2 * pas + 18, 18, lettre + " · " + nom, x0 + pas + 9, y_bas + 13)
        else:
            px = bx + 10 if rangee == "G" else bx + bw - 10
            x0 = px - 9 if rangee == "G" else px - 40
            y0 = top - (i0 + 2) * pas - 9
            xt = x0 + 49 + 33 if rangee == "G" else x0 - 33
            cadre(x0, y0, 49, 2 * pas + 18, lettre + " · " + nom, xt, y0 + pas + 6)
    for cote, noms in ((-1, RP_GAUCHE), (1, RP_DROITE)):
        px = bx + 10 if cote < 0 else bx + bw - 10
        for i, n in enumerate(noms):
            y = top - i * pas
            lien = RP_LIENS.get(n)
            coul = colors.HexColor(lien[1]) if lien else colors.HexColor("#8A8F98")
            d.add(Circle(px, y, 5.5, fillColor=colors.HexColor("#D4AF37"), strokeColor=None))
            d.add(Circle(px, y, 2.2, fillColor=colors.HexColor("#1E1E24"), strokeColor=None))
            d.add(String(px - cote * 10, y - 3, n, fontName="UI-B" if lien else "UI", fontSize=7.5,
                         textAnchor="start" if cote < 0 else "end",
                         fillColor=colors.white if lien else colors.HexColor("#9AA0AA")))
            if lien:
                x_bord = bx if cote < 0 else bx + bw
                x_fin = x_bord + cote * 26
                d.add(Line(px + cote * 5.5, y, x_fin, y, strokeColor=coul, strokeWidth=2.2))
                d.add(String(x_fin + cote * 4, y - 3.2, lien[0], fontName="UI-B", fontSize=8.5,
                             textAnchor="end" if cote < 0 else "start", fillColor=coul))
    for x, n in zip(xb, RP_BAS):
        lien = RP_LIENS.get(n)
        d.add(Circle(x, y_bas, 5.5, fillColor=colors.HexColor("#D4AF37"), strokeColor=None))
        d.add(Circle(x, y_bas, 2.2, fillColor=colors.HexColor("#1E1E24"), strokeColor=None))
        d.add(String(x, y_bas - 22, n[2:], fontName="UI-B" if lien else "UI", fontSize=7, textAnchor="middle",
                     fillColor=colors.HexColor(lien[1]) if lien else colors.HexColor("#8A8F98")))
        if lien:
            coul = colors.HexColor(lien[1])
            d.add(Line(x, y_bas - 26, x, y_bas - 34, strokeColor=coul, strokeWidth=2.2))
            d.add(Line(x, y_bas - 34, bx + bw + 26, y_bas - 34, strokeColor=coul, strokeWidth=2.2))
            d.add(String(bx + bw + 30, y_bas - 37.2, lien[0] + " (" + n + ")", fontName="UI-B", fontSize=8.5,
                         fillColor=coul))
    d.add(String(W / 2, 2, "Cadres A à E : connecteurs 3 broches soudés sous la carte (E sur les pastilles du bas : "
                 "GP12, GP11, GP10). Broches grises : libres.", fontName="UI", fontSize=7.5, textAnchor="middle",
                 fillColor=colors.HexColor("#4A5A70")))
    return [d, Spacer(1, 6)]


def schema_oled():
    W, H = LARGEUR, 150
    d = Drawing(W, H)
    x, y, w, h = 40, 18, 120, 114
    d.add(Rect(x, y, w, h, rx=3, ry=3, fillColor=colors.HexColor("#1F4E9A"), strokeColor=None))
    d.add(Rect(x + 8, y + 22, w - 16, 58, fillColor=colors.HexColor("#0B0B0F"), strokeColor=None))
    d.add(String(x + w / 2, y + 47, "OLED 1,3\" 128 × 64", fontName="UI", fontSize=7.5, textAnchor="middle",
                 fillColor=colors.HexColor("#7FD3FF")))
    d.add(String(x + w / 2, y + 8, "1.3 IIC V2.2", fontName="UI", fontSize=7, textAnchor="middle",
                 fillColor=colors.white))
    noms = [("VCC", "RP2040 3V3 (pas 5V)", C_3V3), ("GND", "RP2040 GND", C_GND),
            ("SCK", "RP2040 GP7", C_I2C), ("SDA", "RP2040 GP6", C_I2C)]
    for k, (n, cible, c) in enumerate(noms):
        px = x + 30 + k * 20
        d.add(Circle(px, y + h - 10, 5, fillColor=colors.HexColor("#D4AF37"), strokeColor=None))
        d.add(String(px, y + h - 26, n, fontName="UI-B", fontSize=7, textAnchor="middle", fillColor=colors.white))
        ty = y + h - 4 - k * 26
        d.add(Line(x + w + 10, ty, x + w + 36, ty, strokeColor=colors.HexColor(c), strokeWidth=2.2))
        d.add(String(x + w + 40, ty - 3.2, "%s  →  %s" % (n, cible), fontName="UI-B", fontSize=9, fillColor=colors.HexColor(c)))
    d.add(String(x + w + 10, 6, "Ordre des broches à vérifier sur la sérigraphie : certains modules commencent par GND.",
                 fontName="UI", fontSize=8, fillColor=colors.HexColor("#4A5A70")))
    return [d, Spacer(1, 6)]


def schema_commandes():
    """Commandes de menu : 2 potentiomètres entre les bus 3V3 et GND, 2 boutons vers GND."""
    W, H = LARGEUR, 205
    d = Drawing(W, H)
    orange, noir, violet = (colors.HexColor(c) for c in (C_3V3, C_GND, C_CMD))
    ybus3, ygnd = 175, 30
    d.add(Line(30, ybus3, W - 20, ybus3, strokeColor=orange, strokeWidth=2.5))
    d.add(Line(30, ygnd, W - 20, ygnd, strokeColor=noir, strokeWidth=2.5))
    d.add(String(30, ybus3 + 6, "épissure 3V3, connecteur A (pas le 5V)", fontName="UI-B", fontSize=8.5, fillColor=orange))
    d.add(String(30, ygnd - 14, "épissure GND, connecteur A", fontName="UI-B", fontSize=8.5, fillColor=noir))
    for x, nom, gp in ((70, "SÉLECTEUR", "GP26"), (250, "RÉGLAGE", "GP27")):
        d.add(Line(x, ybus3, x, 135, strokeColor=orange, strokeWidth=2))
        d.add(Line(x, 75, x, ygnd, strokeColor=noir, strokeWidth=2))
        d.add(Rect(x - 8, 75, 16, 60, fillColor=colors.HexColor("#E8EAED"), strokeColor=noir, strokeWidth=1.2))
        d.add(Line(x + 10, 105, x + 45, 105, strokeColor=violet, strokeWidth=2))
        d.add(Line(x + 10, 105, x + 16, 109, strokeColor=violet, strokeWidth=2))
        d.add(Line(x + 10, 105, x + 16, 101, strokeColor=violet, strokeWidth=2))
        d.add(String(x + 48, 108, "curseur → " + gp, fontName="UI-B", fontSize=8.5, fillColor=violet))
        d.add(String(x + 48, 96, "potentiomètre " + nom, fontName="UI", fontSize=8))
        d.add(String(x - 12, 140, "maxi", fontName="UI", fontSize=7, textAnchor="end", fillColor=orange))
        d.add(String(x - 12, 64, "mini", fontName="UI", fontSize=7, textAnchor="end"))
    for x, nom, gp in ((380, "VALIDER", "GP15"), (458, "RETOUR", "GP10")):
        d.add(Line(x, ygnd, x, 62, strokeColor=noir, strokeWidth=2))
        d.add(Circle(x, 65, 3, fillColor=colors.white, strokeColor=noir, strokeWidth=1.2))
        d.add(Circle(x, 90, 3, fillColor=colors.white, strokeColor=noir, strokeWidth=1.2))
        d.add(Line(x - 12, 74, x - 12, 82, strokeColor=noir, strokeWidth=1.5))
        d.add(Line(x - 12, 78, x - 4, 78, strokeColor=noir, strokeWidth=1.5))
        d.add(Line(x, 93, x, 130, strokeColor=violet, strokeWidth=2))
        d.add(String(x, 136, gp, fontName="UI-B", fontSize=8.5, textAnchor="middle", fillColor=violet))
        d.add(String(x, 148, "bouton " + nom, fontName="UI", fontSize=8, textAnchor="middle"))
    d.add(String(W - 20, 4, "Boutons : résistance de rappel interne du RP2040, appuyé = 0. Rien à relier au 3V3.",
                 fontName="UI", fontSize=7.5, textAnchor="end", fillColor=colors.HexColor("#4A5A70")))
    return [d, Spacer(1, 6)]


def schema_3v3():
    """Tout ce qui se branche sur le 3V3 du RP2040, et ce qui ne doit jamais y aller."""
    W, H = LARGEUR, 215
    d = Drawing(W, H)
    orange, rouge, gris = colors.HexColor(C_3V3), colors.HexColor("#C62828"), colors.HexColor("#4A5A70")
    # source
    d.add(Rect(10, 105, 120, 46, rx=5, ry=5, fillColor=colors.HexColor("#1E1E24"), strokeColor=None))
    d.add(String(70, 133, "Connecteur A (ALIM)", fontName="UI-B", fontSize=8.5, textAnchor="middle", fillColor=colors.white))
    d.add(String(70, 116, "contact 3V3", fontName="UI-B", fontSize=9, textAnchor="middle", fillColor=orange))
    d.add(Circle(130, 128, 5, fillColor=colors.HexColor("#D4AF37"), strokeColor=None))
    # tronc + dérivations
    xj = 205
    d.add(Line(135, 128, xj, 128, strokeColor=orange, strokeWidth=3))
    d.add(String((135 + xj) / 2, 134, "1 seul fil", fontName="UI-B", fontSize=8.5, textAnchor="middle", fillColor=orange))
    d.add(String(xj + 8, 118, "épissure", fontName="UI", fontSize=7.5, fillColor=gris))
    cibles = [(190, "Écran OLED", "broche VCC"), (128, "Potentiomètre SÉLECTEUR", "patte « maxi » (extrémité)"),
              (66, "Potentiomètre RÉGLAGE", "patte « maxi » (extrémité)")]
    d.add(Line(xj, 66, xj, 190, strokeColor=orange, strokeWidth=3))
    d.add(Circle(xj, 128, 4, fillColor=orange, strokeColor=None))
    for y, nom, broche in cibles:
        d.add(Line(xj, y, 280, y, strokeColor=orange, strokeWidth=3))
        d.add(Circle(xj, y, 3.5, fillColor=orange, strokeColor=None))
        d.add(Rect(280, y - 17, 200, 34, rx=4, ry=4, fillColor=colors.HexColor("#FFF4E0"), strokeColor=orange, strokeWidth=1.2))
        d.add(String(290, y + 3, nom, fontName="UI-B", fontSize=9))
        d.add(String(290, y - 10, broche, fontName="UI", fontSize=8, fillColor=gris))
    # interdits
    d.add(Rect(10, 8, W - 20, 30, rx=4, ry=4, fillColor=colors.HexColor("#FDECEA"), strokeColor=rouge, strokeWidth=1))
    d.add(String(20, 26, "Jamais sur le 3V3 :", fontName="UI-B", fontSize=8.5, fillColor=rouge))
    d.add(String(20, 14, "le 5V et la broche 2 du XLR · les boutons · les curseurs (pattes du milieu) · la patte « mini » "
                 "(elle va au GND) · le GND", fontName="UI", fontSize=8, fillColor=rouge))
    return [d, Spacer(1, 6)]


def _epissure(d, y0, h, titre, coul, fils, note=None):
    """Une épissure « queue de cochon » : tous les fils arrivent du même côté, torsadés, soudés, sous gaine."""
    gris = colors.HexColor("#4A5A70")
    d.add(Rect(4, y0, LARGEUR - 8, h, rx=5, ry=5, fillColor=colors.HexColor("#F7F9FC"),
               strokeColor=colors.HexColor("#C9D3E0"), strokeWidth=0.8))
    d.add(String(14, y0 + h - 15, titre, fontName="UI-B", fontSize=9.5, fillColor=coul))
    n = len(fils)
    xs, yc = 330, y0 + (h - 18) / 2
    pas = (h - 50) / max(n - 1, 1)
    for i, (nom, detail, c, epais) in enumerate(fils):
        y = y0 + h - 32 - i * pas
        cw = colors.HexColor(c)
        yy = yc + (i - (n - 1) / 2) * 2.2
        d.add(Line(222, y, 268, y, strokeColor=cw, strokeWidth=epais))
        d.add(Line(268, y, xs - 18, yy, strokeColor=cw, strokeWidth=epais))
        d.add(Line(xs - 18, yy, xs, yy, strokeColor=cw, strokeWidth=epais))
        d.add(Circle(222, y, 2.2, fillColor=cw, strokeColor=None))
        d.add(String(216, y + 0.5, nom, fontName="UI-B", fontSize=8, textAnchor="end",
                     fillColor=colors.HexColor("#1E1E24")))
        if detail:
            d.add(String(216, y - 8.5, detail, fontName="UI", fontSize=6.8, textAnchor="end", fillColor=gris))
    # âmes torsadées et soudées, puis gaine
    d.add(Rect(xs, yc - 7, 26, 14, rx=2, ry=2, fillColor=colors.HexColor("#C0C4CA"), strokeColor=None))
    for k in range(6):
        d.add(Line(xs + 2 + 4 * k, yc - 6, xs + 6 + 4 * k, yc + 6, strokeColor=colors.HexColor("#8A8F98"), strokeWidth=1))
    d.add(Rect(xs - 10, yc - 11, 50, 22, rx=6, ry=6, fillColor=None, strokeColor=coul, strokeWidth=1.6,
               strokeDashArray=[3, 2]))
    d.add(String(xs + 15, yc + 15, "gaine thermo", fontName="UI", fontSize=6.8, textAnchor="middle", fillColor=gris))
    d.add(String(xs + 15, yc - 21, "âmes torsadées + soudure", fontName="UI", fontSize=6.8, textAnchor="middle",
                 fillColor=gris))
    if note:
        for k, ligne in enumerate(note):
            d.add(String(392, yc + 10 - k * 10, ligne, fontName="UI", fontSize=7, fillColor=gris))


def schema_epissures():
    """Détail des épissures 3V3 et GND (connecteur A)."""
    O, N, T, V = C_3V3, "#1E1E24", "#8A8F98", C_CMD
    hs = [118, 136, 162]
    H = sum(hs) + 2 * 8
    d = Drawing(LARGEUR, H)
    y = H - hs[0]
    _epissure(d, y, hs[0], "Épissure 3V3 (fils orange) — 4 fils", colors.HexColor(O), [
        ("fiche A · contact 3V3", "fil d'arrivée, 5 à 8 cm", O, 2.6),
        ("écran OLED · VCC", None, O, 1.6),
        ("pot. SÉLECTEUR · patte maxi", None, O, 1.6),
        ("pot. RÉGLAGE · patte maxi", None, O, 1.6)],
        ["Seuls ces 4 fils.", "Jamais de 5V ni de GND", "dans cette épissure."])
    y -= 8 + hs[1]
    _epissure(d, y, hs[1], "Épissure GND-1 (côté câble F6) — 4 fils", colors.HexColor(N), [
        ("fiche A · contact GND", "fil d'arrivée, 5 à 8 cm", N, 2.6),
        ("tresse du câble F6", "broche XLR 1, sous gaine noire", T, 2.6),
        ("écran OLED · GND", None, N, 1.6),
        ("fil relais → épissure GND-2", "10 à 20 cm, vers le panneau", N, 2.0)],
        ["La tresse est grosse :", "la torsader avec les", "autres âmes avant", "de souder."])
    y -= 8 + hs[2]
    _epissure(d, y, hs[2], "Épissure GND-2 (près des commandes) — 6 fils", colors.HexColor(N), [
        ("fil relais ← épissure GND-1", None, N, 2.0),
        ("pot. SÉLECTEUR · patte mini", None, N, 1.6),
        ("pot. RÉGLAGE · patte mini", None, N, 1.6),
        ("bouton VALIDER · une cosse", "l'autre cosse → B·GP15", N, 1.6),
        ("bouton RETOUR · une cosse", "l'autre cosse → E·GP10", N, 1.6),
        ("buzzer · patte courte (−)", "patte longue (+) → 100 Ω → D·GP5", N, 1.6)],
        ["Deux épissures de 5-6", "plutôt qu'une de 8 :", "plus fine, plus facile", "à gainer."])
    return [d, Spacer(1, 6)]


def schema_faire_epissure():
    """Les 4 gestes d'une épissure."""
    W, H = LARGEUR, 92
    d = Drawing(W, H)
    gris, cu = colors.HexColor("#4A5A70"), colors.HexColor("#C0C4CA")
    titres = ["1. Enfiler la gaine, dénuder 8 mm", "2. Aligner et torsader", "3. Souder, couper à 6 mm",
              "4. Gaine sur la soudure, chauffer"]
    lw = W / 4
    for k, t in enumerate(titres):
        x0 = k * lw + 6
        d.add(Rect(x0, 4, lw - 12, H - 8, rx=4, ry=4, fillColor=colors.HexColor("#F7F9FC"),
                   strokeColor=colors.HexColor("#C9D3E0"), strokeWidth=0.8))
        d.add(String(x0 + (lw - 12) / 2, H - 18, t, fontName="UI-B", fontSize=6.8, textAnchor="middle"))
        yc, xe = 42, x0 + lw - 40
        for i in range(3):
            yy = yc + (i - 1) * (7 if k == 0 else 2.5)
            d.add(Line(x0 + 8, yc + (i - 1) * 9, xe - 26, yy, strokeColor=colors.HexColor(["#E07B00", "#E07B00", "#E07B00"][i]),
                       strokeWidth=2.2))
            if k == 0:
                d.add(Line(xe - 26, yy, xe, yy, strokeColor=cu, strokeWidth=1.2))
        if k == 0:
            d.add(Rect(x0 + 14, yc - 14, 22, 28, rx=4, ry=4, fillColor=None, strokeColor=gris, strokeWidth=1.2,
                       strokeDashArray=[3, 2]))
        else:
            ln = 26 if k == 1 else 16
            d.add(Rect(xe - 26, yc - 4, ln, 8, rx=2, ry=2,
                       fillColor=cu if k == 1 else colors.HexColor("#9DA3AB"), strokeColor=None))
            for j in range(int(ln / 4)):
                d.add(Line(xe - 25 + 4 * j, yc - 4, xe - 22 + 4 * j, yc + 4, strokeColor=gris, strokeWidth=0.8))
            if k == 3:
                d.add(Rect(xe - 34, yc - 8, 30, 16, rx=5, ry=5, fillColor=colors.HexColor("#3A3A44"), strokeColor=None))
        d.add(String(x0 + (lw - 12) / 2, 10, ["gaine en attente, âmes étamées", "les âmes côte à côte", "étain qui pénètre",
                     "elle couvre le bout"][k], fontName="UI", fontSize=6.3, textAnchor="middle", fillColor=gris))
    return [d, Spacer(1, 4)]


def doc_instrument(seul=True):
    if not seul:
        return contenu_instrument()
    h = [Spacer(1, 30 * mm), P("ptg82 Simu shield", "sous"), Spacer(1, 4 * mm),
         P("Fabrication du faux instrument", "titre"), Spacer(1, 4 * mm),
         P("RP2040-Zero · écran OLED 1,3\" I2C · molettes et boutons de menu · faisceau F6", "sous"),
         Spacer(1, 10 * mm)]
    h += schema_rp2040()
    h += [Spacer(1, 8 * mm), P("Version %s du %s" % (VERSION, DATE), "sous"), PageBreak()]
    h += contenu_instrument()
    construire("ptg82_fabrication_instrument.pdf", "Fabrication de l'instrument", h)


def contenu_instrument():
    h = []
    # ---------------------------------------------------------------- 1
    h += [H1("1. Principe")]
    h += [P("Le faux instrument est un petit écran piloté par son propre microcontrôleur, un <b>RP2040-Zero</b>. "
            "Il est relié au boîtier par le faisceau <b>F6</b> (embase J6, gravure INSTRUMENT), qui transporte "
            "l'alimentation et une liaison série dans les deux sens :")]
    h += T([["Broche XLR J6", "Signal", "Côté instrument"],
            ["1", "GND", "GND du RP2040-Zero et de l'écran"],
            ["2", "+5 V (protégé par le polyfuse du shield)", "5V du RP2040-Zero (son régulateur fournit le 3,3 V)"],
            ["3", "TX Leonardo (D1), ramené à 3,3 V par le shield", "GP1 = RX du RP2040"],
            ["4", "RX Leonardo (D0)", "GP0 = TX du RP2040"],
            ["5", "Bouton de calibration (D5 de la Leonardo, tirée à 5 V)", "<b>Non utilisé</b> : fil isolé, "
             "jamais relié au RP2040"]], [0.15, 0.4, 0.45])
    h += [P("L'écran est un module OLED monochrome 1,3\" de 128 × 64 pixels, marqué « 1.3 IIC V2.2 », à "
            "4 broches (VCC, GND, SCK, SDA) sur bus I2C. Il remplace l'écran rond GC9A01 prévu à l'origine : "
            "le PCB et le brochage de J6 ne changent pas.")]
    h += [P("L'instrument a ses propres <b>commandes de menu</b>, câblées sur le RP2040 : deux potentiomètres "
            "utilisés comme molettes (<b>SÉLECTEUR</b> pour parcourir une liste, <b>RÉGLAGE</b> pour ajuster une "
            "valeur) et deux boutons (<b>VALIDER</b>, <b>RETOUR</b>). Ils serviront à la calibration guidée à "
            "l'écran, au menu de debug et aux réglages ; le RP2040 transmet les choix à la Leonardo par la liaison "
            "série. Ces commandes ne sont pas vues par le simulateur.")]
    h += attention(["Le firmware définitif de l'instrument (affichage des axes, assistant de calibration) "
                    "<b>n'existe pas encore</b> (BACKLOG LOG-16 et ECR-03). Ce document couvre la fabrication et "
                    "un <b>firmware de test du câblage</b>, fourni dans <font face='Mono'>instrument/test_cablage/</font>."],
                   "Où en est-on")

    # ---------------------------------------------------------------- 2
    h += [H1("2. Nomenclature")]
    h += T([["Pièce", "Qté", "Remarque"],
            ["RP2040-Zero (Waveshare ou compatible), USB-C, flash 2 Mo, livré non soudé", "1", "Lot de 6 reçu : 5 de rechange"],
            ["Module OLED 1,3\" I2C 128 × 64 « 1.3 IIC V2.2 » (contrôleur SH1106, vérifié)", "1", "En possession"],
            ["Fiche XLR 5 mâle Neutrik NC5MXX", "1", "Côté boîtier, se branche sur J6"],
            ["Câble blindé 4 × 0,34 mm² + tresse (Sommer Binary 434)", "longueur utile", "Les 4 fils + la tresse = 5 conducteurs"],
            ["Potentiomètre linéaire 10 kΩ (marquage B10K ; 5 à 50 kΩ convient) + bouton de molette", "2", "SÉLECTEUR et RÉGLAGE (en stock)"],
            ["Bouton poussoir, contact NO (momentané)", "2", "VALIDER et RETOUR (en stock)"],
            ["Buzzer piézo <b>passif</b> (Ø 12 mm environ) + résistance 100 Ω", "1", "Bips de menu (GP5)"],
            ["Fil souple 0,14 à 0,25 mm² (5 couleurs : orange, noir, violet, vert, jaune)", "≈ 1,5 m", "Écran et commandes → RP2040, ≤ 20 cm chacun"],
            ["Connecteur 3 broches type JST XH (embase soudée + fiche + contacts à sertir)", "5", "A à E, soudés sous le RP2040"],
            ["Gaine thermorétractable Ø 1,5 / 3 / 6 mm", "—", "Isoler chaque soudure et chaque épissure"],
            ["Collier ou serre-câble imprimé", "1", "Ne jamais laisser le câble tirer sur les soudures"],
            ["Câble USB-C ↔ PC (données)", "1", "Programmation uniquement"]], [0.62, 0.12, 0.26])
    h += [P("Outillage : fer à souder à panne fine (≈ 330 °C), étain 0,5 à 0,8 mm avec flux, pince à dénuder, "
            "multimètre, ruban adhésif Kapton ou gaine large pour isoler le dessous des cartes.")]

    # ---------------------------------------------------------------- 3
    h += [KeepTogether([H1("3. Repérer les broches"), H2("3.1 RP2040-Zero"),
                        P("Carte vue de dessus (composants visibles), USB-C en haut. Les noms des broches sont "
                          "sérigraphiés sur la carte : <b>vérifier chaque broche sur la sérigraphie avant de "
                          "souder</b>. Tout passe par <b>5 connecteurs 3 broches</b> (type JST XH) soudés sous la carte : "
                          "<b>A</b> = 5V, GND, 3V3 ; <b>B</b> = GP27, GP26, GP15 ; <b>C</b> = GP0, GP1, GP2 ; "
                          "<b>D</b> = GP5, GP6, GP7 ; <b>E</b> = GP12, GP11, GP10 (pastilles du bas). Les autres "
                          "broches restent libres.")]
                       + schema_rp2040())]
    h += I("rp2040_connecteurs.jpg", 0.62, "Les 5 connecteurs 3 broches. À gauche, vu de dessus : broches soudées sur 5V-GND-3V3, "
           "27-26-15, 0-1-2, 5-6-7 et 12-11-10. À droite, vu de dessous : les connecteurs.")
    h += [H2("3.2 Écran OLED")]
    h += schema_oled()
    h += attention(["<b>Alimenter l'écran en 3,3 V (broche 3V3), jamais en 5 V.</b> Le module porte les "
                    "résistances de rappel du bus I2C, reliées à son VCC : en 5 V, SDA et SCK monteraient à 5 V, "
                    "ce que le RP2040 ne supporte pas.",
                    "Le RP2040 fonctionne en 3,3 V et <b>aucune de ses broches GPIO n'accepte le 5 V</b>. "
                    "C'est pour cela que la broche 5 du XLR (tirée à 5 V par la Leonardo) n'est pas reliée au RP2040.",
                    "Les potentiomètres s'alimentent aussi en <b>3V3</b> : branchés en 5 V, leur curseur enverrait "
                    "jusqu'à 5 V sur GP26 / GP27."],
                   "Tensions")
    h += [H2("3.3 Commandes de menu")]
    h += schema_commandes()
    h += T([["Commande", "Patte / cosse", "Vers (connecteur · contact)"],
            ["Potentiomètre SÉLECTEUR", "maxi / curseur (milieu) / mini", "A·3V3 / <b>B·GP26</b> / A·GND"],
            ["Potentiomètre RÉGLAGE", "maxi / curseur (milieu) / mini", "A·3V3 / <b>B·GP27</b> / A·GND"],
            ["Bouton VALIDER", "cosse 1 / cosse 2", "<b>B·GP15</b> / A·GND"],
            ["Bouton RETOUR", "cosse 1 / cosse 2", "<b>E·GP10</b> / A·GND"],
            ["Buzzer piézo passif", "patte longue (+) / patte courte (−)", "100 Ω → <b>D·GP5</b> / A·GND"]],
           [0.27, 0.35, 0.38])
    h += [P("Si une molette tourne à l'envers, inverser ses pattes maxi et mini (ou le corriger plus tard dans le "
            "firmware). Le connecteur B n'a que 3 contacts : le bouton RETOUR passe par le connecteur E "
            "(GP10), qui garde GP11 et GP12 en réserve pour d'autres boutons.")]
    h += [KeepTogether([H2("3.4 Tout ce qui se branche sur le 3V3")] + schema_3v3() + [
        P("Le contact 3V3 du connecteur A reçoit <b>un seul fil</b>, qui se divise par une épissure (fils "
          "torsadés, soudés, gaine thermorétractable) vers <b>exactement 3 destinations</b>. Consommation totale "
          "≈ 20 mA (écran) + 2 × 0,3 mA (potentiomètres), très en dessous de ce que fournit le régulateur du "
          "RP2040-Zero. Le 3V3 est produit par la carte à partir du 5V : il n'arrive par aucun autre fil.")])]
    h += [P("Les deux autres contacts du connecteur A fonctionnent de la même façon :")]
    h += T([["Contact du connecteur A", "Un seul fil, qui se divise vers…"],
            ["5V", "le conducteur de la broche XLR 2 du câble F6 (et rien d'autre)"],
            ["GND", "la tresse du câble F6 (broche XLR 1), le GND de l'écran, la patte « mini » des 2 potentiomètres, "
             "une cosse de VALIDER, une cosse de RETOUR et la patte − du buzzer "
             "(soit 7 destinations : l'épissure se fait en deux fois, voir § 3.5)"],
            ["3V3", "le VCC de l'écran, la patte « maxi » des 2 potentiomètres"]], [0.25, 0.75])
    h += [KeepTogether([H2("3.5 Détail des épissures 3V3 et GND")] + [
        P("Une <b>épissure</b> réunit plusieurs fils en un point : on les fait tous arriver <b>du même côté</b>, on "
          "torsade leurs âmes ensemble, on soude, puis on recouvre d'une gaine thermorétractable (« queue de "
          "cochon »). Il y en a trois : une pour le 3V3, deux pour le GND (une seule à 9 fils serait trop grosse).")]
        + schema_epissures())]
    h += [KeepTogether([P("<b>Faire une épissure</b> (fils 0,14 à 0,25 mm², gaine Ø 3 mm, ou Ø 6 mm pour GND-1 "
                          "à cause de la tresse) :")] + schema_faire_epissure() + [
        P("Tirer doucement sur chaque fil après soudure : aucun ne doit sortir. Contrôler à l'ohmmètre que "
          "chaque extrémité de l'épissure 3V3 est à ≈ 0 Ω du contact 3V3 de la fiche A, et qu'il n'y a aucune "
          "continuité entre l'épissure 3V3 et les épissures GND.")])]

    # ---------------------------------------------------------------- 4
    h += [H1("4. Câblage complet")]
    h += T([["De", "Vers (RP2040-Zero)", "Couleur conseillée"],
            ["Écran VCC", "3V3", "orange"],
            ["Écran GND", "GND", "noir"],
            ["Écran SCK (horloge I2C)", "GP7", "vert"],
            ["Écran SDA (données I2C)", "GP6", "jaune ou vert clair"],
            ["Câble F6, conducteur de la broche XLR 2 (+5 V)", "5V", "rouge"],
            ["Câble F6, tresse = broche XLR 1 (GND)", "GND", "tresse sous gaine noire"],
            ["Câble F6, conducteur de la broche XLR 3 (TX Leonardo)", "GP1", "selon le câble"],
            ["Câble F6, conducteur de la broche XLR 4 (RX Leonardo)", "GP0", "selon le câble"],
            ["Câble F6, conducteur de la broche XLR 5", "rien : couper au ras de la gaine et isoler",
             "selon le câble"],
            ["Potentiomètres SÉLECTEUR et RÉGLAGE, patte maxi", "3V3", "orange"],
            ["Potentiomètres, patte mini", "GND", "noir"],
            ["Potentiomètre SÉLECTEUR, curseur", "GP26", "violet"],
            ["Potentiomètre RÉGLAGE, curseur", "GP27", "violet"],
            ["Bouton VALIDER / bouton RETOUR", "B·GP15 / E·GP10", "violet"],
            ["Boutons VALIDER et RETOUR, autre cosse", "GND", "noir"],
            ["Buzzer, patte longue (+), par une résistance de 100 Ω", "GP5", "violet"],
            ["Buzzer, patte courte (−)", "GND", "noir"]], [0.45, 0.32, 0.23])
    h += [P("La liaison série se croise : la broche qui <b>émet</b> d'un côté va sur celle qui <b>reçoit</b> de "
            "l'autre (TX Leonardo → GP1 = RX ; GP0 = TX → RX Leonardo).")]
    h += astuce(["Le câble Binary 434 n'a que 4 fils : <b>la tresse sert de fil de masse</b> (broche 1), aux deux "
                 "bouts. Sur ce faisceau, la règle générale « blindage relié côté boîtier uniquement » ne "
                 "s'applique donc pas : la tresse est soudée sur la broche 1 de la fiche XLR <b>et</b> sur le GND "
                 "du RP2040.",
                 "Noter dans le tableau des couleurs du guide de montage (§ 5.8) quel fil va sur quelle broche."],
                "Câble à 4 fils + tresse")

    # ---------------------------------------------------------------- 5
    h += [H1("5. Fabrication pas à pas")]
    h += [H2("5.1 Numérotation des broches XLR")]
    h += [P("Le faisceau F6 porte une <b>fiche XLR 5 mâle</b> (NC5MXX) côté boîtier, qui se branche sur "
            "l'<b>embase femelle J6</b>. Pour souder, on regarde la fiche mâle <b>côté cosses</b>, verrou en haut : "
            "broche 1 en haut à droite, puis 2, 3 (en bas au centre), 4 et 5 (en haut à gauche) dans le sens des "
            "aiguilles d'une montre. Vue côté broches, l'ordre est inversé.")]
    h += schema_broches_xlr({1: "GND (tresse)", 2: "+5 V → 5V", 3: "TX Leo → GP1", 4: "GP0 → RX Leo", 5: "non utilisé (isolé)"})
    h += T([["Broche", "Fil du câble", "Côté instrument"],
            ["1", "Tresse (blindage) torsadée", "épissure GND (connecteur A)"],
            ["2", "Fil n° 1 (rouge conseillé)", "5V (connecteur A)"],
            ["3", "Fil n° 2", "GP1 (connecteur C)"],
            ["4", "Fil n° 3", "GP0 (connecteur C)"],
            ["5", "Fil n° 4", "Non utilisé : isoler le fil"]], [0.12, 0.38, 0.5])
    h += astuce(["L'<b>embase femelle J6</b> du boîtier, vue de face, a la même disposition que la fiche mâle vue "
                 "côté cosses (broche 1 en haut à droite) : les deux se font face au branchement.",
                 "Les numéros moulés sur l'isolant de la NC5MXX, à côté des cosses, font foi : les vérifier "
                 "avant de souder."], "Mâle et femelle")
    h += [H2("5.2 Préparer le câble F6")]
    h += N("Couper le câble à la longueur voulue (du boîtier jusqu'à l'emplacement de l'instrument, plus 20 cm).",
           "<b>Côté boîtier</b> : souder la fiche XLR 5 mâle NC5MXX selon le tableau du § 5.1 "
           "(méthode de soudure détaillée dans le guide de montage, § 5.2). Enfiler capot et manchon <b>avant</b> de souder.",
           "<b>Côté instrument</b> : dénuder la gaine sur 4 cm, torsader la tresse en un seul brin et l'isoler "
           "avec une gaine thermorétractable noire en laissant 5 mm nus au bout. Dénuder chaque fil sur 3 mm et "
           "l'étamer.",
           "Contrôler à l'ohmmètre que chaque fil arrive sur la bonne broche de la fiche XLR, et qu'aucun fil "
           "n'est en contact avec un autre ni avec la tresse.")
    h += [H2("5.3 Préparer les fiches des connecteurs")]
    h += N("Les 5 embases 3 broches (A à E) sont soudées sous le RP2040-Zero. Chaque fiche reçoit 3 contacts "
           "sertis : dénuder les fils sur 2 mm, sertir (pince à sertir JST, ou à défaut pince fine + une goutte "
           "d'étain), puis enfoncer le contact dans la fiche jusqu'au clic.",
           "Repérer chaque fiche (A à E) au feutre et noter, sur la photo ou le schéma du § 3.1, quel contact "
           "correspond à quelle broche : l'ordre des contacts dans la fiche suit l'ordre des broches de la carte.",
           "<b>Fiche A (ALIM)</b> : 3 fils courts (5 à 8 cm) qui se terminent chacun par une épissure (§ 3.5). "
           "<b>Fiche B (COMMANDES)</b> : GP27 → curseur du RÉGLAGE, GP26 → curseur du SÉLECTEUR, GP15 → VALIDER. "
           "<b>Fiche C (SÉRIE)</b> : GP0 → broche XLR 4, GP1 → broche XLR 3, GP2 libre (contact absent). "
           "<b>Fiche D (ÉCRAN)</b> : GP5 → buzzer (+, par 100 Ω), GP6 → écran SDA, GP7 → écran SCK. "
           "Attention au décalage : vérifier sur la sérigraphie que le fil SDA arrive bien sur 6 et le SCK sur 7. "
           "<b>Fiche E (BOUTONS)</b> : GP10 → RETOUR ; GP11 et GP12 libres (réserve).")
    h += [H2("5.4 Raccorder le câble F6")]
    h += N("Les conducteurs des broches XLR 3 et 4 vont dans la fiche C (GP1 et GP0). Le conducteur de la broche "
           "XLR 2 et la tresse vont aux épissures 5V et GND de la fiche A.",
           "Fil de la broche XLR 5 : <b>non utilisé</b>. Le couper au ras de la gaine et l'isoler : il porte le "
           "5 V de la Leonardo et ne doit jamais toucher le RP2040.",
           "Bloquer le câble avec un collier ou un serre-câble près de la carte : <b>le câble ne doit jamais tirer "
           "sur les connecteurs</b>.")
    h += [H2("5.5 Câbler l'écran et les commandes")]
    h += N("Monter les deux potentiomètres, les deux boutons et l'écran sur leur panneau avant de câbler (perçages : "
           "voir § 7). Souder les fils sur les pattes et cosses, gainer chaque cosse.",
           "<b>Écran</b> : VCC → épissure 3V3, GND → épissure GND, SDA → fiche D·GP6, SCK → fiche D·GP7. <b>Ne pas inverser</b> : l'I2C matériel du RP2040 "
           "impose SDA sur GP6 et SCK sur GP7 (le logiciel test_ecran allume sa LED en orange si c'est inversé).",
           "<b>Potentiomètres</b> : patte maxi → épissure 3V3, patte mini → épissure GND, curseur → fiche B "
           "(SÉLECTEUR sur GP26, RÉGLAGE sur GP27).",
           "<b>Boutons</b> : une cosse → épissure GND ; l'autre → fiche B·GP15 (VALIDER) ou fiche E·GP10 (RETOUR).",
           "<b>Buzzer</b> (piézo <b>passif</b> : dessous ouvert, on voit un petit circuit) : patte longue (+) → "
           "résistance 100 Ω → fiche D·GP5 ; patte courte (−) → épissure GND. Tester avec "
           "<font face='Mono'>instrument/test_buzzer/test_buzzer.uf2</font> (tic du menu).",
           "Faire les épissures (§ 3.5) en dernier, une fois toutes les longueurs ajustées. Repérer au feutre quel "
           "potentiomètre est le SÉLECTEUR.")
    h += [H2("5.6 Contrôles avant la première mise sous tension")]
    h += T([["Mesure (multimètre, rien de branché)", "Résultat attendu"],
            ["Entre 5V et GND du RP2040", "Pas de court-circuit (quelques kΩ au moins)"],
            ["Entre 3V3 et GND du RP2040", "Pas de court-circuit (≈ 5 kΩ : les deux potentiomètres en parallèle)"],
            ["Broche 2 de la fiche XLR ↔ 5V du RP2040", "≈ 0 Ω"],
            ["Broche 1 de la fiche XLR ↔ GND du RP2040 et GND de l'écran", "≈ 0 Ω"],
            ["Broche 3 ↔ GP1, broche 4 ↔ GP0", "≈ 0 Ω"],
            ["GP26 ↔ GND en tournant le SÉLECTEUR (idem GP27 / RÉGLAGE)", "varie de ≈ 0 à ≈ 10 kΩ"],
            ["GP15 ↔ GND (idem GP10), bouton relâché puis appuyé", "circuit ouvert, puis ≈ 0 Ω"],
            ["Broche 3 ↔ broche 4, et chaque fil ↔ tresse", "circuit ouvert"]], [0.6, 0.4])
    h += [PageBreak()]

    # ---------------------------------------------------------------- 6
    h += [H1("6. Programmation et test")]
    h += attention("Pendant la programmation, <b>débrancher la fiche XLR de J6</b>. La broche 5V du RP2040-Zero est "
                   "reliée au 5 V de son port USB-C : avec les deux branchés, l'alimentation USB du PC et celle du "
                   "boîtier se retrouveraient reliées entre elles. Par précaution, jamais les deux en même temps.", "Un seul câble à la fois")
    h += [H2("6.1 Méthode simple : glisser le fichier .uf2")]
    h += N("Maintenir le bouton <b>BOOT</b> du RP2040-Zero enfoncé et brancher le câble USB-C au PC, puis "
           "relâcher BOOT. Un lecteur nommé <b>RPI-RP2</b> apparaît dans l'explorateur Windows.",
           "Copier dessus <font face='Mono'>instrument/test_cablage/test_cablage_sh1106.uf2</font>. La carte "
           "redémarre seule et le lecteur disparaît.",
           "L'écran de ce projet a un contrôleur <b>SH1106</b> (vérifié le 20/12/2026). Le fichier "
           "<font face='Mono'>test_cablage_ssd1306.uf2</font> ne sert que si on monte un autre modèle d'écran "
           "(image décalée de 2 pixels ou bande parasite à droite).",
           "Pour tester l'écran seul, avant de câbler les commandes : <font face='Mono'>instrument/test_ecran/"
           "test_ecran.uf2</font>. LED de la carte verte = écran trouvé (mire affichée), rouge = aucun écran sur "
           "GP6/GP7.")
    h += [H2("6.2 Avec Arduino IDE (pour modifier le programme)")]
    h += N("Fichier → Préférences → URL de gestionnaire de cartes supplémentaires : ajouter "
           "<font face='Mono'>https://github.com/earlephilhower/arduino-pico/releases/download/global/"
           "package_rp2040_index.json</font>",
           "Gestionnaire de cartes : installer <b>Raspberry Pi Pico/RP2040/RP2350</b> (Earle F. Philhower). "
           "Gestionnaire de bibliothèques : installer <b>U8g2</b> (olikraus).",
           "Ouvrir <font face='Mono'>instrument/test_cablage/test_cablage.ino</font>, carte <b>Waveshare RP2040 "
           "Zero</b>, puis Téléverser. La première fois, brancher la carte en maintenant BOOT (port « UF2 Board »).",
           "Pour un écran SSD1306 : décommenter <font face='Mono'>#define CONTROLEUR_SSD1306</font> en haut du "
           "programme.")
    h += [H2("6.3 Ce que doit afficher l'écran")]
    h += [code("PTG 82  TEST          [■]\n------------------------\nI2C 3C TX42 RX0\nSEL 2048 [#####     ]\nREG  512 [#         ]\nVALIDER [ ]  RETOUR [■]\n-")]
    h += L("<b>I2C 3C</b> : adresse de l'écran (3D sur certains modules, détectée automatiquement).",
           "<b>TX</b> augmente de 2 par seconde : le RP2040 envoie « PING n » sur GP0. <b>RX</b> : octets reçus "
           "sur GP1 ; la dernière ligne montre le dernier message reçu.",
           "<b>SEL</b> et <b>REG</b> : position des molettes SÉLECTEUR et RÉGLAGE, de 0 à 4095, avec une barre. "
           "Chaque molette doit aller d'un bout à l'autre de façon régulière.",
           "<b>VALIDER</b> / <b>RETOUR</b> : la case se remplit quand le bouton est appuyé.",
           "Le petit carré en haut à droite clignote : le programme tourne.")
    h += [P("Si l'écran reste noir, brancher la carte en USB et ouvrir le moniteur série (115200 bauds) : le "
            "programme y écrit « ecran I2C : trouve » ou « ABSENT » toutes les 500 ms.")]
    h += [H2("6.4 Tester la liaison série sans la Leonardo")]
    h += N("Fiche XLR débranchée, carte alimentée par l'USB-C.",
           "Relier momentanément <b>GP0 et GP1</b> par un fil (ou les broches 3 et 4 de la fiche XLR, puisqu'elles "
           "y sont reliées).",
           "<b>RX</b> doit augmenter et la ligne du dessous afficher « PING n » : émission et réception "
           "fonctionnent. Retirer le fil.")
    h += [H2("6.5 Branché sur le boîtier")]
    h += N("Débrancher l'USB-C du RP2040. Brancher la fiche F6 sur <b>J6</b> (gravure INSTRUMENT), puis l'USB du "
           "boîtier : l'écran s'allume, alimenté par le boîtier.",
           "Le firmware actuel de la Leonardo n'utilise pas encore la liaison série ni le bouton D5 : <b>RX reste "
           "à 0</b>, c'est normal. Ces fonctions viendront avec le firmware LOG-16 / LOG-07.",
           "La calibration se lance depuis le boîtier (bouton SW1 du shield).")

    # ---------------------------------------------------------------- 7
    h += [H1("7. Montage mécanique")]
    h += [P("L'instrument se monte dans un trou de <b>Ø 57 mm</b> (format 2¼\") d'un panneau de 3 mm, fixé par "
            "<b>4 vis M3</b> aux coins d'un carré de <b>47,6 mm</b>. Aucun autre perçage du panneau : écran, "
            "molettes et boutons sont tous dans le rond de 57. Le boîtier imprimé est décrit dans "
            "<font face='Mono'>hardware/instrument/</font> (script <font face='Mono'>cad_instrument.py</font>, "
            "fichiers STL et STEP, README).")]
    h += T([["Pièce", "Rôle", "Impression"],
            ["Boîtier", "Bouchon Ø 56,3 × 3 mm qui affleure le panneau (fenêtre de l'écran, canons des "
             "potentiomètres, poussoirs) ; platine 66 × 66 avec 4 inserts M3 côté panneau et 4 côté couvercle ; "
             "corps creux de 38 mm", "Face avant sur le plateau, supports depuis le plateau sous la platine"],
            ["Couvercle", "Sortie du câble F6 avec ancrage de collier, logement du buzzer et trous de son",
             "À plat"],
            ["Molette (× 2)", "Bouton Ø 11 mm pour l'axe Ø 6 des potentiomètres", "Dessus en bas"]],
           [0.16, 0.56, 0.28])
    h += L("<b>Disposition</b> (vue de face) : écran au centre, potentiomètre RÉGLAGE en haut, SÉLECTEUR en "
           "bas, bouton VALIDER à gauche, RETOUR à droite.",
           "<b>Écran</b> : verre contre la face, 4 ergots dans les trous du circuit ; chauffer la pointe des ergots "
           "ou les noyer de colle chaude.",
           "<b>Potentiomètres</b> : canon M7 à travers la face (3 mm), écrou devant (2,5 mm de filetage libre), "
           "puis la molette. Le corps reste derrière le panneau.",
           "<b>Boutons</b> : poussoir à travers la face amincie à 1,5 mm, corps collé à la colle chaude.",
           "<b>RP2040-Zero</b> : adhésif double face ou colle chaude dans le corps. Isoler le dos des cartes "
           "(Kapton) ; pour reprogrammer, retirer le couvercle (4 vis) pour accéder à l'USB-C.",
           "Le câble F6 est bloqué par un collier sur l'ancrage du couvercle, jamais par les connecteurs.",
           "Jeu de montage : 0,35 mm sur toutes les pièces emboîtées (paramètre JEU du script).")
    h += attention("Version 1 du boîtier : deux cotes sont encore des hypothèses, à mesurer avant "
                   "d'imprimer : le corps des potentiomètres vu de face (12 × 12 mm supposés, cote critique) et "
                   "la distance du bord haut du circuit de l'écran au haut du verre (5,5 mm).", "Boîtier v1")

    # ---------------------------------------------------------------- 8
    h += [H1("8. Dépannage")]
    h += T([["Symptôme", "Cause probable", "Que faire"],
            ["Écran noir, « ABSENT » sur le moniteur série", "VCC/GND inversés, SDA/SCK inversés ou mal soudés",
             "Vérifier l'ordre des broches sur la sérigraphie du module, puis GP6 = SDA et GP7 = SCK (logiciel test_ecran : LED orange = fils inversés)"],
            ["Écran noir, « trouve » sur le moniteur série", "Mauvais contrôleur",
             "Essayer le fichier ssd1306 (ou l'inverse)"],
            ["Image décalée, bande parasite à droite", "Écran SSD1306 piloté comme un SH1106", "Fichier ssd1306"],
            ["Pas de lecteur RPI-RP2", "BOOT relâché trop tôt, câble USB de charge seule",
             "Maintenir BOOT pendant le branchement ; essayer un autre câble"],
            ["RX reste à 0 avec GP0 relié à GP1", "Soudure GP0 ou GP1", "Revoir les soudures"],
            ["Rien ne s'allume branché sur le boîtier", "Fiche sur le mauvais connecteur, fil +5 V coupé, "
             "polyfuse déclenché", "Vérifier J6, contrôler broche 2 ↔ 5V ; voir le dépannage du manuel"],
            ["La LED verte du boîtier s'éteint à l'insertion de F6", "Court-circuit +5 V / GND dans le faisceau",
             "Débrancher immédiatement, refaire les contrôles du § 5.6"],
            ["Molette bloquée à 0 ou à 4095", "Fil du curseur, du 3V3 ou de la masse coupé", "Contrôles du § 5.6"],
            ["Molette à l'envers", "Pattes maxi et mini inversées", "Les permuter (ou inverser dans le firmware)"],
            ["Bouton vu toujours appuyé", "Cosse en court-circuit avec la masse, mauvaise cosse", "Contrôles du § 5.6"]],
           [0.3, 0.32, 0.38])
    h += [H2("Fichiers")]
    h += L("<font face='Mono'>instrument/test_cablage/test_cablage.ino</font> : source du programme de test.",
           "<font face='Mono'>test_cablage_sh1106.uf2</font>, <font face='Mono'>test_cablage_ssd1306.uf2</font> : "
           "programmes compilés, prêts à copier sur la carte.")
    return h


# =====================================================================================
# Document 4 : documentation complète (fonctionnement + mode d'emploi + fabrication)
# =====================================================================================
def trame(corps):
    """Trame du protocole LOG-16 : $corps*XX, XX = OU exclusif des caractères de corps, en hexadécimal."""
    x = 0
    for c in corps:
        x ^= ord(c)
    return "$%s*%02X" % (corps, x)


def _bloc(d, x, y, w, h, titre, lignes, fond, bord, coul_titre=BLEU):
    d.add(Rect(x, y, w, h, rx=5, ry=5, fillColor=fond, strokeColor=bord, strokeWidth=1.3))
    d.add(String(x + w / 2, y + h - 13, titre, fontName="UI-B", fontSize=9, textAnchor="middle", fillColor=coul_titre))
    for k, t in enumerate(lignes):
        d.add(String(x + w / 2, y + h - 26 - 10.5 * k, t, fontName="UI", fontSize=7.5, textAnchor="middle"))


def _fleche(d, x1, y1, x2, y2, coul, larg=1.6, double=False, texte=None, dy_txt=4):
    d.add(Line(x1, y1, x2, y2, strokeColor=coul, strokeWidth=larg))
    def pointe(xa, ya, xb, yb):
        a = math.atan2(yb - ya, xb - xa)
        for s_ in (0.45, -0.45):
            d.add(Line(xb, yb, xb - 7 * math.cos(a + s_), yb - 7 * math.sin(a + s_), strokeColor=coul, strokeWidth=larg))
    pointe(x1, y1, x2, y2)
    if double:
        pointe(x2, y2, x1, y1)
    if texte:
        d.add(String((x1 + x2) / 2, (y1 + y2) / 2 + dy_txt, texte, fontName="UI", fontSize=7.2,
                     textAnchor="middle", fillColor=coul))


def schema_principe():
    """Schéma de principe de l'ensemble : capteurs, boîtier (shield + Leonardo), PC, instrument."""
    W, H = LARGEUR, 330
    d = Drawing(W, H)
    gris, bleu, vert, viol, orange = (colors.HexColor(c) for c in ("#4A5A70", "#1F5FA8", "#2E7D32", "#6A3FA0", "#C77700"))
    clair = colors.HexColor("#EEF2F7")
    # Capteurs du cockpit
    capteurs = [("Manche : profondeur", "potentiomètre · F1"), ("Manche : gauchissement", "potentiomètre · F2"),
                ("Palonnier", "encodeur · F3"), ("Aérofreins", "encodeur · F4"), ("Largage", "fin de course · F5"),
                ("Réserves", "F7 · F8")]
    d.add(String(10, H - 12, "COCKPIT (fuselage ASK-21)", fontName="UI-B", fontSize=8.5, fillColor=gris))
    for k, (n, t) in enumerate(capteurs):
        y = H - 48 - 36 * k
        _bloc(d, 10, y, 118, 30, n, [t], colors.white, gris)
        _fleche(d, 128, y + 15, 178, y + 15, gris, 1.2)
    # Boîtier
    d.add(Rect(178, 92, 150, H - 104, rx=6, ry=6, fillColor=clair, strokeColor=BLEU, strokeWidth=1.5))
    d.add(String(253, H - 26, "BOÎTIER ptg82", fontName="UI-B", fontSize=9.5, textAnchor="middle", fillColor=BLEU))
    _bloc(d, 188, 200, 130, 92, "Shield XLR", ["8 embases XLR 5 broches", "220 Ω série + protection ESD",
                                               "polyfuse 300 mA (+5 V capteurs)", "TX ramené à 3,3 V", "SW1 + LED"],
          colors.white, BLEU)
    _bloc(d, 188, 102, 130, 84, "Calculateur PRINCIPAL", ["Arduino Leonardo (ATmega32U4)", "lit les capteurs",
                                                          "calibration (EEPROM)", "joystick USB HID"],
          colors.white, BLEU)
    _fleche(d, 253, 200, 253, 186, BLEU, 1.6, double=True)
    # PC
    _bloc(d, 392, 220, 120, 66, "PC + simulateur", ["Windows : « Arduino Leonardo »", "axes X, RX, Y, Z", "bouton 1"],
          colors.white, vert, vert)
    _fleche(d, 318, 176, 392, 240, vert, 2)
    d.add(String(352, 186, "USB", fontName="UI-B", fontSize=7.5, fillColor=vert))
    # Instrument
    d.add(Rect(330, 8, W - 338, 168, rx=6, ry=6, fillColor=colors.HexColor("#F4EFFA"), strokeColor=viol, strokeWidth=1.5))
    d.add(String(330 + (W - 338) / 2, 162, "FAUX INSTRUMENT (tableau de bord, Ø 57)", fontName="UI-B", fontSize=8.5,
                 textAnchor="middle", fillColor=viol))
    _bloc(d, 345, 62, 110, 84, "Calculateur SECONDAIRE", ["RP2040-Zero", "menus, affichage", "sons", "commandes"],
          colors.white, viol, viol)
    _bloc(d, 465, 106, 40, 40, "OLED", ["I2C"], colors.white, viol, viol)
    _bloc(d, 465, 62, 40, 40, "Son", ["buzzer"], colors.white, viol, viol)
    _bloc(d, 345, 16, 160, 38, "2 molettes + 2 boutons", ["SÉLECTEUR · RÉGLAGE · VALIDER · RETOUR"], colors.white, viol, viol)
    _fleche(d, 455, 126, 465, 126, viol, 1.2)
    _fleche(d, 455, 82, 465, 82, viol, 1.2)
    _fleche(d, 400, 54, 400, 62, viol, 1.2)
    # Liaison F6
    d.add(Line(253, 102, 253, 70, strokeColor=orange, strokeWidth=2.5))
    _fleche(d, 253, 70, 345, 104, orange, 2.5, double=True)
    d.add(String(190, 56, "Faisceau F6 (J6, XLR 5) :", fontName="UI-B", fontSize=7.8, fillColor=orange))
    d.add(String(190, 45, "+5 V, GND, série 38400 bauds", fontName="UI", fontSize=7.5, fillColor=orange))
    d.add(String(190, 34, "TX → RX et RX ← TX (3,3 V)", fontName="UI", fontSize=7.5, fillColor=orange))
    d.add(String(10, 20, "Flux : capteurs → Leonardo → PC.", fontName="UI", fontSize=7.5, fillColor=gris))
    d.add(String(10, 9, "L'instrument ne parle qu'à la Leonardo.", fontName="UI", fontSize=7.5, fillColor=gris))
    return [d, Spacer(1, 6)]


def schema_sequence():
    """Exemple d'échange : démarrage puis calibration pilotée depuis l'instrument."""
    msgs = [  # (sens, texte) ; sens > 0 : instrument → Leonardo
        (1, "HI,1,1 (bonjour : version firmware, version protocole)"),
        (-1, "HI,1,1 (réponse de la Leonardo)"),
        (-1, "AX,512,498,511,0,0   (25 fois par seconde)"),
        (1, "CC,CAL   (menu « Calibrer », VALIDER)"),
        (-1, "OK,CAL   puis ST,C,1"),
        (-1, "CL,X,102,915,604   (10 fois par seconde, par axe)"),
        (1, "CC,SAV   (VALIDER : enregistrer)"),
        (-1, "OK,SAV   puis ST,N,1"),
    ]
    W = LARGEUR
    pas = 24
    H = 40 + pas * len(msgs)
    d = Drawing(W, H)
    xi, xl = 90, W - 90
    viol, bleu, gris = colors.HexColor("#6A3FA0"), colors.HexColor("#1F5FA8"), colors.HexColor("#8A94A6")
    for x, n, c in ((xi, "Instrument (RP2040)", viol), (xl, "Leonardo", bleu)):
        d.add(String(x, H - 12, n, fontName="UI-B", fontSize=9, textAnchor="middle", fillColor=c))
        d.add(Line(x, H - 18, x, 6, strokeColor=gris, strokeWidth=1, strokeDashArray=[3, 3]))
    for k, (sens, t) in enumerate(msgs):
        y = H - 36 - pas * k
        if sens > 0:
            _fleche(d, xi, y, xl, y, viol, 1.4)
        else:
            _fleche(d, xl, y, xi, y, bleu, 1.4)
        d.add(String((xi + xl) / 2, y + 4, t, fontName="Mono", fontSize=7.6, textAnchor="middle",
                     fillColor=viol if sens > 0 else bleu))
    return [d, Spacer(1, 6)]


def page_partie(lettre, titre, sous_titre, image=None):
    out = [PageBreak(), Spacer(1, 50 * mm), P("Partie %s — %s" % (lettre, titre), "partie"),
           Spacer(1, 4 * mm), P(sous_titre, "sous"), Spacer(1, 12 * mm)]
    if image:
        out += I(image, 0.7)
    return out + [PageBreak()]


def partie_fonctionnement():
    h = []
    h += [H1("1. Vue d'ensemble")]
    h += [P("Le simulateur de planeur ASK-21 utilise un vrai fuselage. Ses commandes de vol (manche, palonnier, "
            "aérofreins, largage) sont équipées de capteurs, et un boîtier les présente au PC comme un "
            "<b>joystick USB</b> standard : aucun pilote, compatible avec tous les simulateurs (Condor, "
            "MSFS, X-Plane…). Un <b>faux instrument</b> rond de 57 mm, dans le tableau de bord, sert d'écran de "
            "réglage : calibration guidée, affichage des axes, réglages.")]
    h += [P("L'ensemble repose sur <b>deux calculateurs</b> qui se partagent le travail :")]
    h += L("le <b>calculateur principal</b>, une Arduino Leonardo dans le boîtier : il lit tous les capteurs et "
           "produit le joystick USB. C'est lui qui fait voler le planeur ; il doit fonctionner seul, instrument "
           "débranché ;",
           "le <b>calculateur secondaire</b>, un RP2040-Zero dans le faux instrument : il gère l'écran, les "
           "molettes, les boutons et le buzzer. Il ne parle qu'à la Leonardo, par une liaison série.")
    h += schema_principe()
    h += [P("<b>Pourquoi deux calculateurs ?</b> La Leonardo n'a que 2,5 ko de mémoire vive : l'image d'un écran "
            "128 × 64 et des menus ne tiendraient pas à côté de la lecture des capteurs. Le RP2040 (264 ko, "
            "2 cœurs à 133 MHz) s'en charge sans contrainte, et un plantage de l'instrument n'affecte jamais "
            "les commandes de vol.", "p")]
    h += [PageBreak()]

    h += [H1("2. Le calculateur principal : boîtier et Leonardo")]
    h += [H2("2.1 Matériel")]
    h += [P("Le boîtier contient une <b>Arduino Leonardo</b> (microcontrôleur ATmega32U4 à 16 MHz, USB intégré) "
            "et le <b>shield XLR</b> empilé dessus. Le shield ne contient aucune intelligence : il relie chaque "
            "embase XLR aux broches de la Leonardo et protège les entrées.")]
    h += L("<b>Résistances série 220 Ω</b> sur chaque signal : limitent le courant en cas de faux contact ou de "
           "décharge électrostatique sur un câble de plusieurs mètres.",
           "<b>Polyfuse 300 mA</b> sur le +5 V des capteurs : un court-circuit dans un faisceau coupe "
           "l'alimentation des capteurs sans détruire la Leonardo ni le port USB ; il se réarme seul.",
           "<b>Pont diviseur sur TX</b> (D1 → J6) : la Leonardo travaille en 5 V, le RP2040 en 3,3 V et n'est "
           "pas tolérant au 5 V. Dans l'autre sens, les 3,3 V du RP2040 sont lus comme un « 1 » par la Leonardo.",
           "<b>Bouton SW1 et LED</b> : bouton de calibration (D5) et témoin d'alimentation des capteurs.")
    h += T([["Broche Leonardo", "Connecteur", "Capteur", "Lecture"],
            ["A0", "J1 PROFONDEUR", "Potentiomètre 10 kΩ", "Convertisseur analogique 10 bits (0 à 1023)"],
            ["A1", "J2 GAUCHISSEMENT", "Potentiomètre 10 kΩ", "Idem"],
            ["D2, D3", "J3 PALONNIER", "Encodeur incrémental", "Interruptions, quadrature × 4"],
            ["D7, D8", "J4 AÉROFREINS", "Encodeur incrémental", "Idem (D7 sous interruption)"],
            ["D4", "J5 LARGAGE", "Contact fin de course", "Entrée avec rappel interne, appuyé = 0"],
            ["D5", "SW1 du shield", "Bouton de calibration", "Idem"],
            ["D1 (TX), D0 (RX)", "J6 INSTRUMENT", "Faux instrument", "Liaison série Serial1, 38400 bauds"],
            ["A2 à A5", "J7, J8", "Réserves", "Analogique ou tout-ou-rien"]], [0.18, 0.2, 0.22, 0.4])
    h += [H2("2.2 Logiciel")]
    h += [P("Le firmware (<font face='Mono'>controler/controler-with-calibration.ino</font>) tourne en boucle, "
            "environ 1 000 fois par seconde :")]
    h += N("<b>Potentiomètres</b> : lecture analogique, filtrage (moyenne avec la mesure précédente), puis mise à "
           "l'échelle entre les butées calibrées. La valeur n'est envoyée que si elle bouge de plus de 2 points "
           "(zone morte), pour éviter le scintillement.",
           "<b>Encodeurs</b> : la bibliothèque Encoder compte les fronts des deux voies A et B sous interruption "
           "(4 pas par trait, le sens est donné par l'ordre des fronts). Le compteur est ensuite ramené à la "
           "plage 0 à 1023 avec la course calibrée.",
           "<b>Bouton de largage</b> : anti-rebond de 10 ms, publié comme bouton 1 du joystick.",
           "<b>Rapport USB</b> : la bibliothèque Joystick envoie au PC un rapport HID (axes X, RX, Y, Z, boutons) "
           "à chaque changement.",
           "<b>Calibration</b> : en mode calibration, le firmware relève le mini et le maxi de chaque axe pendant "
           "qu'on bouge les commandes, puis les enregistre en <b>EEPROM</b> (mémoire conservée hors tension).")
    h += astuce("Les encodeurs ne connaissent pas leur position absolue : à la mise sous tension, ils partent du "
                "point où se trouve la commande. D'où la consigne de démarrer palonnier au neutre et aérofreins "
                "rentrés (évolution prévue : recentrage et butées, BACKLOG LOG-03 à LOG-05).", "Encodeurs")
    h += attention("Le firmware actuel lit encore l'encodeur des aérofreins sur D0/D1 : il faut le passer sur "
                   "D7/D8 (voir la partie C, § C7). Les fonctions liées à l'instrument (liaison série, bouton D5) "
                   "sont à écrire (LOG-07, LOG-16).", "État du firmware")
    h += [PageBreak()]

    h += [H1("3. Le calculateur secondaire : faux instrument")]
    h += [H2("3.1 Matériel")]
    h += T([["Élément", "Liaison", "Détail"],
            ["RP2040-Zero (Waveshare)", "—", "RP2040 double cœur 133 MHz, 264 ko de RAM, 2 Mo de flash, USB-C, "
             "régulateur 5 V → 3,3 V, LED RVB WS2812 (GP16)"],
            ["Écran OLED 1,3\" 128 × 64", "I2C1 : SDA GP6, SCK GP7, adresse 0x3C", "Contrôleur SH1106, alimenté en 3,3 V"],
            ["Potentiomètres SÉLECTEUR / RÉGLAGE", "GP26 / GP27 (ADC 12 bits, 0 à 4095)",
             "Entre 3,3 V et GND, curseur sur l'entrée analogique"],
            ["Boutons VALIDER / RETOUR", "GP15 / GP10", "Vers GND, rappel interne : appuyé = 0"],
            ["Buzzer piézo passif", "GP5 via 100 Ω", "Fréquence générée par le RP2040 (PIO) : tics et bips de menu"],
            ["Liaison avec la Leonardo", "GP0 = TX, GP1 = RX (UART0)", "Via le faisceau F6, 38400 bauds"]],
           [0.27, 0.3, 0.43])
    h += [P("Le RP2040 est alimenté par le +5 V du faisceau F6 (protégé par le polyfuse du boîtier). Son régulateur "
            "produit le 3,3 V de l'écran et des potentiomètres. Le port USB-C sert uniquement à le programmer.")]
    h += [H2("3.2 Logiciel")]
    h += L("<b>Animation de démarrage</b> (10 s) aux couleurs du club, puis 4 <b>pages</b> choisies avec la molette "
           "SÉLECTEUR : COMMANDES (position des 4 axes et du largage, calibration guidée, recentrage), LIAISON "
           "(compteurs, réglages), VERSIONS (firmwares et protocole), DEBUG (journal de la Leonardo).",
           "<b>Boutons</b> : VALIDER et RETOUR font l'action indiquée en bas de chaque page ; la molette RÉGLAGE "
           "fait défiler le journal.",
           "<b>Données</b> : l'instrument n'a aucune donnée propre. Il affiche ce que la Leonardo lui envoie et lui "
           "transmet les commandes ; la calibration et les réglages sont stockés dans l'EEPROM de la Leonardo.",
           "<b>Sûreté</b> : sans trame reçue pendant 1 s, l'instrument fait clignoter « ? » ; la Leonardo, elle, "
           "continue de fonctionner normalement. L'écran est réinitialisé automatiquement s'il démarre en retard.")
    h += [P("Description de chaque écran : partie B (mode d'emploi), chapitre « Le faux instrument ». Programmes : "
            "<font face='Mono'>test_ecran</font>, <font face='Mono'>test_potars</font>, "
            "<font face='Mono'>test_buzzer</font>, <font face='Mono'>test_cablage</font> (tests du matériel) et "
            "<font face='Mono'>test_liaison</font> (pages, calibration guidée, liaison), dossier "
            "<font face='Mono'>instrument/</font>.")]
    h += [PageBreak()]

    h += [H1("4. Protocole de communication entre les deux calculateurs")]
    h += boite("Spécification v1", "Ce chapitre est la référence des deux firmwares (BACKLOG LOG-16, ECR-03). "
               "Il est implémenté et testé dans les programmes de test (Leonardo "
               "<font face='Mono'>controler/test_liaison_leonardo</font>, instrument "
               "<font face='Mono'>instrument/test_liaison</font>), qui partagent le fichier "
               "<font face='Mono'>protocole.h</font>.", GRIS, BLEU)
    h += [H2("4.1 Couche physique")]
    h += T([["Paramètre", "Valeur"],
            ["Support", "Faisceau F6 : broche 3 = Leonardo TX (D1) → RP2040 RX (GP1) ; broche 4 = RP2040 TX (GP0) → "
             "Leonardo RX (D0) ; broche 1 = GND commun"],
            ["Niveaux", "3,3 V (le shield abaisse le TX 5 V de la Leonardo)"],
            ["Format", "UART asynchrone, <b>38400 bauds, 8 bits, sans parité, 1 bit de stop</b> (8N1). "
             "Pas 115200 : à 16 MHz, la Leonardo émettrait 2 % trop vite, et des trames seraient perdues"],
            ["Ports", "Leonardo : <font face='Mono'>Serial1</font> (le <font face='Mono'>Serial</font> USB reste libre "
             "pour le diagnostic) ; RP2040 : <font face='Mono'>Serial1</font> (UART0)"]], [0.2, 0.8])
    h += [H2("4.2 Format des trames")]
    h += [P("Les trames sont des <b>lignes de texte ASCII</b>, lisibles dans un moniteur série, sur le modèle "
            "NMEA :")]
    h += [code("$&lt;TYPE&gt;,&lt;champ1&gt;,&lt;champ2&gt;,...*&lt;CS&gt;\\n")]
    h += L("<font face='Mono'>$</font> : début de trame. Tout ce qui précède est ignoré (resynchronisation "
           "automatique après une coupure).",
           "<font face='Mono'>TYPE</font> : 2 lettres majuscules ; champs séparés par des virgules, entiers "
           "décimaux ou mots courts.",
           "<font face='Mono'>CS</font> : somme de contrôle, OU exclusif de tous les caractères entre "
           "<font face='Mono'>$</font> et <font face='Mono'>*</font>, écrit en 2 chiffres hexadécimaux. Une trame "
           "dont la somme est fausse est ignorée sans réponse.",
           "Fin de trame : <font face='Mono'>\\n</font> (un <font face='Mono'>\\r</font> éventuel est ignoré). "
           "Longueur maximale : 64 caractères ; au-delà, la trame est abandonnée.")
    h += [P("Exemple : %s — la somme de contrôle %s est le OU exclusif des caractères de "
            "<font face='Mono'>AX,512,498,511,0,0</font>." % (
                "<font face='Mono'>%s</font>" % trame("AX,512,498,511,0,0"), trame("AX,512,498,511,0,0")[-2:]))]
    h += [H2("4.3 Messages de la Leonardo vers l'instrument")]
    h += T([["Trame", "Quand", "Contenu"],
            ["<font face='Mono'>HI,fw,proto</font>", "Au démarrage et en réponse à HI",
             "Version du firmware et version du protocole (1)"],
            ["<font face='Mono'>AX,x,rx,y,z,b</font>", "25 fois par seconde",
             "Axes envoyés au PC (0 à 1023) et boutons (bit 0 = largage)"],
            ["<font face='Mono'>ST,mode,cal</font>", "2 fois par seconde et à chaque changement",
             "mode : N = normal, C = calibration ; cal : 1 si une calibration valide est en EEPROM"],
            ["<font face='Mono'>CL,axe,min,max,brut</font>", "En calibration, 10 fois par seconde par axe",
             "axe : X, RX, Y, Z ; butées relevées et valeur brute actuelle"],
            ["<font face='Mono'>PR,nom,valeur</font>", "En réponse à PG ou PS", "Valeur actuelle d'un paramètre"],
            ["<font face='Mono'>OK,cmd</font> / <font face='Mono'>ER,cmd,code</font>", "En réponse à CC ou PS",
             "Commande acceptée / refusée (code : 1 inconnue, 2 état incompatible, 3 valeur hors plage)"],
            ["<font face='Mono'>LG,texte</font>", "À chaque événement",
             "Ligne du journal de la Leonardo (40 caractères au plus ; « , » remplacée par « ; »), affichée "
             "sur la page DEBUG de l'instrument"]],
           [0.3, 0.28, 0.42])
    h += [H2("4.4 Messages de l'instrument vers la Leonardo")]
    h += T([["Trame", "Rôle"],
            ["<font face='Mono'>HI,fw,proto</font>", "Annonce au démarrage ; la Leonardo répond par son propre HI"],
            ["<font face='Mono'>CC,CAL</font>", "Entrer en calibration (relevé des butées)"],
            ["<font face='Mono'>CC,SAV</font>", "Enregistrer la calibration en EEPROM et revenir au mode normal"],
            ["<font face='Mono'>CC,ANN</font>", "Annuler la calibration en cours (l'ancienne est conservée)"],
            ["<font face='Mono'>CC,CTR</font>", "Recentrer les encodeurs (commandes au neutre)"],
            ["<font face='Mono'>PG,nom</font>", "Lire un paramètre (réponse PR)"],
            ["<font face='Mono'>PS,nom,valeur</font>", "Modifier un paramètre (réponse PR, enregistré en EEPROM)"],
            ["<font face='Mono'>KA</font>", "Présence, 1 fois par seconde si rien d'autre n'est envoyé"]], [0.3, 0.7])
    h += T([["Paramètre", "Valeurs", "Effet"],
            ["<font face='Mono'>ZM</font>", "0 à 20", "Zone morte des potentiomètres (points)"],
            ["<font face='Mono'>INV</font>", "0 à 15", "Inversion des axes, 1 bit par axe (X, RX, Y, Z)"],
            ["<font face='Mono'>VOL</font>", "0 à 3", "Volume du buzzer (stocké par la Leonardo pour l'instrument)"]],
           [0.2, 0.2, 0.6])
    h += [H2("4.5 Exemple d'échange : démarrage puis calibration")]
    h += schema_sequence()
    h += [H2("4.6 Règles de fonctionnement")]
    h += L("<b>Priorité au joystick</b> : la Leonardo lit la liaison série sans jamais attendre (lecture de ce qui "
           "est arrivé, trame complétée au fil des tours de boucle). L'envoi d'une trame AX prend environ 7 ms à "
           "38400 bauds et se fait dans le tampon d'émission, sans bloquer la lecture des capteurs.",
           "<b>Pas de dépendance</b> : instrument absent ou muet, la Leonardo fonctionne à l'identique ; la "
           "calibration reste possible avec le bouton SW1.",
           "<b>Perte de liaison</b> : sans trame valide pendant 1 s, l'instrument fait clignoter « ? » dans son "
           "en-tête ; il "
           "renvoie HI toutes les 2 s jusqu'à la réponse.",
           "<b>Compatibilité</b> : un récepteur ignore les types de trames inconnus. Toute modification "
           "incompatible incrémente la version de protocole annoncée dans HI.")
    h += [H1("5. État d'avancement")]
    h += T([["Élément", "État"],
            ["Shield XLR, boîtier, faisceaux", "Conçus, documentés (partie C)"],
            ["Firmware Leonardo : joystick, calibration", "Fonctionne (à adapter : encodeur Z sur D7/D8)"],
            ["Câblage de l'instrument", "Terminé, testé le 20/12/2026 (écran, molettes, boutons, buzzer)"],
            ["Boîtier imprimé de l'instrument", "Version 1, deux cotes à confirmer (partie D, § D7)"],
            ["Protocole série (chapitre 4)", "Implémenté et testé dans les programmes de test (aucune erreur)"],
            ["Firmware de l'instrument : pages, calibration guidée, animation", "Programme de test complet (T5), "
             "version finale à figer"],
            ["Firmware définitif de la Leonardo : joystick + liaison", "À écrire (reprend le programme de test)"],
            ["Digitaliseurs (partie E)", "Mécanique conçue (fichiers dans le dépôt), câblage à faire"]], [0.5, 0.5])
    return h


# =====================================================================================
# Les digitaliseurs : capteurs des commandes de vol (mécanique + câblage)
# =====================================================================================
FIL_COUL = {"blanc": "#FFFFFF", "orange": "#E8781E", "vert": "#2E9B4A", "bleu": "#1F5FA8",
            "marron": "#7A4A24", None: "#C9CED6"}


def vue_xlr_fils(titre, sous_titre, miroir, fils):
    """Fiche XLR 5 mâle, broches colorées selon le fil du câble réseau.
    fils = {broche: (texte sur 1 ou 2 lignes séparées par \\n, couleur du fil ou None)}"""
    W, H = 240, 235
    d = Drawing(W, H)
    cx, cy, R, r = W / 2, 120, 56, 36
    d.add(Circle(cx, cy, R, fillColor=colors.HexColor("#D9DDE3"), strokeColor=colors.HexColor("#6B7380"), strokeWidth=1.5))
    d.add(Circle(cx, cy, r + 8, fillColor=colors.HexColor("#F4F1E8"), strokeColor=colors.HexColor("#8A8170"), strokeWidth=1))
    d.add(Rect(cx - 7, cy + R - 11, 14, 14, fillColor=colors.HexColor("#6B7380"), strokeColor=None))
    d.add(String(cx, cy + R + 8, "haut (verrou)", fontName="UI", fontSize=7.5, textAnchor="middle",
                 fillColor=colors.HexColor("#4A5A70")))
    for n, a0 in ANGLES_COTE_SOUDURE.items():
        a = math.radians(180 - a0 if miroir else a0)
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        texte, coul = fils.get(n, ("non utilisée", None))
        clair = coul in ("blanc", None)
        d.add(Circle(x, y, 10, fillColor=colors.HexColor(FIL_COUL[coul]),
                     strokeColor=colors.HexColor("#3A3A3A"), strokeWidth=0.8))
        d.add(String(x, y - 4, str(n), fontName="UI-B", fontSize=11, textAnchor="middle",
                     fillColor=colors.HexColor("#222222") if clair else colors.white))
        ca, sa = math.cos(a), math.sin(a)
        d.add(Line(x + 10 * ca, y + 10 * sa, cx + (R + 4) * ca, cy + (R + 4) * sa,
                   strokeColor=colors.HexColor("#8A93A0"), strokeWidth=0.6))
        lx, ly = cx + (R + 9) * ca, cy + (R + 9) * sa
        anc = "start" if ca > 0.3 else ("end" if ca < -0.3 else "middle")
        lignes = texte.split("\n")
        y0 = ly - 3 + (len(lignes) - 1) * 4.5 if sa > -0.7 else ly - 8
        for k, t in enumerate(lignes):
            d.add(String(lx, y0 - 9 * k, t, fontName="UI-B" if k == 0 else "UI", fontSize=7.3, textAnchor=anc,
                         fillColor=colors.HexColor("#222222") if k == 0 else colors.HexColor("#4A5A70")))
    d.add(String(cx, 12, sous_titre, fontName="UI", fontSize=7.5, textAnchor="middle", fillColor=colors.HexColor("#4A5A70")))
    d.add(String(cx, 0, titre, fontName="UI-B", fontSize=9, textAnchor="middle", fillColor=BLEU))
    return d


def schema_xlr_capteur(fils):
    t = Table([[vue_xlr_fils("Côté soudure (cosses)", "on soude de ce côté", False, fils),
                vue_xlr_fils("Côté broches (face avant)", "ce qu'on voit en branchant", True, fils)]],
              colWidths=[LARGEUR * 0.5, LARGEUR * 0.5])
    t.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "BOTTOM")]))
    return [KeepTogether([t, P("Fiche XLR 5 <b>mâle</b> du câble (elle se branche sur l'embase femelle du boîtier). "
                               "La couleur de chaque broche est celle du fil du câble réseau qui y est soudé ; "
                               "gris = broche non utilisée.", "cap")])]


def deux_images(g, d, legende, largeur=0.48):
    cell = []
    for nom in (g, d):
        src = PILImage.open(os.path.join(IMG, nom))
        w, h = src.size
        lw = largeur * LARGEUR
        cell.append(Image(os.path.join(IMG, nom), width=lw, height=lw * h / w))
    t = Table([cell], colWidths=[LARGEUR / 2, LARGEUR / 2])
    t.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    return [KeepTogether([t, P(legende, "cap")])]


FILS_POT = {1: ("GND\n4 blancs\n+ piste A", "blanc"), 2: ("+5 V\norange\n+ piste B", "orange"),
            3: ("Curseur\nvert", "vert"), 4: ("libre\n(bleu isolé)", None), 5: ("libre", None)}
FILS_ENC = {1: ("GND\n4 blancs\n+ 0 V enc.", "blanc"), 2: ("+5 V\norange\n+ VCC enc.", "orange"),
            3: ("Voie A\nvert", "vert"), 4: ("Voie B\nbleu", "bleu"), 5: ("libre", None)}
FILS_LARG = {1: ("GND\n4 blancs\n+ borne C", "blanc"), 2: ("+5 V, orange\n(carte à LED\nseulement)", "orange"),
             3: ("Signal\nvert\n+ borne NO", "vert"), 4: ("libre\n(bleu isolé)", None), 5: ("libre", None)}


def table_cablage(lignes):
    return [KeepTogether(T([["XLR", "Fil du câble réseau", "Côté capteur", "Leonardo"]] + lignes, [0.08, 0.3, 0.42, 0.2]))]


def partie_capteurs(seul=True):
    h = page_de_garde("Les digitaliseurs", "Capteurs des commandes de vol : mécanique, montage, câblage",
                      "capteur_aerofreins.png") if seul else []

    # ---------------------------------------------------------------- 1. Principe
    h += [H1("1. Principe et règles communes")]
    h += [P("Un <b>digitaliseur</b> est l'ensemble mécanique + capteur qui transforme le mouvement d'une commande "
            "du planeur en signal électrique lu par le boîtier. Il y en a un par commande. Chacun est relié au "
            "boîtier par son propre câble terminé par une fiche XLR 5 broches mâle.")]
    h += T([["Commande", "Capteur", "Mécanique", "Fiche", "Joystick"],
            ["Profondeur", "Potentiomètre linéaire à glissière 10 cm, 10 kΩ", "Bague serrée sur la tringle d'origine",
             "F1 PROFONDEUR", "Axe X"],
            ["Gauchissement", "Potentiomètre linéaire à glissière 10 cm, 10 kΩ",
             "Bras pivotant sur la paroi gauche, rotule sur la boule de commande", "F2 GAUCHISSEMENT", "Axe RX"],
            ["Palonnier", "Encodeur incrémental E38S6G5", "Chariot sur V-slot, courroie GT2", "F3 PALONNIER", "Axe Y"],
            ["Aérofreins", "Encodeur incrémental E38S6G5", "Train d'engrenages ×5 sur la patte d'aérofreins",
             "F4 AÉROFREINS", "Axe Z"],
            ["Largage", "Fin de course d'imprimante 3D", "Fixé là où le câble fait basculer le crochet",
             "F5 LARGAGE", "Bouton 1"]], [0.14, 0.27, 0.3, 0.16, 0.13])
    h += [P("Les <b>potentiomètres</b> donnent une position absolue : rien à faire au démarrage. Les "
            "<b>encodeurs</b> comptent un déplacement : à la mise sous tension, la position du moment devient le "
            "zéro. D'où la règle : <b>brancher le simulateur palonnier au neutre et aérofreins rentrés</b>. Les "
            "encodeurs étant de résolutions différentes, cela n'a aucune importance : la calibration relève la "
            "course réelle de chaque commande.")]

    h += [H2("1.1 Le câble : câble réseau souple")]
    h += [P("Le boîtier est à l'arrière du fuselage : certains câbles font 3 à 4 m. On utilise du <b>câble réseau "
            "Cat5e U/UTP souple</b> (multibrins, celui des cordons de brassage : on peut couper un cordon tout fait "
            "et retirer les prises RJ45). Il contient 4 paires torsadées. En mettant <b>chaque signal dans une "
            "paire avec un fil de masse</b>, on obtient une très bonne protection contre les parasites, sans "
            "blindage.")]
    h += attention("Ne pas utiliser de câble réseau <b>rigide</b> (monobrin, type Cat6A 23 AWG pour installation "
                   "murale) : les fils cassent à force de vibrations et de mouvements, et le câble est trop gros "
                   "pour la fiche.", "Câble rigide : non")
    h += [P("<b>Code couleur commun à tous les capteurs</b> (le même partout : un câble se contrôle sans plan) :")]
    h += T([["Fil", "Broche XLR", "Rôle"],
            ["Les 4 fils <b>blancs</b> (blanc-orange, blanc-vert, blanc-bleu, blanc-marron), torsadés ensemble",
             "1", "GND (masse)"],
            ["<b>Orange</b>", "2", "+5 V (alimentation du capteur)"],
            ["<b>Vert</b>", "3", "Signal 1 (curseur, voie A, contact)"],
            ["<b>Bleu</b>", "4", "Signal 2 (voie B des encodeurs) ; sinon coupé ras et isolé"],
            ["<b>Marron</b>", "—", "Non utilisé : coupé ras et isolé aux deux bouts"]], [0.55, 0.15, 0.3])

    h += [H2("1.2 La fiche XLR : côté soudure et côté broches")]
    h += [P("Les 5 cosses forment un arc ouvert vers le haut (côté verrou). <b>Côté soudure</b>, la broche 1 est "
            "en haut à droite, puis 2, 3 (en bas), 4, et 5 en haut à gauche, dans le sens des aiguilles d'une "
            "montre. <b>Côté broches</b>, tout est en miroir. Les numéros sont moulés sur l'isolant de la fiche "
            "Neutrik : ils font foi.")]
    h += N("Enfiler sur le câble, dans l'ordre : capot, manchon, serre-câble <b>avant</b> de souder.",
           "Dénuder la gaine sur 15 mm, les fils sur 3 mm. Torsader les 4 blancs ensemble.",
           "Étamer les cosses et les fils.",
           "Souder dans l'ordre 3, 4, 2, 5 puis 1 (le paquet de blancs en dernier).",
           "Gaine thermorétractable de 2 mm sur chaque cosse ; vérifier l'absence de contact entre cosses.",
           "Remonter la fiche, serrer le serre-câble sur la gaine (pas sur les fils).")

    h += [H2("1.3 Contrôle d'un câble au multimètre")]
    h += L("<b>Continuité</b> : chaque broche de la fiche XLR jusqu'au fil correspondant côté capteur.",
           "<b>Pas de court-circuit</b> entre broches voisines de la fiche (capteur débranché).",
           "Capteur soudé : entre broches 1 et 2, un potentiomètre doit donner environ 10 kΩ ; entre 1 et 3, une "
           "valeur qui varie quand on bouge la commande.")

    h += [H2("1.4 Pièces imprimées")]
    h += [P("Les fichiers à imprimer (<font face='Mono'>.stl</font>), les plans 3D (<font face='Mono'>.step</font>) "
            "et les designs Fusion 360 (<font face='Mono'>.f3d</font>) sont dans le dépôt git, dossier "
            "<font face='Mono'>hardware/commandes/</font>, un sous-dossier par commande. PETG conseillé (meilleure "
            "tenue que le PLA dans un fuselage au soleil), 4 périmètres pour les pièces qui reprennent un effort.")]
    h += T([["Commande", "Dossier", "Pièces à imprimer"],
            ["Profondeur", "profondeur/", "support_potentiometre, demi_bague_haute, demi_bague_basse, "
             "garniture_TPU (<b>en TPU</b>)"],
            ["Gauchissement", "gauchissement/", "base_interieure, base_exterieure, bras_porte_potentiometre, axe, rotule"],
            ["Palonnier", "palonnier/", "support_encodeur, chariot_corps1 à chariot_corps4"],
            ["Aérofreins", "aerofreins/", "support_encodeur, couronne_80dents, soleil_16dents, "
             "satellite_32dents (<b>3 exemplaires</b>)"]], [0.17, 0.18, 0.65])
    h += [PageBreak()]

    # ---------------------------------------------------------------- 2. Profondeur
    h += [H1("2. Profondeur (F1)")]
    h += [H2("2.1 Mécanique")]
    h += I("capteur_profondeur.png", 0.62, "Support du potentiomètre, demi-bagues et, à gauche, la garniture TPU "
                                           "(modèle Fusion « Mecanique profondeur »).")
    h += [P("Le digitaliseur reprend le mouvement, presque rectiligne, de la <b>tringle de commande de profondeur "
            "d'origine</b>. Le potentiomètre à glissière est encastré dans le support ; une bague serrée sur la "
            "tringle entraîne son curseur.")]
    h += T([["Pièce", "Rôle"],
            ["Support du potentiomètre (gravé PTG 82)", "Loge le potentiomètre de 10 cm ; l'ouverture (la "
             "« trappe ») à une extrémité laisse passer les fils. Fixé par velcro."],
            ["Demi-bague haute + demi-bague basse", "Se vissent l'une sur l'autre de part et d'autre de la tringle ; "
             "la demi-bague basse entraîne le curseur du potentiomètre."],
            ["Garniture en U (TPU)", "Prise en sandwich entre les demi-bagues et la tringle acier : elle assure "
             "l'adhérence sans abîmer la tringle."]], [0.32, 0.68])
    h += [H2("2.2 Montage")]
    h += N("Souder le câble sur le potentiomètre (voir 2.3) <b>avant</b> de le mettre en place.",
           "Passer les fils par la trappe, poser le potentiomètre dans son logement et le coller (colle "
           "cyanoacrylate ou colle chaude, un point à chaque bout ; pas de colle sur la glissière).",
           "Coller le velcro : une face sur la paroi, une face sur le support. Le support doit être <b>parallèle "
           "à la tringle</b>, sinon le curseur force en bout de course.",
           "Manche au neutre, curseur à mi-course : placer la garniture TPU autour de la tringle, puis serrer les "
           "deux demi-bagues par-dessus.",
           "Vérifier, manche plein avant puis plein arrière, que le curseur n'arrive jamais en butée : la course "
           "de la tringle doit tenir dans les 10 cm.",
           "Brider le câble en sortie de support.")
    h += [H2("2.3 Câblage")]
    h += [P("Le potentiomètre à glissière a ses pattes <b>aux deux bouts</b> : à un bout, une extrémité de piste "
            "et le curseur ; à l'autre bout, l'autre extrémité de piste. Pour reconnaître le curseur : au "
            "multimètre, c'est la patte dont la résistance vers les autres <b>varie</b> quand on déplace la "
            "glissière. Le fil de l'extrémité éloignée longe le potentiomètre dans le support.")]
    h += table_cablage([["1", "4 blancs torsadés", "Piste, extrémité A", "GND"],
                        ["2", "Orange", "Piste, extrémité B", "+5 V"],
                        ["3", "Vert", "Curseur", "A0"],
                        ["—", "Bleu, marron", "Coupés ras et isolés", "—"]])
    h += schema_xlr_capteur(FILS_POT)
    h += astuce("Si l'axe varie à l'envers, ne pas ressouder : inverser l'axe dans le simulateur.")
    h += [PageBreak()]

    # ---------------------------------------------------------------- 3. Gauchissement
    h += [H1("3. Gauchissement (F2)")]
    h += [H2("3.1 Mécanique")]
    h += I("capteur_gauchissement.png", 0.45, "Base ronde vissée sur la paroi, bras porte-potentiomètre et rotule "
                                              "(modèle Fusion « Commande gauchissement V2 »).")
    h += [P("Le digitaliseur est vissé sur la <b>paroi gauche</b> du fuselage. La boule de la commande de "
            "gauchissement se déplace le long d'un bras qui porte le potentiomètre ; comme la boule décrit un arc, "
            "le bras <b>pivote</b> sur son axe pour la suivre. Le potentiomètre ne mesure ainsi que le déplacement "
            "le long du bras.")]
    h += T([["Pièce", "Rôle"],
            ["Base extérieure + base intérieure (Ø 90 mm)", "Vissées dans la paroi par 2 vis : partie fixe"],
            ["Axe imprimé + goupille", "Articulation entre la base et le bras"],
            ["Bras porte-potentiomètre (169 mm, gravé PTG 82)", "Loge le potentiomètre dans sa fente longue ; "
             "2 petites fenêtres aux extrémités pour passer les fils"],
            ["Rotule", "S'emboîte sur le curseur du potentiomètre et se clipse sur la boule de la commande"]],
           [0.38, 0.62])
    h += [H2("3.2 Montage")]
    h += N("Souder le câble sur le potentiomètre (voir 3.3), fils passés par les fenêtres du bras.",
           "Mettre le potentiomètre dans la fente du bras.",
           "Assembler le bras sur la base avec l'axe imprimé et <b>mettre la goupille</b>.",
           "Visser la base sur la paroi gauche (2 vis).",
           "Emboîter la rotule sur le curseur, puis la clipser sur la boule de la commande.",
           "Manche à fond à gauche puis à droite : vérifier que le curseur n'arrive pas en butée et que le bras "
           "pivote librement.",
           "Laisser une <b>boucle de mou</b> au niveau de l'articulation, puis brider le câble sur la partie fixe : "
           "aucun effort ne doit arriver sur les soudures.")
    h += [H2("3.3 Câblage")]
    h += [P("Identique à la profondeur. Pattes aux deux bouts du potentiomètre : le fil de l'extrémité éloignée "
            "longe le bras jusqu'à l'autre fenêtre.")]
    h += table_cablage([["1", "4 blancs torsadés", "Piste, extrémité A", "GND"],
                        ["2", "Orange", "Piste, extrémité B", "+5 V"],
                        ["3", "Vert", "Curseur", "A1"],
                        ["—", "Bleu, marron", "Coupés ras et isolés", "—"]])
    h += schema_xlr_capteur(FILS_POT)
    h += [PageBreak()]

    # ---------------------------------------------------------------- 4. Palonnier
    h += [H1("4. Palonnier (F3)")]
    h += [H2("4.1 Mécanique")]
    h += deux_images("capteur_palonnier.png", "capteur_palonnier_chariot.png",
                     "À gauche : V-slot et support de l'encodeur (« Support encodeur »). À droite : les pièces du "
                     "chariot (« Mecanique palonier »).")
    h += [P("Mécanique d'imprimante 3D classique, avec beaucoup de pièces du commerce. Un <b>chariot</b> roule sur "
            "un profilé alu <b>V-slot 20 × 20</b> ; il est fixé sur <b>l'un des deux câbles</b> de la commande de "
            "palonnier. En bougeant, il entraîne une <b>courroie GT2</b> qui passe dans les rainures du profilé "
            "et fait tourner la petite poulie montée sur l'axe de l'encodeur, à une extrémité du profilé.")]
    h += [P("L'encodeur fait plusieurs tours sur la course complète : la résolution est excellente. Le nombre de "
            "dents de la poulie n'a pas besoin d'être connu : la calibration relève la course.")]
    h += attention(["Les efforts aux pieds sont importants. Les <b>butées</b> doivent être sur le palonnier ou "
                    "ses câbles, <b>jamais sur le chariot ni la courroie</b> : la courroie sauterait des dents (et "
                    "l'axe se décalerait) ou le chariot casserait.",
                    "Pas de fin de course : la position de départ est celle de la mise sous tension (palonnier au "
                    "neutre)."], "Butées mécaniques")
    h += [H2("4.2 Montage")]
    h += N("Monter l'encodeur sur son support, la poulie GT2 sur son axe (vis de blocage sur le méplat).",
           "Fixer le support en bout de V-slot, monter le chariot (roues) sur le profilé.",
           "Passer la courroie autour de la poulie et du renvoi, la fixer au chariot et la <b>tendre</b> : sans "
           "jeu, mais sans forcer sur l'axe de l'encodeur.",
           "Fixer le profilé dans le fuselage, parallèle au câble de palonnier.",
           "Palonnier au neutre, chariot au milieu de sa course : serrer le chariot sur le câble.",
           "Palonnier à fond des deux côtés : le chariot ne doit jamais toucher le support ni le bout du profilé.")
    h += [H2("4.3 Câblage")]
    h += [P("Encodeur E38S6G5 à sortie NPN (collecteur ouvert), alimenté en 5 V par le boîtier. Les couleurs de "
            "fils ci-dessous sont les plus courantes : <b>les vérifier sur l'étiquette</b> de l'encodeur.")]
    h += table_cablage([["1", "4 blancs torsadés", "0 V (noir) + blindage de l'encodeur", "GND"],
                        ["2", "Orange", "VCC (rouge)", "+5 V"],
                        ["3", "Vert", "Voie A (vert)", "D2"],
                        ["4", "Bleu", "Voie B (blanc)", "D3"],
                        ["—", "Marron", "Coupé ras et isolé. Isoler aussi le fil Z (jaune) de l'encodeur", "—"]])
    h += schema_xlr_capteur(FILS_ENC)
    h += astuce("Si l'axe tourne à l'envers : permuter vert et bleu (broches 3 et 4) côté encodeur, ou inverser "
                "l'axe dans le simulateur.")
    h += [PageBreak()]

    # ---------------------------------------------------------------- 5. Aérofreins
    h += [H1("5. Aérofreins (F4)")]
    h += [H2("5.1 Mécanique")]
    h += deux_images("capteur_aerofreins.png", "capteur_aerofreins_dessus.png",
                     "Modèle Fusion « Commande AF » : support gravé PTG 82, train d'engrenages, encodeur au centre "
                     "et, dessous, la patte d'aérofreins du planeur.")
    h += [P("L'encodeur récupère le mouvement de la <b>patte d'aérofreins</b> (pièce acier d'origine du planeur). "
            "La patte ne tourne que de 30 à 40° : un <b>train d'engrenages</b> multiplie ce mouvement pour "
            "augmenter la résolution.")]
    h += T([["Pièce", "Rôle"],
            ["Support de l'encodeur (fixe)", "Porte l'encodeur et les 3 axes fixes des satellites"],
            ["Couronne (80 dents, denture intérieure)", "En pivot sur le support, <b>entraînée par la patte</b>"],
            ["3 satellites (32 dents)", "Sur des axes fixes : ils transmettent le mouvement de la couronne au soleil"],
            ["Soleil (16 dents)", "Au centre, monté sur l'axe de l'encodeur"]], [0.38, 0.62])
    h += [P("Rapport : <b>80 / 16 = 5</b>. Les 30 à 40° de la patte deviennent 150 à 200° à l'encodeur, moins "
            "d'un tour. Le soleil tourne en sens inverse de la couronne : à corriger, si besoin, par l'inversion "
            "d'axe dans le simulateur.")]
    h += [H2("5.2 Montage")]
    h += N("Fixer l'encodeur sur le support ; emmancher le soleil sur son axe (6 mm).",
           "Monter les 3 satellites sur leurs axes, puis la couronne : vérifier que tout tourne <b>sans point dur</b> "
           "à la main (un peu de graisse PTFE sur les dentures).",
           "Fixer le support sur la structure, la couronne en prise avec la patte d'aérofreins.",
           "Aérofreins rentrés puis sortis à fond : rien ne doit forcer ni frotter.")
    h += [H2("5.3 Câblage")]
    h += [P("Identique au palonnier (encodeur E38S6G5), seules les entrées de la Leonardo changent.")]
    h += table_cablage([["1", "4 blancs torsadés", "0 V (noir) + blindage de l'encodeur", "GND"],
                        ["2", "Orange", "VCC (rouge)", "+5 V"],
                        ["3", "Vert", "Voie A (vert)", "D7"],
                        ["4", "Bleu", "Voie B (blanc)", "D8"],
                        ["—", "Marron", "Coupé ras et isolé. Isoler aussi le fil Z (jaune)", "—"]])
    h += schema_xlr_capteur(FILS_ENC)
    h += [PageBreak()]

    # ---------------------------------------------------------------- 6. Largage
    h += [H1("6. Largage (F5)")]
    h += [H2("6.1 Mécanique")]
    h += [P("Pas de pièce imprimée : un <b>fin de course d'imprimante 3D</b> est fixé à l'endroit où le câble de "
            "largage fait basculer le crochet. Quand on tire la commande de largage, le crochet bascule et appuie "
            "sur le levier du fin de course : le PC voit le <b>bouton 1</b> enfoncé.")]
    h += L("Régler la position pour que le contact se fasse <b>avant</b> la butée du crochet, sans que le levier "
           "du fin de course serve de butée.",
           "Fixer par 2 vis (trous du fin de course) ou par collier sur une pièce fixe.")
    h += [H2("6.2 Câblage")]
    h += [P("Deux modèles courants :")]
    h += T([["Modèle", "Câblage"],
            ["<b>Microrupteur nu</b> (3 bornes C, NO, NC)", "Borne C → 4 blancs (broche 1) ; borne NO → vert "
             "(broche 3). Borne NC libre ; orange non utilisé (isolé)."],
            ["<b>Petite carte avec LED</b> (3 fils VCC, GND, SIG)", "GND → blancs (broche 1) ; VCC → orange "
             "(broche 2) ; SIG → vert (broche 3). Vérifier que SIG passe à 0 V quand on appuie ; sinon, inverser "
             "le bouton dans le simulateur ou se brancher directement sur le microrupteur de la carte."]],
           [0.3, 0.7])
    h += schema_xlr_capteur(FILS_LARG)

    # ---------------------------------------------------------------- 7. Essais
    h += [H1("7. Essais et relevé")]
    h += N("Brancher chaque fiche sur l'embase du même nom (F1 sur PROFONDEUR F1, etc.).",
           "Brancher l'USB : palonnier au neutre, aérofreins rentrés.",
           "Sur le faux instrument, page <b>COMMANDES</b> (ou dans Windows : <font face='Mono'>joy.cpl</font>) : "
           "bouger chaque commande d'une butée à l'autre. La barre correspondante doit bouger, régulièrement, "
           "sans saut.",
           "Faire la calibration (mode d'emploi, chapitre Calibration).")
    h += [KeepTogether([P("Relevé à remplir et à garder avec le boîtier :")] +
                       T([["Fiche", "Commande", "Longueur de câble", "Capteur (réf., résolution)", "Remarque"]] +
                         [[f, c, "", "", ""] for f, c in (("F1", "Profondeur"), ("F2", "Gauchissement"),
                                                          ("F3", "Palonnier"), ("F4", "Aérofreins"),
                                                          ("F5", "Largage"))],
                         [0.09, 0.18, 0.18, 0.3, 0.25]))]
    if not seul:
        return h
    construire("ptg82_digitaliseurs.pdf", "Les digitaliseurs", h)


# =====================================================================================
# Annexe : structure du dépôt git
# =====================================================================================
ARBO = """simu-ptg82/
├── Readme.md                  présentation, liens vers tout
├── BACKLOG.md                 ce qui reste à faire
├── doc/
│   ├── *.pdf                  les documents (celui-ci compris)
│   ├── img/                   images des documents
│   └── src/gen_docs.py        génère les PDF ; gen_ecrans.py : écrans
├── controler/                 firmware de l'Arduino Leonardo
│   ├── controler-with-calibration.ino
│   ├── controler.ino
│   └── test_liaison_leonardo/ test de la liaison avec l'instrument
├── instrument/                programmes du faux instrument (RP2040)
│   ├── test_ecran/ test_potars/ test_buzzer/ test_cablage/
│   └── test_liaison/          pages, calibration guidée, protocole.h
└── hardware/
    ├── kicad/                 shield XLR (schéma, PCB, 3D)
    ├── boitier/               boîtier principal (.stl, .step, .f3d)
    ├── instrument/            boîtier du faux instrument
    ├── commandes/             digitaliseurs (un dossier par commande)
    ├── achats.md, bom-lcsc.md nomenclature et achats
    └── *.md, *.csv            plan et netlist du shield, guides"""


def partie_depot():
    h = []
    lien = '<link href="%s" color="#1F4E79"><u>%s</u></link>' % (DEPOT, DEPOT)
    h += [H1("1. Récupérer les fichiers")]
    h += [P("Tout le projet est dans un dépôt git public : " + lien + ".")]
    h += L("<b>Sans compte et sans logiciel</b> : sur la page du dépôt, bouton vert <b>Code</b> → <b>Download "
           "ZIP</b>. On obtient un dossier avec tous les fichiers.",
           "<b>Un seul fichier</b> : cliquer dessus dans GitHub, puis sur l'icône de téléchargement "
           "(<i>Download raw file</i>).",
           "<b>Avec git</b> (pour suivre les mises à jour) : <font face='Mono'>git clone " + DEPOT + "</font>, "
           "puis <font face='Mono'>git pull</font> de temps en temps.")
    h += [H1("2. Organisation des dossiers")]
    h += [code(ARBO)]
    h += [H1("3. Quel fichier pour quoi faire ?")]
    h += T([["Je veux…", "Fichier(s)", "Logiciel"],
            ["Imprimer une pièce", "<font face='Mono'>.stl</font> du dossier <font face='Mono'>hardware/…</font>",
             "Trancheur (PrusaSlicer, Cura, Bambu Studio…)"],
            ["Modifier une pièce", "<font face='Mono'>.f3d</font> (Fusion 360) ou <font face='Mono'>.step</font> "
             "(tous logiciels de CAO) ; pour les boîtiers, le script <font face='Mono'>cad_*.py</font>",
             "Fusion 360, FreeCAD, CadQuery"],
            ["Faire fabriquer la carte", "<font face='Mono'>hardware/kicad/</font>", "KiCad 9 (export Gerber pour JLCPCB)"],
            ["Programmer la Leonardo", "<font face='Mono'>controler/*.ino</font>", "Arduino IDE"],
            ["Programmer l'instrument", "<font face='Mono'>instrument/…/*.uf2</font> : copier sur la carte en mode "
             "BOOT ; ou le <font face='Mono'>.ino</font>", "Explorateur Windows ; Arduino IDE (cœur RP2040)"],
            ["Mettre à jour ces documents", "<font face='Mono'>doc/src/gen_docs.py</font> puis "
             "<font face='Mono'>python doc/src/gen_docs.py</font>", "Python 3 + reportlab"],
            ["Signaler un problème, proposer une amélioration", "Onglet <b>Issues</b> du dépôt", "Navigateur"]],
           [0.25, 0.45, 0.3])
    return h


# =====================================================================================
# Manuel : le faux instrument (écrans)
# =====================================================================================
def ecrans(*paires):
    """Écrans de l'instrument, 2 par ligne, avec leur légende."""
    lignes, ligne = [], []
    for nom, leg in paires:
        lw = 0.44 * LARGEUR
        src = PILImage.open(os.path.join(IMG, nom))
        w, hh = src.size
        ligne.append([Image(os.path.join(IMG, nom), width=lw, height=lw * hh / w), P(leg, "cap")])
        if len(ligne) == 2:
            lignes.append(ligne)
            ligne = []
    if ligne:
        lignes.append(ligne + [""])
    t = Table(lignes, colWidths=[LARGEUR / 2, LARGEUR / 2])
    t.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    return [t, Spacer(1, 4)]


def manuel_instrument():
    h = [H1("5. Le faux instrument")]
    h += [P("Le faux instrument, rond, dans le tableau de bord, est l'écran de réglage du simulateur. Il a un "
            "écran, deux molettes et deux boutons :")]
    h += T([["Commande", "Rôle"],
            ["Molette <b>SÉLECTEUR</b>", "Choisit la page affichée (4 positions)"],
            ["Molette <b>RÉGLAGE</b>", "Page DEBUG : remonte dans le journal"],
            ["Bouton <b>VALIDER</b>", "Action principale de la page (indiquée en bas de l'écran : « VAL: … »)"],
            ["Bouton <b>RETOUR</b>", "Action secondaire ou annulation (« RET: … »)"]], [0.3, 0.7])
    h += boite("État actuel", "Ces écrans sont ceux des programmes de test de la liaison (instrument "
               "<font face='Mono'>test_liaison</font>, Leonardo <font face='Mono'>test_liaison_leonardo</font>). "
               "Le firmware définitif de la Leonardo (joystick + liaison avec l'instrument) est en cours "
               "d'écriture : en attendant, avec le firmware joystick, l'instrument affiche « ? » et la calibration "
               "se fait avec le largage (§ 3.1).", GRIS, BLEU)
    h += [H2("5.1 À la mise sous tension")]
    h += ecrans(("ecran_intro.png", "Animation de démarrage (10 s) : un planeur traverse l'écran puis spirale "
                 "dans une pompe. Un appui sur un bouton la passe."),
                ("ecran_sans_liaison.png", "« ? » qui clignote en haut à droite : pas de liaison avec le boîtier "
                 "(câble F6, boîtier non alimenté, firmware)."))
    h += [P("<b>En-tête de toutes les pages</b> : nom de la page à gauche ; mode du boîtier (<b>NORM</b> = "
            "fonctionnement normal, <b>CALIB</b> = calibration en cours) ; à droite, un <b>point plein</b> = "
            "liaison avec le boîtier correcte.")]
    h += [H2("5.2 Changer de page")]
    h += [P("Tourner la molette SÉLECTEUR : de gauche à droite, <b>COMMANDES</b>, <b>LIAISON</b>, "
            "<b>VERSIONS</b>, <b>DEBUG</b>. Un petit bip confirme chaque changement de page.")]
    h += [H2("5.3 Page COMMANDES : position des capteurs")]
    h += ecrans(("ecran_commandes.png", "Commandes au repos : manche, palonnier au milieu, aérofreins rentrés."),
                ("ecran_commandes_largage.png", "Aérofreins sortis et largage tiré (case LARG pleine)."))
    h += T([["Ligne", "Commande", "Affichage"],
            ["PROF X", "Profondeur", "Valeur envoyée au PC (0 à 1023) et barre"],
            ["GAUC RX", "Gauchissement", "Idem"],
            ["PALO Y", "Palonnier", "Idem"],
            ["AERO Z", "Aérofreins", "Idem"],
            ["LARG", "Largage", "Case pleine quand la commande de largage est tirée"]], [0.15, 0.25, 0.6])
    h += L("<b>VALIDER</b> : lance la <b>calibration guidée</b> (§ 5.4).",
           "<b>RETOUR</b> : <b>recentre</b> les encodeurs. À utiliser si le palonnier ou les aérofreins semblent "
           "décalés : mettre d'abord le palonnier au neutre et les aérofreins rentrés, puis appuyer.")
    h += [H2("5.4 Calibration guidée")]
    h += [P("Elle relève la course réelle de chaque commande. Une commande à la fois, l'écran dit quoi faire ; la "
            "barre montre la commande concernée, les petits traits au-dessus marquent les butées relevées, et "
            "« course » indique la part de la plage utilisée.")]
    h += ecrans(("ecran_calib_1.png", "Étape 1/5 : manche tiré et poussé à fond. Les traits marquent les butées "
                 "atteintes."),
                ("ecran_calib_4.png", "Étape 4/5 : aérofreins rentrés puis sortis à fond (ici, en cours)."),
                ("ecran_calib_5.png", "Étape 5/5 : palonnier au neutre, aérofreins rentrés, puis VALIDER pour "
                 "enregistrer."),
                ("ecran_calib_ok.png", "Retour à la page COMMANDES : « Calibration enregistrée » pendant 3 s, "
                 "avec un bip."))
    h += N("Page COMMANDES, appuyer sur <b>VALIDER</b> : le boîtier passe en mode CALIB.",
           "Étape 1 : <b>manche tiré et poussé à fond</b>, puis VALIDER.",
           "Étape 2 : <b>manche à fond à gauche et à droite</b>, puis VALIDER.",
           "Étape 3 : <b>palonnier à fond des deux côtés</b>, puis VALIDER.",
           "Étape 4 : <b>aérofreins rentrés puis sortis à fond</b>, puis VALIDER.",
           "Étape 5 : <b>palonnier au neutre, aérofreins rentrés</b>, puis VALIDER : la calibration est "
           "enregistrée dans le boîtier (elle est conservée hors tension).")
    h += astuce(["À tout moment, <b>RETOUR</b> annule : l'ancienne calibration est conservée.",
                 "Une « course » inférieure à 50 % sur une commande indique un souci mécanique (capteur mal "
                 "entraîné, bague qui glisse) : le corriger avant de valider."])
    h += [H2("5.5 Page LIAISON : état de la communication")]
    h += ecrans(("ecran_liaison.png", "Compteurs de la liaison et réglages du boîtier."),
                ("ecran_versions.png", "Page VERSIONS (§ 5.6)."))
    h += T([["Ligne", "Signification"],
            ["recu / err", "Messages reçus du boîtier, et messages abîmés. <b>err doit rester à 0</b> (ou presque)"],
            ["envoye / cal", "Messages envoyés au boîtier ; cal = 1 si une calibration est enregistrée"],
            ["ZM / INV / VOL", "Réglages du boîtier : zone morte, inversion d'axes, volume des bips"],
            ["> …", "Dernière réponse du boîtier"]], [0.22, 0.78])
    h += [P("<b>VALIDER</b> augmente le volume des bips (0 à 3, puis retour à 0).")]
    h += [H2("5.6 Page VERSIONS")]
    h += [P("Versions des programmes du <b>boîtier</b> et de l'<b>instrument</b>, et version du protocole de "
            "communication des deux côtés (elles doivent être identiques). À donner en cas de demande d'aide.")]
    h += [H2("5.7 Page DEBUG : journal du boîtier")]
    h += ecrans(("ecran_debug.png", "Journal du boîtier en défilement : messages envoyés (>) et reçus (<), "
                 "ligne d'état toutes les 2 s."),)
    h += L("<b>VALIDER</b> : défilement automatique (les derniers messages, en bas).",
           "<b>RETOUR</b> : pause (« || PAUSE » dans l'en-tête).",
           "En pause, <b>molette RÉGLAGE</b> : remonte dans le journal (64 dernières lignes) ; à fond à droite = "
           "le plus récent.")
    return h


def doc_complet():
    global PREFIXE
    h = [Spacer(1, 25 * mm), P("ptg82 Simu shield", "sous"), Spacer(1, 4 * mm),
         P("Documentation complète", "titre"), Spacer(1, 4 * mm),
         P("Fonctionnement · mode d'emploi · fabrication du boîtier et de l'instrument", "sous"),
         Spacer(1, 10 * mm)]
    h += I("boitier_ferme.png", 0.75)
    h += [Spacer(1, 8 * mm),
          P("Interface des commandes de vol du simulateur de planeur ASK-21<br/>"
            "Arduino Leonardo + shield XLR · faux instrument RP2040-Zero", "sous"),
          Spacer(1, 6 * mm), P("Version %s du %s" % (VERSION, DATE), "sous"), PageBreak()]
    h += [P("Sommaire", "h1t")]
    h += T([["Partie", "Contenu"],
            ["A. Fonctionnement", "Schéma de principe, calculateur principal (Leonardo), calculateur secondaire "
             "(instrument), protocole de communication, état d'avancement"],
            ["B. Mode d'emploi", "Branchement, calibration, réglage du simulateur, dépannage"],
            ["C. Fabrication du boîtier principal", "Nomenclature, soudure du shield, connecteurs, faisceaux, "
             "assemblage, firmware"],
            ["D. Fabrication du faux instrument", "Nomenclature, brochage, câblage, épissures, tests, boîtier imprimé"],
            ["E. Les digitaliseurs", "Capteurs des commandes de vol : mécanique, montage, câblage et fiches XLR "
             "de chaque commande"],
            ["F. Annexe : le dépôt git", "Organisation des fichiers, téléchargement, quel fichier pour quoi faire"]],
           [0.32, 0.68])
    h += [P("Dans chaque partie, les numéros de section portent la lettre de la partie (B3, C5.2…). Un renvoi "
            "« § 5.6 » écrit sans lettre désigne une section de la même partie.")]
    h += sources() + [PageBreak()]
    h += table_des_matieres()
    parties = [("A", "Fonctionnement", "Comment ça marche, des capteurs au protocole série", partie_fonctionnement, None),
               ("B", "Mode d'emploi", "Branchement · calibration · simulateur · dépannage", lambda: doc_manuel(False),
                "boitier_ouvert_usb.png"),
               ("C", "Fabrication du boîtier principal", "Shield XLR · Leonardo · faisceaux · boîtier imprimé",
                lambda: doc_montage(False), "pcb_iso.png"),
               ("D", "Fabrication du faux instrument", "RP2040-Zero · OLED · molettes · boutons · buzzer",
                lambda: doc_instrument(False), "rp2040_connecteurs.jpg"),
               ("E", "Les digitaliseurs", "Capteurs des commandes de vol : mécanique, montage, câblage",
                lambda: partie_capteurs(False), "capteur_aerofreins.png"),
               ("F", "Annexe : le dépôt git", "Où sont les fichiers, comment les récupérer et les utiliser",
                partie_depot, None)]
    for lettre, titre, sous, f, img in parties:
        h += page_partie(lettre, titre, sous, img)
        PREFIXE = lettre
        try:
            h += f()
        finally:
            PREFIXE = ""
    construire("ptg82_documentation_complete.pdf", "Documentation complète", h, NIVEAUX_COMPLET)


if __name__ == "__main__":
    doc_montage()
    doc_manuel()
    doc_instrument()
    partie_capteurs()
    doc_complet()
