"""
Génère les deux documents PDF du projet ptg82 Simu shield :
  doc/ptg82_montage_cablage.pdf       guide de montage, nomenclature, connecteurs et câblage
  doc/ptg82_manuel_utilisation.pdf    manuel d'utilisation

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
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

HERE = os.path.dirname(os.path.abspath(__file__))
DOC = os.path.normpath(os.path.join(HERE, ".."))
IMG = os.path.join(DOC, "img")
DATE = "17/12/2026"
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


def H1(t):
    return P(t, "h1")


def H2(t):
    return P(t, "h2")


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
    w, h = ImageReader(chemin).getSize()
    lw = largeur * LARGEUR
    out = [Image(chemin, width=lw, height=lw * h / w)]
    if legende:
        out.append(P(legende, "cap"))
    return [KeepTogether(out)]


def page_de_garde(titre, sous_titre, image):
    out = [Spacer(1, 30 * mm), P("ptg82 Simu shield", "sous"), Spacer(1, 4 * mm), P(titre, "titre"),
           Spacer(1, 4 * mm), P(sous_titre, "sous"), Spacer(1, 14 * mm)]
    out += I(image, 0.85)
    out += [Spacer(1, 12 * mm),
            P("Interface des commandes de vol du simulateur de planeur ASK-21<br/>"
              "Arduino Leonardo + shield 8 connecteurs XLR 5 broches", "sous"),
            Spacer(1, 6 * mm), P("Version %s du %s" % (VERSION, DATE), "sous"), PageBreak()]
    return out


def construire(nom_fichier, titre_court, histoire):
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
    doc = SimpleDocTemplate(chemin, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=16 * mm, bottomMargin=20 * mm,
                            title="ptg82 Simu shield — " + titre_court, author="ptg82")
    doc.build(histoire, onFirstPage=pied, onLaterPages=pied)
    print("écrit :", chemin)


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
     "D0 — RX instrument → Leonardo", "D5 — bouton de calibration", "RP2040-Zero + écran GC9A01"),
    ("J7", "F7", "RÉSERVE 1", "Réserve", "A2", "A4", "—", "Potentiomètre et/ou bouton"),
    ("J8", "F8", "RÉSERVE 2", "Réserve", "A3", "A5", "—", "Potentiomètre et/ou bouton"),
]


# =====================================================================================
# Document 1 : montage et câblage
# =====================================================================================
def doc_montage():
    h = page_de_garde("Guide de montage et de câblage",
                      "Nomenclature · soudure · connecteurs · faisceaux · boîtier", "boitier_ferme.png")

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
             "1 fin de course (largage), faux instrument, 2 entrées de réserve"],
            ["Faisceaux F1 à F8", "1 câble blindé 4 conducteurs par capteur, fiche XLR 5 mâle côté boîtier"],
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
            ["Câble blindé 4 × 0,34 mm² + blindage (Sommer Binary 434, câble DMX)", "≈ 10 m", "Mesurer les longueurs réelles"],
            ["Potentiomètre 10 kΩ linéaire", "2", "Profondeur, gauchissement"],
            ["Encodeur incrémental E38S6G5 (sortie NPN collecteur ouvert, 5 à 24 V)", "2", "Palonnier, aérofreins"],
            ["Fin de course d'imprimante 3D (contact NO)", "1", "Largage, actionné en butée de la commande"],
            ["Écran rond 1,28\" GC9A01 (SPI, 7 broches) + RP2040-Zero", "1 + 1", "Faux instrument"],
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
    h += L("<b>1 capteur = 1 câble</b> blindé 4 conducteurs, fiche XLR 5 mâle côté boîtier.",
           "<b>Blindage relié à la broche 1 côté boîtier uniquement</b>. Côté capteur, le couper et l'isoler à la "
           "gaine : le relier aux deux bouts créerait une boucle de masse.",
           "Repérer chaque câble aux deux extrémités (F1…F8) avec une gaine de couleur.",
           "Noter les couleurs de fils réellement utilisées dans le tableau 5.7 et le garder avec le boîtier.",
           "Après fabrication, tester chaque faisceau broche par broche à l'ohmmètre (continuité et absence de "
           "court-circuit entre broches voisines).")
    h += [H2("5.2 F1 profondeur et F2 gauchissement — potentiomètres 10 kΩ")]
    h += T([["Broche XLR", "Potentiomètre", "Arduino"],
            ["1", "Extrémité « mini »", "GND"],
            ["2", "Extrémité « maxi »", "+5 V"],
            ["3", "Curseur (patte du milieu)", "A0 (F1) / A1 (F2)"],
            ["4, 5", "non connectées", "—"]], [0.2, 0.45, 0.35])
    h += astuce("Si l'axe varie à l'envers, inverser les deux extrémités (broches 1 et 2) côté potentiomètre, "
                "ou inverser l'axe dans le simulateur.")
    h += [H2("5.3 F3 palonnier et F4 aérofreins — encodeurs E38S6G5")]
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
    h += [H2("5.4 F5 largage — fin de course")]
    h += T([["Broche XLR", "Fin de course", "Arduino"],
            ["1", "Commun (COM / C)", "GND"],
            ["3", "Contact normalement ouvert (NO)", "D4"],
            ["2", "+5 V, seulement pour un module avec LED", "+5 V"]], [0.15, 0.6, 0.25])
    h += [P("Le contact se ferme quand la commande de largage arrive en butée : le PC voit le <b>bouton 1</b> enfoncé. "
            "Avec un module 3 fils (VCC, GND, SIG), vérifier que la sortie SIG passe bien à 0 V quand le levier est "
            "actionné ; sinon, utiliser directement le micro-rupteur (COM + NO).")]
    h += [H2("5.5 F6 faux instrument — RP2040-Zero + écran GC9A01")]
    h += T([["Broche XLR J6", "Signal", "Côté instrument"],
            ["1", "GND", "GND du RP2040-Zero, broche commune du bouton de panneau"],
            ["2", "+5 V", "Broche 5V du RP2040-Zero (son régulateur fournit le 3,3 V)"],
            ["3", "TX Leonardo (D1), 3,3 V", "GP1 (RX du RP2040)"],
            ["4", "RX Leonardo (D0)", "GP0 (TX du RP2040)"],
            ["5", "Bouton de calibration (D5)", "Bouton de panneau, l'autre borne à GND"]], [0.17, 0.33, 0.5])
    h += [P("Câblage écran → RP2040-Zero (fils Dupont, pas de PCB) :")]
    h += T([["Écran « 1.28\" TFT »", "VCC", "GND", "SCL", "SDA", "DC", "CS", "RST"],
            ["RP2040-Zero", "3V3", "GND", "GP10", "GP11", "GP8", "GP9", "GP12"]],
           [0.2] + [0.8 / 7] * 7)
    h += [P("L'écran n'a pas de broche de rétroéclairage : il reste allumé tant qu'il est alimenté.")]
    h += [H2("5.6 F7 et F8 — réserves")]
    h += [P("Deux signaux par connecteur, reliés à des entrées analogiques de la Leonardo (utilisables aussi en "
            "entrées logiques) : J7 broche 3 = A2, broche 4 = A4 ; J8 broche 3 = A3, broche 4 = A5. On peut y "
            "câbler un potentiomètre (comme F1 : extrémités sur 1 et 2, curseur sur 3 ou 4) ou un bouton entre "
            "la broche 3 ou 4 et la broche 1. <b>Il faut ajouter leur lecture dans le firmware.</b>")]
    h += [H2("5.7 Relevé des couleurs de fils (à remplir)")]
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
    construire("ptg82_montage_cablage.pdf", "Montage et câblage", h)


# =====================================================================================
# Document 2 : manuel d'utilisation
# =====================================================================================
def doc_manuel():
    h = page_de_garde("Manuel d'utilisation", "Branchement · calibration · réglage du simulateur · dépannage",
                      "boitier_ferme.png")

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

    h += [H1("5. Faux instrument")]
    h += [P("L'écran rond, piloté par son propre microcontrôleur, est relié par le faisceau F6. Il affichera la "
            "position des axes et guidera la calibration. <b>Fonction en cours de développement</b> : en attendant, "
            "le boîtier fonctionne normalement sans l'instrument branché.")]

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
            ["Valeurs qui tremblent", "Câble non blindé ou blindage relié aux deux bouts",
             "Blindage relié à la broche 1 côté boîtier seulement"]], [0.24, 0.33, 0.43])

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
    construire("ptg82_manuel_utilisation.pdf", "Manuel d'utilisation", h)


if __name__ == "__main__":
    doc_montage()
    doc_manuel()
