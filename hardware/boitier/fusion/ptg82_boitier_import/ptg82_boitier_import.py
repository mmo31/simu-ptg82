"""
Script Fusion : crée le design « ptg82 boitier » à partir de l'assemblage STEP du shield.

- nouveau design paramétrique, import de hardware/kicad/3d/ptg82_assemblage.step
  (shield équipé + 8 XLR Neutrik + barrettes + Arduino Leonardo) ;
- paramètres utilisateur de départ pour le boîtier ;
- enregistrement dans le projet Fusion actif.

Installation : Fusion > Utilitaires > Scripts et compléments > « + » à côté de « Mes scripts »
> sélectionner CE dossier (ptg82_boitier_import), puis Exécuter.
"""
import os
import traceback

import adsk.core
import adsk.fusion

HERE = os.path.dirname(os.path.abspath(__file__))
STEP = os.path.normpath(os.path.join(HERE, "..", "..", "..", "kicad", "3d", "ptg82_assemblage.step"))
NAME = "ptg82 boitier"

# nom, valeur, unité, commentaire
PARAMS = [
    ("ecart_leonardo_shield", "22.6", "mm", "Face sup. Leonardo -> face inf. shield (22,6 avec rehausse, 11,3 sans)"),
    ("epaisseur_paroi", "2.5", "mm", "Épaisseur des parois du boîtier"),
    ("epaisseur_fond", "2.5", "mm", "Épaisseur du fond"),
    ("jeu", "0.5", "mm", "Jeu entre la carte / les connecteurs et le boîtier"),
    ("diam_vis", "3.2", "mm", "Perçage M3"),
]


def run(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        if not os.path.exists(STEP):
            ui.messageBox("STEP introuvable :\n%s\n\nLancer d'abord cad_assembly.py." % STEP)
            return

        doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design = adsk.fusion.Design.cast(app.activeProduct)
        design.designType = adsk.fusion.DesignTypes.ParametricDesignType
        design.fusionUnitsManager.distanceDisplayUnits = adsk.fusion.DistanceUnits.MillimeterDistanceUnits

        for name, val, unit, comment in PARAMS:
            design.userParameters.add(name, adsk.core.ValueInput.createByString(val + " " + unit), unit, comment)

        im = app.importManager
        opts = im.createSTEPImportOptions(STEP)
        im.importToTarget(opts, design.rootComponent)

        # Composant vide pour le boîtier, à côté de l'assemblage électronique
        occ = design.rootComponent.occurrences.addNewComponent(adsk.core.Matrix3D.create())
        occ.component.name = "Boitier"

        # Projet « Simulateur PTG » s'il existe (activeProject échoue si aucun projet n'est ouvert)
        projects = app.data.activeHub.dataProjects
        found = [projects.item(i) for i in range(projects.count)
                 if projects.item(i).name == "Simulateur PTG"]
        project = found[0] if found else app.data.activeProject
        doc.saveAs(NAME, project.rootFolder, "Boîtier imprimé 3D du ptg82 Simu shield", "")
        ui.messageBox("Design « %s » créé dans le projet « %s »." % (NAME, project.name))
    except Exception:
        if ui:
            ui.messageBox("Erreur :\n%s" % traceback.format_exc())
