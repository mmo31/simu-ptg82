"""
Génère hardware/kicad/xlr_shield.kicad_sch à partir de design.py.

Les connexions sont faites par étiquettes (labels) posées sur chaque broche :
deux broches qui portent la même étiquette sont reliées.
Usage : "C:/Program Files/KiCad/9.0/bin/python.exe" gen_sch.py
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sexp import Str, dump, find_symbol, kid, kids, parse, pins  # noqa: E402
import design  # noqa: E402

KICAD_SYM = r"C:/Program Files/KiCad/9.0/share/kicad/symbols"
OUT = os.path.join(HERE, "..", design.PROJECT + ".kicad_sch")
S = Str

_libs = {}


def lib_symbol(lib_id):
    lib, name = lib_id.split(":")
    if lib not in _libs:
        with open(os.path.join(KICAD_SYM, lib + ".kicad_sym"), encoding="utf-8") as f:
            _libs[lib] = parse(f.read())
    sym = find_symbol(_libs[lib], name)
    assert sym is not None, lib_id
    assert kid(sym, "extends") is None, "symbole dérivé non géré : " + lib_id
    return sym


def r6(v):
    return round(v, 4)


def pin_points(comp):
    """Coordonnées schéma (y vers le bas) de l'extrémité de chaque broche + angle d'étiquette."""
    X, Y, a = comp["sch"]
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    out = {}
    for p in pins(lib_symbol(comp["lib"])):
        x, y = p["x"], -p["y"]          # bibliothèque : y vers le haut
        xr = x * ca + y * sa
        yr = -x * sa + y * ca
        label_angle = (p["rot"] + a + 180) % 360
        out.setdefault(p["num"], (r6(X + xr), r6(Y + yr), int(label_angle)))
    return out


def font(size=1.27, hide=False, justify=None):
    e = ["effects", ["font", ["size", size, size]]]
    if justify:
        e.append(["justify"] + justify)
    if hide:
        e.append(["hide", "yes"])
    return e


def prop(name, value, x, y, hide=False, angle=0):
    return ["property", S(name), S(value), ["at", r6(x), r6(y), angle], font(hide=hide)]


def label(net, x, y, angle):
    just = ["left", "bottom"] if angle in (0, 90) else ["right", "bottom"]
    return ["label", S(net), ["at", x, y, angle], ["fields_autoplaced", "yes"],
            font(justify=just), ["uuid", S(design.uid("label", net, str(x), str(y)))]]


def text(t, x, y, size=1.27):
    return ["text", S(t), ["exclude_from_sim", "no"], ["at", x, y, 0],
            font(size=size, justify=["left", "bottom"]), ["uuid", S(design.uid("text", t))]]


def main():
    comps = design.build()
    root = ["kicad_sch", ["version", "20250114"], ["generator", S("eeschema")],
            ["generator_version", S("9.0")], ["uuid", S(design.ROOT_UUID)], ["paper", S("A3")],
            ["title_block", ["title", S("ptg82 Simu shield - Arduino Leonardo")], ["date", S("2026-11-28")],
             ["rev", S("1")], ["company", S("Simulateur planeur ASK-21")],
             ["comment", 1, S("Genere par hardware/kicad/scripts/gen_sch.py depuis design.py")],
             ["comment", 2, S("XLR5 : 1=GND  2=+5V_SENS  3/4/5=signaux  G=masse boitier")]]]

    # Symboles de bibliothèque embarqués
    libs = ["lib_symbols"]
    for lib_id in sorted({c["lib"] for c in comps}):
        sym = [x for x in lib_symbol(lib_id)]
        sym[1] = S(lib_id)
        libs.append(sym)
    root.append(libs)

    body = []
    for c in comps:
        X, Y, a = c["sch"]
        X, Y = r6(X), r6(Y)
        c["sch"] = (X, Y, a)
        pts = pin_points(c)
        ys = [p[1] for p in pts.values()] or [Y]
        top, bot = min(ys + [Y]), max(ys + [Y])
        is_flag = c["ref"].startswith("#")
        lsym = lib_symbol(c["lib"])
        datasheet = next((x[2] for x in kids(lsym, "property") if x[1] == "Datasheet"), "")
        descr = next((x[2] for x in kids(lsym, "property") if x[1] == "Description"), "")
        inst = ["symbol", ["lib_id", S(c["lib"])], ["at", X, Y, a], ["unit", 1],
                ["exclude_from_sim", "no"], ["in_bom", "no" if is_flag else "yes"],
                ["on_board", "no" if is_flag else "yes"], ["dnp", "no"],
                ["fields_autoplaced", "yes"], ["uuid", S(c["uuid"])],
                prop("Reference", c["ref"], X + 2.54, top - 3.81, hide=is_flag),
                prop("Value", c["value"], X + 2.54, bot + 3.81),
                prop("Footprint", c["fp"], X, Y, hide=True),
                prop("Datasheet", datasheet, X, Y, hide=True),
                prop("Description", c["desc"] or descr, X, Y, hide=True)]
        for k, v in c["fields"].items():
            inst.append(prop(k, v, X, Y, hide=True))
        for num in pts:
            inst.append(["pin", S(num), ["uuid", S(design.uid("pin", c["ref"], num))]])
        inst.append(["instances", ["project", S(design.PROJECT),
                                   ["path", S("/" + design.ROOT_UUID), ["reference", S(c["ref"])],
                                    ["unit", 1]]]])
        body.append(inst)

        for num, (x, y, la) in pts.items():
            assert num in c["pins"], "%s : broche %s absente de design.py" % (c["ref"], num)
            net = c["pins"][num]
            if net:
                body.append(label(net, x, y, la))
            else:
                body.append(["no_connect", ["at", x, y],
                             ["uuid", S(design.uid("nc", c["ref"], num))]])

    body += [
        text("ARDUINO LEONARDO\n(shield empile, empreinte vue de dessus)", 50.8, 66.04, 2),
        text("RESISTANCES SERIE 220 ohms\ncote cable (X_...) -> cote Arduino", 142.24, 22.86, 2),
        text("PONT DIVISEUR TX 5V -> 3,3V\n(vers faux instrument RP2040)", 142.24, 167.64, 1.5),
        text("PROTECTION ESD (SRV05-4)", 228.6, 20.32, 2),
        text("CONNECTEURS XLR 5 FEMELLES (PCB)\n1=GND 2=+5V_SENS 3/4/5=signaux", 320.04, 30.48, 2),
        text("ALIMENTATION CAPTEURS\n+5V Leonardo -> polyfuse -> +5V_SENS", 35.56, 187.96, 2),
        text("BOUTON CALIBRATION\n(en parallele de J6 pin 5)", 147.32, 208.28, 1.5),
    ]
    root += body
    root += [["sheet_instances", ["path", S("/"), ["page", S("1")]]],
             ["embedded_fonts", "no"]]

    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(dump(root) + "\n")
    print("écrit :", os.path.normpath(OUT))


if __name__ == "__main__":
    main()
