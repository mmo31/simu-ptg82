"""
Génère le fichier projet KiCad (.kicad_pro) et la table de bibliothèque d'empreintes du projet.
Règles de conception compatibles JLCPCB (2 couches, standard) + classe de net "Power".
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, ".."))


def netclass(name, track, clearance, priority):
    return {
        "name": name, "priority": priority,
        "clearance": clearance, "track_width": track,
        "via_diameter": 0.6, "via_drill": 0.3,
        "microvia_diameter": 0.3, "microvia_drill": 0.1,
        "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25, "diff_pair_width": 0.2,
        "wire_width": 6, "bus_width": 12, "line_style": 0,
        "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)",
    }


def main():
    pro = {
        "board": {
            "design_settings": {
                "defaults": {},
                "rules": {
                    "min_clearance": 0.15,
                    "min_track_width": 0.15,
                    "min_via_diameter": 0.5,
                    "min_via_annular_width": 0.1,
                    "min_through_hole_diameter": 0.3,
                    "min_hole_clearance": 0.25,
                    "min_hole_to_hole": 0.5,
                    "min_copper_edge_clearance": 0.4,
                    "min_silk_clearance": 0.0,
                    "min_text_height": 0.8,
                    "min_text_thickness": 0.15,
                },
                "track_widths": [0.0, 0.25, 0.4, 0.6, 1.0],
                "via_dimensions": [{"diameter": 0.0, "drill": 0.0}, {"diameter": 0.6, "drill": 0.3}],
                "diff_pair_dimensions": [],
                "drc_exclusions": [],
            }
        },
        "boards": [],
        "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []},
        "meta": {"filename": design.PROJECT + ".kicad_pro", "version": 1},
        "net_settings": {
            "classes": [netclass("Default", 0.25, 0.2, 2147483647),
                        netclass("Power", 0.6, 0.2, 0)],
            "meta": {"version": 4},
            "netclass_patterns": [{"netclass": "Power", "pattern": p}
                                  for p in ("/GND", "/+5V", "/+5V_SENS")],
        },
        "pcbnew": {"page_layout_descr_file": ""},
        "schematic": {"page_layout_descr_file": ""},
        "sheets": [[design.ROOT_UUID, "Root"]],
        "text_variables": {},
    }
    with open(os.path.join(ROOT, design.PROJECT + ".kicad_pro"), "w", encoding="utf-8") as f:
        json.dump(pro, f, indent=2)

    with open(os.path.join(ROOT, "fp-lib-table"), "w", encoding="utf-8", newline="\n") as f:
        f.write('(fp_lib_table\n  (version 7)\n'
                '  (lib (name "xlr_shield")(type "KiCad")(uri "${KIPRJMOD}/xlr_shield.pretty")'
                '(options "")(descr "Empreintes du projet"))\n)\n')
    print("écrit : .kicad_pro + fp-lib-table dans", ROOT)


if __name__ == "__main__":
    main()
