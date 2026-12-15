"""
utils/i18n.py
============================================================
BRIXIA - Traduction de l'interface (français / anglais)
============================================================
Usage :
    from utils.i18n import t
    st.title(t("settings.title"))
    st.caption(t("settings.notifications.count", count=3))


Règles :
  - Le français est la langue de référence et de repli.
  - Une clé absente en anglais s'affiche en français.
  - Une clé absente partout s'affiche telle quelle (repérable).
  - Les noms de langues ne sont jamais traduits.
============================================================
"""


from __future__ import annotations


import streamlit as st



# Libellé affiché dans le sélecteur -> code de langue.
LANGUAGE_CODES = {
    "Français": "fr",
    "English": "en",
}
DEFAULT_CODE = "fr"



TRANSLATIONS: dict[str, dict[str, str]] = {
    "fr": {
        # --- Navigation ---
        "nav.home": "Accueil",
        "nav.simulation": "Simulation",
        "nav.results": "Résultats",
        "nav.analysis": "Analyse",
        "nav.settings": "Paramètres",
        "nav.help": "Aide",
        "analysis.tab.sensitivity": "Sensibilité",
        "analysis.tab.optimization": "Optimisation",


        # --- Application (app.py) ---
        "app.subtitle": " Performance Énergétique - Unité Sucrière ",
        "app.menu": "MENU PRINCIPAL",
        "app.simulation_label": "Simulation",
        "app.version": "Version {version}",
        "app.logout.button": "Se déconnecter",
        "app.logout.warning": (
            "Les résultats et paramètres de cette session seront effacés. "
            "Générez vos rapports avant de quitter."
        ),
        "app.logout.confirm": "Confirmer la déconnexion",
        "app.logout.title": "À bientôt !",
        "app.logout.message": (
            "Vous avez quitté l'interface BRIXIA. "
            "Votre session graphique a été réinitialisée."
        ),
        "app.logout.back": "Revenir à BRIXIA",
        "app.page_error": "La page « {page} » n'a pas pu être chargée.",
        "app.page_error.module": "Module concerné : {module}",
        "app.page_error.details": "Détails techniques",


        # --- Statuts ---
        "status.success": "Terminée",
        "status.converged": "Convergée",
        "status.error": "Erreur",
        "status.failed": "Échec",
        "status.running": "En cours",
        "status.not_run": "Non exécutée",
        "status.ok": "Validée",
        "status.warning": "Avertissement",
        "status.unknown": "État inconnu",


        # --- Composants communs ---
        "common.parameter": "Paramètre",
        "common.value": "Valeur",
        "section.evaporation": "Évaporation",
        "section.crystallization": "Cristallisation",
        "metric.feed_flow": "Débit d'alimentation",
        "metric.feed_total": "Alimentation",
        "metric.sucrose_in": "Saccharose entrant",
        "metric.water_in": "Eau entrante",
        "metric.evaporated_water": "Eau évaporée",
        "metric.syrup_flow": "Débit de sirop",
        "metric.thermal_duty": "Puissance thermique",
        "metric.crystal_mass": "Masse de cristaux",
        "metric.net_growth": "Croissance nette",
        "metric.mother_liquor": "Liqueur mère",
        "components.mass.none": "Aucune donnée de bilan massique disponible.",
        "components.mass.unavailable": (
            "Les variables de bilan massique ne sont pas disponibles "
            "dans la structure actuelle des résultats."
        ),
        "components.validation.ok": "Tous les paramètres sont valides.",
        "components.validation.errors": "Certains paramètres doivent être corrigés.",
        "components.table.error": (
            "Impossible d'afficher le tableau : format de données non pris en charge."
        ),
        "components.table.empty": "Aucune donnée à afficher.",
        "components.dict.empty": "Aucune donnée disponible.",
        "components.json.label": "Données détaillées (diagnostic)",
        "components.summary.title": "Résumé de la simulation",
        "components.summary.description": (
            "Principaux indicateurs issus du moteur scientifique."
        ),
        "components.summary.invalid": "Le résultat n'a pas le format attendu.",
        "components.download.unavailable": "Fichier indisponible : {name}",
        "components.download.read_error": "Impossible de lire le fichier : {name}",
        "components.download.label": "Télécharger {name}",
        "components.csv.label": "Télécharger les résultats CSV",
        "components.csv.error": "Impossible de préparer le fichier CSV.",
        "components.csv.empty": "Aucun tableau disponible pour le téléchargement.",
        "components.progress.label": "Progression",
        "components.progress.empty": "Aucune simulation à traiter.",
        "components.notifications.empty": "Aucune notification.",


        # --- Accueil ---
        "home.notifications.label": "Notifications",
        "home.notifications.label_count": "Notifications ({count})",
        "home.notifications.empty": "Aucune notification.",
        "home.title": "Performance Énergétique - Unité Sucrière ",
        "home.scope": (
            "Évaporation à multiples effets et cristallisation sous vide du saccharose."
        ),
        "home.actions.title": "Actions principales",
        "home.actions.new_simulation": "Nouvelle simulation",
        "home.actions.load_scenario": "Charger un scénario",
        "home.actions.results": "Consulter les résultats",
        "home.actions.analysis": "Analyse",
        "home.model_scope.title": "Périmètre du modèle",
        "home.model_scope.evaporation.title": "Évaporation à multiples effets",
        "home.model_scope.evaporation.description": (
            "Concentration du jus sucré par évaporation de l'eau dans une série "
            "d'effets. Étude de l'influence du nombre d'effets, des conditions "
            "opératoires et des échanges thermiques."
        ),
        "home.model_scope.evaporation.tags": (
            "Bilan matière · Bilan énergétique · Économie de vapeur"
        ),
        "home.model_scope.crystallization.title": "Cristallisation sous vide",
        "home.model_scope.crystallization.description": (
            "Formation des cristaux de saccharose à partir d'un sirop sursaturé "
            "sous vide. Analyse des paramètres de cristallisation et de la "
            "séparation des phases."
        ),
        "home.model_scope.crystallization.tags": (
            "Solubilité · Sursaturation · Cristaux · Liqueur mère"
        ),


        # --- Paramètres : général ---
        "settings.title": "Paramètres",
        "settings.scope": "Préférences de l'application BRIXIA.",
        "settings.section.general": "Préférences générales",
        "settings.section.session": "Notifications et session",


        # --- Paramètres : langue ---
        "settings.language.title": "Langue",
        "settings.language.description": "Langue d'affichage de l'interface BRIXIA.",
        "settings.language.label": "Langue de l'application",
        "settings.language.note": (
            "La langue principale de BRIXIA est le français."
        ),


        # --- Paramètres : unités ---
        "settings.units.title": "Système d'unités",
        "settings.units.description": "Unités utilisées pour l'affichage des grandeurs.",
        "settings.units.label": "Système d'unités",
        "settings.units.SI": "SI : kg/h, kW, °C, bar",
        "settings.units.INDUSTRIAL": "Industriel : t/h, MW, °C, bar",
        "settings.units.note": (
            "Cette préférence est mémorisée pour la session. "
            "Les conversions d'unités sont réalisées hors des pages de l'interface."
        ),


        # --- Paramètres : notifications ---
        "settings.notifications.title": "Notifications",
        "settings.notifications.description": (
            "Messages d'information affichés sur la page d'accueil."
        ),
        "settings.notifications.toggle": "Afficher les notifications sur l'accueil",
        "settings.notifications.count": "{count} notification(s) en mémoire.",
        "settings.notifications.none": "Aucune notification en mémoire.",
        "settings.notifications.clear": "Effacer les notifications",
        "settings.notifications.cleared": "Notifications effacées.",


        # --- Paramètres : session ---
        "settings.reset.title": "Session de travail",
        "settings.reset.description": (
            "Efface le cas de base, l'historique et les résultats d'analyse."
        ),
        "settings.reset.note": (
            "La langue, le système d'unités et les préférences de notifications "
            "sont conservés. Une nouvelle simulation de référence sera nécessaire."
        ),
        "settings.reset.button": "Réinitialiser la session",
        "settings.reset.warning": (
            "Cette action supprime toutes les données de travail de la session."
        ),
        "settings.reset.confirm": "Confirmer",
        "settings.reset.cancel": "Annuler",
        "settings.reset.done": "Session réinitialisée.",
                # --- Simulation ---
        "common.yes": "Oui",
        "common.no": "Non",
        "simulation.title": "Simulation du cas de base",
        "simulation.scope": (
            "Évaporation à multiples effets et cristallisation sous vide du saccharose."
        ),
        "simulation.section.operating_parameters": "Paramètres opératoires",
        "simulation.section.results": "Résultats",
        "simulation.operating_parameters.title": "Définir les paramètres du procédé",
        "simulation.input.correct_parameters": (
            "Corrigez les paramètres suivants avant de lancer la simulation."
        ),
        "simulation.running": "Simulation en cours…",
        "simulation.toast.success": "Simulation terminée.",

        "simulation.metrics.feed_flow": "Débit d'alimentation",
        "simulation.metrics.sucrose_flow": "Saccharose entrant",
        "simulation.metrics.water_flow": "Eau entrante",
        "simulation.metrics.evaporated_water": "Eau évaporée",
        "simulation.metrics.syrup_flow": "Débit de sirop",
        "simulation.metrics.thermal_duty": "Puissance thermique",
        "simulation.metrics.crystal_mass": "Masse de cristaux",
        "simulation.metrics.crystal_growth": "Croissance nette",
        "simulation.metrics.mother_liquor": "Liqueur mère",

        "simulation.engine.connected": "Moteur connecté",
        "simulation.engine.unavailable": "Moteur indisponible",
        "simulation.engine.unavailable_message": (
            "Le moteur de simulation n'est pas disponible. "
            "La simulation ne peut pas être lancée."
        ),
        "simulation.engine.unknown": "État du moteur inconnu",
        "simulation.engine.check_error": (
            "Impossible de vérifier l'état du moteur de simulation."
        ),

        "simulation.error.missing_inputs": "Aucun paramètre n'a été transmis au moteur.",
        "simulation.error.invalid_inputs": "Les paramètres saisis sont invalides.",
        "simulation.error.execution": (
            "La simulation n'a pas pu aboutir. Vérifiez les paramètres et réessayez."
        ),

        "simulation.status.success": "Simulation terminée avec succès.",
        "simulation.status.running": "Simulation en cours.",
        "simulation.status.unknown_error": "Erreur inconnue.",
        "simulation.status.not_run": "Aucune simulation n'a encore été exécutée.",

        "simulation.results.no_result": (
            "Aucun résultat disponible. Renseignez les paramètres puis lancez la simulation."
        ),
        "simulation.results.invalid_format": (
            "Les résultats ne sont pas dans un format exploitable."
        ),
        "simulation.tabs.summary": "Synthèse",
        "simulation.tabs.flowsheet": "Schéma du procédé",
        "simulation.tabs.validation": "Validation",
        "simulation.tabs.documents": "Documents",

        "simulation.summary.feed": "Alimentation",
        "simulation.summary.evaporation": "Évaporation",
        "simulation.summary.crystallization": "Cristallisation",
        "simulation.summary.evaporated_percentage": (
            "L'eau évaporée représente {percent} % du débit d'alimentation."
        ),

        "simulation.flowsheet.feed": "Alimentation",
        "simulation.flowsheet.evaporation": "Évaporation",
        "simulation.flowsheet.crystallization": "Cristallisation",
        "simulation.flowsheet.evaporated_water": "Eau évaporée",
        "simulation.flowsheet.crystals": "Cristaux",
        "simulation.flowsheet.mother_liquor": "Liqueur mère",
        "simulation.flowsheet.syrup": "Sirop",
        "simulation.flowsheet.insufficient_data": (
            "Les résultats ne contiennent pas assez de données pour tracer le schéma."
        ),
        "simulation.flowsheet.display_error": "Le schéma du procédé n'a pas pu être affiché.",

        "validation.category.feed": "Alimentation",
        "validation.category.evaporation": "Évaporation",
        "validation.category.connections": "Connexions",
        "validation.category.crystallization": "Cristallisation",
        "validation.category.overall": "Bilan global du procédé",
        "validation.category.energy": "Énergie",
        "validation.category.other": "Autres contrôles",

        "simulation.validation.success": "Tous les contrôles de validation sont réussis.",
        "simulation.validation.attention": "Certains contrôles de validation ont échoué.",
        "simulation.validation.total": "Contrôles",
        "simulation.validation.passed": "Réussis",
        "simulation.validation.failed": "Échoués",
        "simulation.validation.success_rate": "Taux de réussite : {rate} %",
        "simulation.validation.no_checks": "Aucun contrôle détaillé disponible.",
        "simulation.validation.no_usable_checks": "Aucun contrôle exploitable.",
        "simulation.validation.no_report": "Aucun rapport de validation disponible.",
        "simulation.validation.unsupported_format": (
            "Le rapport de validation est dans un format non pris en charge."
        ),
        "simulation.validation.unnamed_check": "Contrôle sans nom",
        "simulation.validation.check": "Contrôle",
        "simulation.validation.check_warning": "Ce contrôle n'est pas satisfait.",
        "simulation.validation.category_summary": "{category} : {passed}/{total} réussis",
        "simulation.validation.warnings_title": "Avertissements",

        "simulation.documents.generate_report": "Générer le rapport",
        "simulation.documents.generate_figures": "Générer les figures",
        "simulation.documents.download_report": "Télécharger le rapport",
        "simulation.documents.report_missing": (
            "Le rapport n'est plus disponible. Générez-le à nouveau."
        ),
        "simulation.documents.figures_title": "Figures",
        "simulation.documents.figures_missing": (
            "Les figures ne sont plus disponibles. Générez-les à nouveau."
        ),
        "simulation.documents.figure_display_error": "Impossible d'afficher la figure : {name}",

        "simulation.report.no_result": "Aucun résultat pour générer le rapport.",
        "simulation.report.generating": "Génération du rapport…",
        "simulation.report.generated": "Rapport généré.",
        "simulation.report.error": "Le rapport n'a pas pu être généré.",
        "simulation.figures.no_result": "Aucun résultat pour générer les figures.",
        "simulation.figures.generating": "Génération des figures…",
        "simulation.figures.generated": "{count} figure(s) générée(s).",
        "simulation.figures.empty": "Aucune figure n'a été produite.",
        "simulation.figures.error": "Les figures n'ont pas pu être générées.",

        # --- Notifications ---
        "notif.simulation.success": "Simulation du cas de base terminée.",
        "notif.simulation.failed": "La simulation du cas de base a échoué.",
        "notif.report.generated": "Rapport du cas de base généré.",
        "notif.figures.generated": "{count} figure(s) du cas de base générée(s).",
                # --- Saisie des paramètres ---
        "input.form.instruction": (
            "Renseignez les paramètres du procédé, puis lancez la simulation."
        ),
        "input.form.submit": "Lancer la simulation",
        "input.form.reset": "Réinitialiser les valeurs",

        "input.composition.total": "Total",
        "input.composition.balanced": "Composition équilibrée (100 %).",
        "input.composition.unbalanced": "Écart par rapport à 100 % : {difference} %.",

        "input.feed.title": "Jus d'alimentation",
        "input.feed.description": "Débit, température et composition massique du jus.",
        "input.feed.flow": "Débit massique (kg/h)",
        "input.feed.temperature": "Température (°C)",
        "input.feed.composition": "Composition massique",
        "input.feed.water": "Eau (%)",
        "input.feed.sucrose": "Saccharose (%)",
        "input.feed.reducing_sugars": "Sucres réducteurs (%)",
        "input.feed.soluble_non_sugars": "Non-sucres solubles (%)",
        "input.feed.insoluble_solids": "Matières insolubles (%)",

        "input.evaporator.title": "Batterie d'évaporation",
        "input.evaporator.description": (
            "Nombre d'effets, pression de vapeur et concentration visée."
        ),
        "input.evaporator.number_of_effects": "Nombre d'effets",
        "input.evaporator.steam_pressure": "Pression de vapeur de chauffe (MPa abs)",
        "input.evaporator.target_solids": "Matières sèches solubles visées (%)",
        "input.evaporator.last_effect_pressure": "Pression du dernier effet (MPa abs)",

        "input.crystallizer.title": "Cristallisation sous vide",
        "input.crystallizer.description": "Conditions opératoires du cristalliseur.",
        "input.crystallizer.temperature": "Température de cristallisation (°C)",
        "input.crystallizer.seed_flow": "Débit de semence (kg/h)",
        "input.crystallizer.pressure": "Pression de cristallisation (MPa abs)",
        "input.crystallizer.evaporated_water": "Eau évaporée au cristalliseur (kg/h)",

        "input.param.feed_flow_kg_h": "Débit d'alimentation",
        "input.param.feed_temperature_C": "Température d'alimentation",
        "input.param.water_fraction": "Fraction d'eau",
        "input.param.sucrose_fraction": "Fraction de saccharose",
        "input.param.reducing_sugars_fraction": "Fraction de sucres réducteurs",
        "input.param.soluble_non_sugars_fraction": "Fraction de non-sucres solubles",
        "input.param.insoluble_solids_fraction": "Fraction de matières insolubles",
        "input.param.number_of_effects": "Nombre d'effets",
        "input.param.target_soluble_solids_fraction": "Matières sèches solubles visées",
        "input.param.steam_pressure_MPa_abs": "Pression de vapeur de chauffe",
        "input.param.last_effect_pressure_MPa_abs": "Pression du dernier effet",
        "input.param.crystallization_temperature_C": "Température de cristallisation",
        "input.param.crystallization_pressure_MPa_abs": "Pression de cristallisation",
        "input.param.seed_crystals_kg_h": "Débit de semence",
        "input.param.crystallizer_evaporated_water_kg_h": "Eau évaporée au cristalliseur",

        "input.validation.boolean": "{parameter} : une valeur booléenne n'est pas acceptée.",
        "input.validation.numeric": "{parameter} : la valeur doit être numérique.",
        "input.validation.finite": "{parameter} : la valeur doit être finie.",
        "input.validation.fraction_range": (
            "{parameter} : la fraction doit être comprise entre 0 et 1."
        ),
        "input.validation.composition_sum": (
            "La somme des fractions massiques doit valoir 1 "
            "(actuellement {total}, soit {percent} %)."
        ),
        "input.validation.effects_integer": "Le nombre d'effets doit être un entier.",
        "input.validation.effects_range": (
            "Le nombre d'effets doit être compris entre {minimum} et {maximum}."
        ),
        "input.validation.positive": "{parameter} : la valeur doit être strictement positive.",
        "input.validation.nonnegative": "{parameter} : la valeur doit être positive ou nulle.",
        "input.validation.absolute_zero": (
            "{parameter} : la température doit être supérieure au zéro absolu (−273,15 °C)."
        ),
        "input.validation.pressure_order": (
            "La pression du dernier effet doit être inférieure "
            "à la pression de vapeur de chauffe."
        ),
        "input.validation.collection_error": "Impossible de lire les valeurs saisies.",
        "input.validation.construction_error": (
            "Les paramètres n'ont pas pu être transmis au simulateur."
        ),
        "input.validation.unexpected_error": (
            "Une erreur inattendue est survenue pendant la validation."
        ),
                # --- Résultats ---
        "results.title": "Résultats",
        "results.scope": (
            "Consultez, comparez et exportez les résultats "
            "de vos simulations du procédé sucrier."
        ),
        "results.refresh": "Actualiser",
        "results.tab.summary": "Synthèse",
        "results.tab.profiles": "Profils par effet",
        "results.tab.balances": "Bilans",
        "results.tab.compare": "Comparer",
        "results.tab.export": "Export",

        "results.not_available": "Non disponible",
        "results.not_applicable": "—",
        "results.unavailable": "Indisponible",
        "results.yes": "Oui",
        "results.no": "Non",
        "results.data_available": "Données disponibles",
        "results.unit.kb": "Ko",

        "results.no_simulation": (
            "Aucune simulation disponible. Lancez le cas de base depuis la page Simulation."
        ),
        "results.no_simulation_short": "Aucun résultat de cas de base disponible.",
        "results.metrics.steam_consumption": "Consommation de vapeur",
        "results.metrics.steam_economy": "Économie de vapeur",
        "results.metrics.evaporated_water": "Eau évaporée",
        "results.metrics.syrup_brix": "Brix du sirop",
        "results.help.steam_consumption": "Vapeur de chauffe consommée par la batterie.",
        "results.help.steam_economy": (
            "Masse d'eau évaporée par unité de masse de vapeur consommée."
        ),
        "results.calculation_status": "État des calculs",
        "results.base_case": "Cas de base",
        "results.sensitivity": "Sensibilité",
        "results.optimization": "Optimisation",
        "results.available": "Disponible",
        "results.not_performed": "Non réalisé",

        "results.remember_case": "Mémoriser ce cas pour comparaison",
        "results.case_name": "Nom du cas",
        "results.case_name_placeholder": "Nom du cas (ex. : 4 effets, 1,2 bar)",
        "results.remember": "Mémoriser",
        "results.enter_case_name": "Saisissez un nom pour ce cas.",
        "results.duplicate_case": "Un cas porte déjà ce nom.",
        "results.case_saved": "Cas « {name} » mémorisé.",
        "notif.results.case_saved": "Cas « {name} » mémorisé pour comparaison.",

        "results.profiles_unavailable": (
            "Les profils par effet ne sont pas fournis par la simulation en cours."
        ),
        "results.vapor_unavailable": "Les débits de vapeur par effet ne sont pas disponibles.",
        "results.temperature_unavailable": (
            "Les températures par effet ne sont pas disponibles."
        ),
        "results.chart.vapor": "Vapeur",
        "results.chart.temperature": "Température",
        "results.chart.steam_by_effect": "Vapeur par effet",
        "results.chart.temperature_by_effect": "Température par effet",
        "results.chart.steam_comparison": "Consommation de vapeur par cas",
        "results.effect_table": "Tableau par effet",

        "results.no_detailed_data": "Aucune donnée détaillée disponible.",
        "results.no_tabular_data": "Aucune donnée tabulaire à afficher.",
        "results.no_additional_indicators": "Aucun indicateur supplémentaire.",
        "results.invalid_result_structure": (
            "La structure du résultat n'est pas exploitable."
        ),
        "results.section.feed": "Alimentation",
        "results.section.evaporation": "Évaporation",
        "results.section.crystallization": "Cristallisation",
        "results.validation_status": "Validation du modèle",
        "results.checks_total": "Contrôles",
        "results.checks_passed": "Réussis",
        "results.checks_failed": "Échoués",
        "results.validation_success": "Tous les contrôles de validation sont réussis.",
        "results.validation_failure": "Certains contrôles de validation ont échoué.",
        "results.validation_unknown": "L'état de validation n'est pas indiqué.",
        "results.scientific_warnings": "Avertissements scientifiques",

        "results.no_sensitivity": "Aucune analyse de sensibilité disponible.",
        "results.details_unavailable": "Les détails du résultat ne sont pas disponibles.",
        "results.sensitivity_table_title": "Résultats de l'analyse de sensibilité",
        "results.sensitivity_table_error": "Le tableau de sensibilité n'a pas pu être affiché.",
        "results.additional_indicators": "Indicateurs complémentaires",
        "results.no_sensitivity_table": "Aucun tableau détaillé n'est fourni.",
        "results.no_optimization": "Aucune optimisation disponible.",
        "results.no_optimal_solution": "Aucune solution optimale n'a été trouvée.",
        "results.better_solution_found": "Une solution optimale a été trouvée.",
        "results.best_solution": "Meilleure solution",
        "results.solution_parameters_unavailable": (
            "Les paramètres de la solution ne sont pas disponibles."
        ),
        "results.optimization_indicators": "Indicateurs de l'optimisation",
        "results.no_additional_data": "Aucune donnée complémentaire.",

        "results.compare_need_two_cases": (
            "Mémorisez au moins deux cas depuis l'onglet Synthèse pour les comparer."
        ),
        "results.compare_select_cases": "Cas à comparer",
        "results.compare_select_at_least_two": "Sélectionnez au moins deux cas.",
        "results.compare_reference": "Cas de référence",
        "results.no_reference": "Aucune référence",
        "results.compare.steam": "Consommation de vapeur (kg/h)",
        "results.compare.steam_economy": "Économie de vapeur",
        "results.compare.evaporated": "Eau évaporée (kg/h)",
        "results.compare.syrup_brix": "Brix du sirop (°Bx)",
        "results.compare.efficiency": "Rendement thermique (%)",
        "results.compare.heat_duty": "Puissance thermique (kW)",
        "results.clear_history": "Effacer les cas mémorisés",

        "results.file_category": "Catégorie",
        "results.category.all": "Tous les résultats",
        "results.category.base_case": "Cas de base",
        "results.category.sensitivity": "Sensibilité",
        "results.category.optimization": "Optimisation",
        "results.category.other": "Autres",
        "results.file_type.report": "Rapport",
        "results.file_type.figure": "Figure",
        "results.file_type.table": "Tableau",
        "results.file_count.reports": "Rapports",
        "results.file_count.figures": "Figures",
        "results.file_count.tables": "Tableaux",
        "results.files_directory_error": (
            "Les dossiers de résultats ne sont pas accessibles."
        ),
        "results.no_files": "Aucun fichier généré pour cette catégorie.",
        "results.download_preview": "Téléchargement et aperçu",
        "results.select_file": "Fichier",
        "results.selected_file_unavailable": "Le fichier sélectionné n'est plus disponible.",
        "results.selected_file_inaccessible": "Le fichier sélectionné est inaccessible.",
        "results.file_type_label": "Type",
        "results.file_format": "Format",
        "results.file_size": "Taille",
        "results.download": "Télécharger {name}",
        "results.preview_figure_error": "La figure n'a pas pu être affichée.",
        "results.preview_report": "Aperçu du rapport",
        "results.preview_report_error": "Le rapport n'a pas pu être lu.",
        "results.preview_character_limit": "Aperçu limité à {count} caractères.",
        "results.preview_table": "Aperçu du tableau",
        "results.preview_row_limit": "Aperçu limité aux 100 premières lignes.",
        "results.preview_table_error": "Le tableau n'a pas pu être lu.",
        "results.json_information": (
            "Les fichiers JSON ne sont pas affichés : téléchargez-le pour le consulter."
        ),
        "results.pdf_information": (
            "L'aperçu des fichiers PDF n'est pas disponible : téléchargez-le pour le consulter."
        ),

        "results.table.parameter": "Paramètre",
        "results.table.value": "Valeur",
        "results.table.element": "Élément",
        "results.table.result": "Résultat",
        "results.table.effect": "Effet",
        "results.table.vapor": "Vapeur (kg/h)",
        "results.table.temperature": "Température (°C)",
        "results.table.type": "Type",
        "results.table.name": "Nom",
        "results.table.format": "Format",
        "results.table.size": "Taille (Ko)",
        "results.table.modified": "Dernière modification",
        "results.table.indicator": "Indicateur",

        "results.fields.feed_flow": "Débit d'alimentation",
        "results.fields.feed_temperature": "Température d'alimentation",
        "results.fields.feed_brix": "Brix d'alimentation",
        "results.fields.target_syrup_brix": "Brix du sirop visé",
        "results.fields.juice_purity": "Pureté du jus",
        "results.fields.number_of_effects": "Nombre d'effets",
        "results.fields.live_steam_pressure": "Pression de vapeur vive",
        "results.fields.steam_pressure": "Pression de vapeur",
        "results.fields.steam_consumption": "Consommation de vapeur",
        "results.fields.evaporated_water": "Eau évaporée",
        "results.fields.evaporation_rate": "Débit d'évaporation",
        "results.fields.syrup_flow": "Débit de sirop",
        "results.fields.syrup_brix": "Brix du sirop",
        "results.fields.brix": "Brix",
        "results.fields.temperature": "Température",
        "results.fields.pressure": "Pression",
        "results.fields.heat_duty": "Puissance thermique",
        "results.fields.energy_consumption": "Consommation d'énergie",
        "results.fields.thermal_efficiency": "Rendement thermique",
        "results.fields.efficiency": "Rendement",
        "results.fields.total_simulations": "Simulations totales",
        "results.fields.successful_simulations": "Simulations réussies",
        "results.fields.failed_simulations": "Simulations échouées",
        "results.fields.feasible_candidates": "Candidats réalisables",
        "results.fields.best_objective_value": "Meilleure valeur de l'objectif",
        "results.fields.objective_value": "Valeur de l'objectif",
        "results.fields.success_rate": "Taux de réussite",
        "results.fields.total_checks": "Contrôles totaux",
        "results.fields.passed_checks": "Contrôles réussis",
        "results.fields.failed_checks": "Contrôles échoués",
        "results.fields.is_valid": "Résultat valide",
                # --- Analyse ---
        "analysis.title": "Analyse du procédé",
        "analysis.scope": (
            "Étude de sensibilité et optimisation des performances "
            "énergétiques de la sucrerie."
        ),
        "analysis.section.tools": "Outils d'analyse",
        "analysis.section.analyses": "Analyses",
        "analysis.sensitivity.title": "Sensibilité",
        "analysis.sensitivity.description": (
            "Étudier l'influence des paramètres d'entrée sur les résultats de simulation."
        ),
        "analysis.sensitivity.tags": "Paramètres d'entrée · Résultats de simulation",
        "analysis.sensitivity.tab": "Analyse de sensibilité",
        "analysis.optimization.title": "Optimisation",
        "analysis.optimization.description": (
            "Rechercher les conditions opératoires répondant aux objectifs définis."
        ),
        "analysis.optimization.tags": "Conditions opératoires · Objectifs",
        "analysis.optimization.tab": "Optimisation",
        "analysis.sensitivity.name": "Analyse de sensibilité",
        "analysis.optimization.name": "Optimisation du procédé",
        "analysis.error.module_not_found": "Le module {module} est introuvable.",
        "analysis.error.check_file": (
            "Vérifiez que le fichier correspondant existe dans le dossier gui/."
        ),
        "analysis.error.import_failed": "Le module {module} n'a pas pu être chargé.",
        "analysis.error.no_render_function": (
            "Aucune fonction de rendu reconnue dans {module}."
        ),
        "analysis.error.render_function_hint": (
            "Le module doit exposer une fonction de rendu publique, par exemple "
            "render_sensitivity_page() ou render_optimization_page()."
        ),
        "analysis.error.runtime": "Une erreur est survenue dans : {name}.",
                # --- Aide ---
        "help.title": "Centre d'aide",
        "help.scope": "Documentation, assistance et informations scientifiques.",
        "help.tab.start": "Démarrage",
        "help.tab.faq": "FAQ",
        "help.tab.glossary": "Glossaire",
        "help.tab.docs": "Documentation",
        "help.tab.developers": "Développeurs",
        "help.tab.report": "Signaler un problème",

        "help.guide.title": "Guide de démarrage",
        "help.guide.intro": (
            "Suivez ces étapes pour effectuer votre première simulation avec BRIXIA."
        ),
        "help.guide.step1.title": "Ouvrir la simulation.",
        "help.guide.step1.text": "Choisissez la page {simulation} dans le menu latéral.",
        "help.guide.step2.title": "Configurer l'alimentation.",
        "help.guide.step2.text": (
            "Renseignez le débit, la température et la composition du jus."
        ),
        "help.guide.step3.title": "Configurer l'évaporation.",
        "help.guide.step3.text": (
            "Définissez le nombre d'effets, les pressions et la concentration visée."
        ),
        "help.guide.step4.title": "Configurer la cristallisation.",
        "help.guide.step4.text": (
            "Renseignez les paramètres disponibles dans le formulaire."
        ),
        "help.guide.step5.title": "Lancer le calcul.",
        "help.guide.step5.text": (
            "Corrigez les éventuelles erreurs signalées, puis validez."
        ),
        "help.guide.step6.title": "Examiner les résultats.",
        "help.guide.step6.text": (
            "Les onglets {summary}, {flowsheet} et {validation} présentent "
            "les bilans, le schéma du procédé et les contrôles."
        ),
        "help.guide.step7.title": "Conserver une trace.",
        "help.guide.step7.text": (
            "Dans l'onglet {documents}, générez le rapport scientifique et les "
            "graphiques ; la page {results} permet ensuite de les retrouver et "
            "de les télécharger."
        ),
        "help.guide.open_simulation": "Ouvrir la simulation",
        "help.guide.navigation_unavailable": (
            "La navigation automatique n'est pas disponible. Utilisez le menu latéral."
        ),

        "help.faq.title": "Foire aux questions",
        "help.faq.search_label": "Rechercher dans la FAQ",
        "help.faq.search_placeholder": "Exemple : Brix, langue, échec…",
        "help.faq.none": "Aucune question ne correspond à cette recherche.",
        "help.faq.purpose.q": "À quoi sert BRIXIA ?",
        "help.faq.purpose.a": (
            "BRIXIA est une interface de simulation et d'analyse d'un procédé sucrier "
            "comprenant l'évaporation à multiples effets et la cristallisation sous "
            "vide du saccharose."
        ),
        "help.faq.calculations.q": "Les calculs sont-ils réalisés dans l'interface ?",
        "help.faq.calculations.a": (
            "Non. Les calculs scientifiques sont réalisés par le moteur "
            "SUGAR_PROCESS_SIMULATOR. BRIXIA assure la saisie, la transmission des "
            "paramètres et la présentation des résultats."
        ),
        "help.faq.brix.q": "Que signifie le Brix ?",
        "help.faq.brix.a": (
            "Le degré Brix représente la concentration massique équivalente en "
            "saccharose d'une solution aqueuse. Dans les jus réels, les autres "
            "matières solubles influencent l'interprétation de cette mesure."
        ),
        "help.faq.failure.q": "Pourquoi une simulation peut-elle échouer ?",
        "help.faq.failure.a": (
            "Une simulation peut échouer à cause de paramètres invalides, d'une "
            "configuration incompatible, d'un problème de convergence ou d'une "
            "indisponibilité du moteur scientifique."
        ),
        "help.faq.results_vs_analysis.q": (
            "Quelle est la différence entre Résultats et Analyse ?"
        ),
        "help.faq.results_vs_analysis.a": (
            "La page Résultats présente les sorties d'une simulation. La page Analyse "
            "permet d'étudier l'influence des paramètres (sensibilité) et les "
            "possibilités d'optimisation."
        ),
        "help.faq.persistence.q": "Mes résultats sont-ils conservés après fermeture ?",
        "help.faq.persistence.a": (
            "Non. Les résultats et l'historique sont conservés uniquement pendant la "
            "session Streamlit : ils sont perdus à la fermeture du navigateur ou au "
            "redémarrage de l'application. Générez le rapport scientifique et les "
            "graphiques, puis téléchargez-les, pour garder une trace durable."
        ),
        "help.faq.settings.q": "Comment changer la langue ou le système d'unités ?",
        "help.faq.settings.a": (
            "Ouvrez la page Paramètres : vous y choisissez la langue de l'interface "
            "(français ou anglais) et le système d'unités, et vous gérez les "
            "notifications. Ces préférences sont conservées pendant la session."
        ),
        "help.faq.effects.q": "Puis-je modifier le nombre d'effets ?",
        "help.faq.effects.a": (
            "Le nombre d'effets est défini dans les paramètres du procédé, dans les "
            "limites autorisées par le moteur scientifique."
        ),

        "help.glossary.title": "Glossaire scientifique",
        "help.glossary.search_label": "Rechercher un terme",
        "help.glossary.search_placeholder": "Exemple : sursaturation",
        "help.glossary.none": "Aucun terme ne correspond à cette recherche.",
        "help.glossary.energy_balance.term": "Bilan énergétique",
        "help.glossary.energy_balance.definition": (
            "Relation de conservation de l'énergie tenant compte des flux entrants, "
            "sortants et des éventuelles pertes."
        ),
        "help.glossary.mass_balance.term": "Bilan massique",
        "help.glossary.mass_balance.definition": (
            "Relation de conservation de la matière entre les entrées, les sorties "
            "et l'accumulation éventuelle."
        ),
        "help.glossary.brix.term": "Brix (°Bx)",
        "help.glossary.brix.definition": (
            "Indicateur de concentration massique en matières solubles, exprimé en "
            "équivalent saccharose pour une solution de référence."
        ),
        "help.glossary.heat_duty.term": "Charge thermique",
        "help.glossary.heat_duty.definition": (
            "Puissance thermique nécessaire ou transférée au cours d'une opération."
        ),
        "help.glossary.convergence.term": "Convergence",
        "help.glossary.convergence.definition": (
            "Situation dans laquelle la méthode numérique atteint une solution stable "
            "respectant les critères de tolérance fixés."
        ),
        "help.glossary.crystallization.term": "Cristallisation",
        "help.glossary.crystallization.definition": (
            "Opération de formation de cristaux à partir d'une solution sursaturée."
        ),
        "help.glossary.steam_economy.term": "Économie de vapeur",
        "help.glossary.steam_economy.definition": (
            "Rapport entre la quantité d'eau évaporée et la quantité de vapeur vive "
            "consommée, selon la convention de calcul retenue."
        ),
        "help.glossary.bpe.term": "EPE",
        "help.glossary.bpe.definition": (
            "Élévation du point d'ébullition : augmentation de la température "
            "d'ébullition d'une solution par rapport à celle du solvant pur à la "
            "même pression."
        ),
        "help.glossary.multiple_effects.term": "Effets multiples",
        "help.glossary.multiple_effects.definition": (
            "Organisation de plusieurs évaporateurs en série thermique, dans laquelle "
            "la vapeur produite dans un effet peut chauffer l'effet suivant."
        ),
        "help.glossary.mother_liquor.term": "Liqueur mère",
        "help.glossary.mother_liquor.definition": (
            "Phase liquide restante après séparation des cristaux formés lors de la "
            "cristallisation."
        ),
        "help.glossary.purity.term": "Pureté",
        "help.glossary.purity.definition": (
            "Part de saccharose dans la matière sèche d'un jus ou d'un sirop, "
            "exprimée en pourcentage."
        ),
        "help.glossary.supersaturation.term": "Sursaturation",
        "help.glossary.supersaturation.definition": (
            "État dans lequel la concentration en soluté dépasse la concentration "
            "d'équilibre de saturation, dans les conditions considérées."
        ),

        "help.docs.title": "Hypothèses et limites du modèle",
        "help.docs.evaporation.title": "Modélisation de l'évaporation",
        "help.docs.evaporation.text": (
            "Le comportement de la solution sucrée et les propriétés thermodynamiques "
            "dépendent des modèles et corrélations implémentés dans le moteur "
            "scientifique."
        ),
        "help.docs.crystallization.title": "Modélisation de la cristallisation",
        "help.docs.crystallization.text": (
            "Les résultats dépendent des hypothèses retenues pour l'équilibre "
            "solide-liquide, la solubilité du saccharose et les éventuelles "
            "cinétiques de cristallisation."
        ),
        "help.docs.limits.title": "Limites d'interprétation",
        "help.docs.limits.text": (
            "Les résultats sont conditionnés par les hypothèses, les propriétés "
            "physiques, les données d'entrée et les méthodes numériques du moteur. "
            "Ils doivent être interprétés dans ce cadre et confrontés aux données "
            "expérimentales disponibles."
        ),
        "help.docs.references": "Références",

        "help.developers.title": "Contacter les développeurs",
        "help.developers.none": (
            "Les coordonnées des développeurs ne sont pas encore configurées."
        ),
        "help.developers.default_name": "Développeur {number}",
        "help.developers.default_role": "Développeur BRIXIA",
        "help.developers.email": "E-mail",
        "help.developers.send_email": "Envoyer un e-mail",
        "help.developers.email_missing": "Adresse e-mail à compléter.",
        "help.developers.linkedin": "Profil LinkedIn",
        "help.developers.linkedin_missing": "Profil LinkedIn à compléter.",

        "help.report.title": "Signaler un problème",
        "help.report.intro": "Décrivez le problème rencontré afin de faciliter son diagnostic.",
        "help.report.category": "Catégorie du problème",
        "help.report.category.simulation": "Erreur de simulation",
        "help.report.category.display": "Problème d'affichage",
        "help.report.category.parameters": "Problème de paramètres",
        "help.report.category.export": "Problème d'export",
        "help.report.category.other": "Autre",
        "help.report.page": "Page concernée",
        "help.report.page_other": "Autre",
        "help.report.description": "Description du problème",
        "help.report.description_placeholder": (
            "Décrivez les étapes pour reproduire le problème, le message d'erreur "
            "et le comportement observé…"
        ),
        "help.report.include_diagnostics": (
            "Joindre les informations techniques (version, langue, état de la simulation)"
        ),
        "help.report.submit": "Préparer le signalement",
        "help.report.empty": "Veuillez décrire le problème avant de continuer.",
        "help.report.prepared": "Votre signalement a été préparé.",
        "help.report.content": "Contenu du signalement",
        "help.report.download": "Télécharger le signalement (.txt)",
        "help.report.no_recipient": (
            "Aucune adresse e-mail de développeur n'est encore configurée. "
            "Téléchargez ou copiez le signalement pour le transmettre."
        ),
        "help.report.open_mail": "Ouvrir le logiciel de messagerie",
        "help.report.truncated": (
            "Le message est abrégé dans le courriel : joignez le fichier téléchargé "
            "pour transmettre le signalement complet."
        ),
        "notif.help.report_prepared": "Signalement de problème préparé.",
                "simulation.documents.download_report": "Télécharger le rapport (PDF)",
        "simulation.report.pdf_title": "Rapport du cas de base",
        "help.report.download": "Télécharger le signalement (PDF)",
    },


    "en": {
        # --- Navigation ---
        "nav.home": "Home",
        "nav.simulation": "Simulation",
        "nav.results": "Results",
        "nav.analysis": "Analysis",
        "nav.settings": "Settings",
        "nav.help": "Help",
        "analysis.tab.sensitivity": "Sensitivity",
        "analysis.tab.optimization": "Optimization",


        # --- Application (app.py) ---
        "app.subtitle": "Energy Performance — Sugar Process Unit",
        "app.menu": "MAIN MENU",
        "app.simulation_label": "Simulation",
        "app.version": "Version {version}",
        "app.logout.button": "Log out",
        "app.logout.warning": (
            "The results and settings of this session will be cleared. "
            "Generate your reports before leaving."
        ),
        "app.logout.confirm": "Confirm log out",
        "app.logout.title": "See you soon!",
        "app.logout.message": (
            "You have left the BRIXIA interface. "
            "Your interface session has been reset."
        ),
        "app.logout.back": "Back to BRIXIA",
        "app.page_error": "The page \"{page}\" could not be loaded.",
        "app.page_error.module": "Module concerned: {module}",
        "app.page_error.details": "Technical details",


        # --- Statuses ---
        "status.success": "Completed",
        "status.converged": "Converged",
        "status.error": "Error",
        "status.failed": "Failed",
        "status.running": "Running",
        "status.not_run": "Not run",
        "status.ok": "Validated",
        "status.warning": "Warning",
        "status.unknown": "Unknown status",


        # --- Common components ---
        "common.parameter": "Parameter",
        "common.value": "Value",
        "section.evaporation": "Evaporation",
        "section.crystallization": "Crystallization",
        "metric.feed_flow": "Feed flow",
        "metric.feed_total": "Feed",
        "metric.sucrose_in": "Incoming sucrose",
        "metric.water_in": "Incoming water",
        "metric.evaporated_water": "Evaporated water",
        "metric.syrup_flow": "Syrup flow",
        "metric.thermal_duty": "Thermal duty",
        "metric.crystal_mass": "Crystal mass",
        "metric.net_growth": "Net crystal growth",
        "metric.mother_liquor": "Mother liquor",
        "components.mass.none": "No mass balance data available.",
        "components.mass.unavailable": (
            "Mass balance variables are not available "
            "in the current results structure."
        ),
        "components.validation.ok": "All parameters are valid.",
        "components.validation.errors": "Some parameters need to be corrected.",
        "components.table.error": (
            "Unable to display the table: unsupported data format."
        ),
        "components.table.empty": "No data to display.",
        "components.dict.empty": "No data available.",
        "components.json.label": "Detailed data (diagnostics)",
        "components.summary.title": "Simulation summary",
        "components.summary.description": (
            "Main indicators produced by the scientific engine."
        ),
        "components.summary.invalid": "The result does not have the expected format.",
        "components.download.unavailable": "File unavailable: {name}",
        "components.download.read_error": "Unable to read the file: {name}",
        "components.download.label": "Download {name}",
        "components.csv.label": "Download results as CSV",
        "components.csv.error": "Unable to prepare the CSV file.",
        "components.csv.empty": "No table available for download.",
        "components.progress.label": "Progress",
        "components.progress.empty": "No simulation to process.",
        "components.notifications.empty": "No notifications.",


        # --- Home ---
        "home.notifications.label": "Notifications",
        "home.notifications.label_count": "Notifications ({count})",
        "home.notifications.empty": "No notifications.",
        "home.title": " Energy Performance — Sugar Process Unit",
        "home.scope": (
            "Multiple-effect evaporation and vacuum crystallization of sucrose."
        ),
        "home.actions.title": "Main actions",
        "home.actions.new_simulation": "New simulation",
        "home.actions.load_scenario": "Load a scenario",
        "home.actions.results": "View results",
        "home.actions.analysis": "Analysis",
        "home.model_scope.title": "Model scope",
        "home.model_scope.evaporation.title": "Multiple-effect evaporation",
        "home.model_scope.evaporation.description": (
            "Concentration of sugar juice by evaporating water through a series "
            "of effects. Study of the influence of the number of effects, "
            "operating conditions and heat exchanges."
        ),
        "home.model_scope.evaporation.tags": (
            "Mass balance · Energy balance · Steam economy"
        ),
        "home.model_scope.crystallization.title": "Vacuum crystallization",
        "home.model_scope.crystallization.description": (
            "Formation of sucrose crystals from a supersaturated syrup under "
            "vacuum. Analysis of crystallization parameters and phase separation."
        ),
        "home.model_scope.crystallization.tags": (
            "Solubility · Supersaturation · Crystals · Mother liquor"
        ),


        # --- Settings: general ---
        "settings.title": "Settings",
        "settings.scope": "BRIXIA application preferences.",
        "settings.section.general": "General preferences",
        "settings.section.session": "Notifications and session",


        # --- Settings: language ---
        "settings.language.title": "Language",
        "settings.language.description": "Display language of the BRIXIA interface.",
        "settings.language.label": "Application language",
        "settings.language.note": (
            "The interface is being translated progressively. "
            "Texts not yet translated remain in French."
        ),


        # --- Settings: units ---
        "settings.units.title": "Unit system",
        "settings.units.description": "Units used to display quantities.",
        "settings.units.label": "Unit system",
        "settings.units.SI": "SI: kg/h, kW, °C, bar",
        "settings.units.INDUSTRIAL": "Industrial: t/h, MW, °C, bar",
        "settings.units.note": (
            "This preference is kept for the session. "
            "Unit conversions are performed outside the interface pages."
        ),


        # --- Settings: notifications ---
        "settings.notifications.title": "Notifications",
        "settings.notifications.description": (
            "Information messages shown on the home page."
        ),
        "settings.notifications.toggle": "Show notifications on the home page",
        "settings.notifications.count": "{count} notification(s) in memory.",
        "settings.notifications.none": "No notifications in memory.",
        "settings.notifications.clear": "Clear notifications",
        "settings.notifications.cleared": "Notifications cleared.",


        # --- Settings: session ---
        "settings.reset.title": "Working session",
        "settings.reset.description": (
            "Clears the base case, the history and the analysis results."
        ),
        "settings.reset.note": (
            "Language, unit system and notification preferences are kept. "
            "A new reference simulation will be required."
        ),
        "settings.reset.button": "Reset session",
        "settings.reset.warning": (
            "This action deletes all working data of the session."
        ),
        "settings.reset.confirm": "Confirm",
        "settings.reset.cancel": "Cancel",
        "settings.reset.done": "Session reset.",
                # --- Simulation ---
        "common.yes": "Yes",
        "common.no": "No",
        "simulation.title": "Base case simulation",
        "simulation.scope": (
            "Multiple-effect evaporation and vacuum crystallization of sucrose."
        ),
        "simulation.section.operating_parameters": "Operating parameters",
        "simulation.section.results": "Results",
        "simulation.operating_parameters.title": "Define the process parameters",
        "simulation.input.correct_parameters": (
            "Correct the following parameters before running the simulation."
        ),
        "simulation.running": "Simulation in progress…",
        "simulation.toast.success": "Simulation completed.",

        "simulation.metrics.feed_flow": "Feed flow",
        "simulation.metrics.sucrose_flow": "Incoming sucrose",
        "simulation.metrics.water_flow": "Incoming water",
        "simulation.metrics.evaporated_water": "Evaporated water",
        "simulation.metrics.syrup_flow": "Syrup flow",
        "simulation.metrics.thermal_duty": "Thermal duty",
        "simulation.metrics.crystal_mass": "Crystal mass",
        "simulation.metrics.crystal_growth": "Net crystal growth",
        "simulation.metrics.mother_liquor": "Mother liquor",

        "simulation.engine.connected": "Engine connected",
        "simulation.engine.unavailable": "Engine unavailable",
        "simulation.engine.unavailable_message": (
            "The simulation engine is not available. "
            "The simulation cannot be run."
        ),
        "simulation.engine.unknown": "Engine status unknown",
        "simulation.engine.check_error": (
            "Unable to check the status of the simulation engine."
        ),

        "simulation.error.missing_inputs": "No parameters were passed to the engine.",
        "simulation.error.invalid_inputs": "The entered parameters are invalid.",
        "simulation.error.execution": (
            "The simulation could not be completed. Check the parameters and try again."
        ),

        "simulation.status.success": "Simulation completed successfully.",
        "simulation.status.running": "Simulation in progress.",
        "simulation.status.unknown_error": "Unknown error.",
        "simulation.status.not_run": "No simulation has been run yet.",

        "simulation.results.no_result": (
            "No results available. Fill in the parameters, then run the simulation."
        ),
        "simulation.results.invalid_format": (
            "The results are not in a usable format."
        ),
        "simulation.tabs.summary": "Summary",
        "simulation.tabs.flowsheet": "Process flowsheet",
        "simulation.tabs.validation": "Validation",
        "simulation.tabs.documents": "Documents",

        "simulation.summary.feed": "Feed",
        "simulation.summary.evaporation": "Evaporation",
        "simulation.summary.crystallization": "Crystallization",
        "simulation.summary.evaporated_percentage": (
            "Evaporated water represents {percent}% of the feed flow."
        ),

        "simulation.flowsheet.feed": "Feed",
        "simulation.flowsheet.evaporation": "Evaporation",
        "simulation.flowsheet.crystallization": "Crystallization",
        "simulation.flowsheet.evaporated_water": "Evaporated water",
        "simulation.flowsheet.crystals": "Crystals",
        "simulation.flowsheet.mother_liquor": "Mother liquor",
        "simulation.flowsheet.syrup": "Syrup",
        "simulation.flowsheet.insufficient_data": (
            "The results do not contain enough data to draw the flowsheet."
        ),
        "simulation.flowsheet.display_error": "The process flowsheet could not be displayed.",

        "validation.category.feed": "Feed",
        "validation.category.evaporation": "Evaporation",
        "validation.category.connections": "Connections",
        "validation.category.crystallization": "Crystallization",
        "validation.category.overall": "Overall process balance",
        "validation.category.energy": "Energy",
        "validation.category.other": "Other checks",

        "simulation.validation.success": "All validation checks passed.",
        "simulation.validation.attention": "Some validation checks failed.",
        "simulation.validation.total": "Checks",
        "simulation.validation.passed": "Passed",
        "simulation.validation.failed": "Failed",
        "simulation.validation.success_rate": "Success rate: {rate}%",
        "simulation.validation.no_checks": "No detailed checks available.",
        "simulation.validation.no_usable_checks": "No usable checks.",
        "simulation.validation.no_report": "No validation report available.",
        "simulation.validation.unsupported_format": (
            "The validation report is in an unsupported format."
        ),
        "simulation.validation.unnamed_check": "Unnamed check",
        "simulation.validation.check": "Check",
        "simulation.validation.check_warning": "This check is not satisfied.",
        "simulation.validation.category_summary": "{category}: {passed}/{total} passed",
        "simulation.validation.warnings_title": "Warnings",

        "simulation.documents.generate_report": "Generate the report",
        "simulation.documents.generate_figures": "Generate the figures",
        "simulation.documents.download_report": "Download the report",
        "simulation.documents.report_missing": (
            "The report is no longer available. Generate it again."
        ),
        "simulation.documents.figures_title": "Figures",
        "simulation.documents.figures_missing": (
            "The figures are no longer available. Generate them again."
        ),
        "simulation.documents.figure_display_error": "Unable to display the figure: {name}",

        "simulation.report.no_result": "No result available to generate the report.",
        "simulation.report.generating": "Generating the report…",
        "simulation.report.generated": "Report generated.",
        "simulation.report.error": "The report could not be generated.",
        "simulation.figures.no_result": "No result available to generate the figures.",
        "simulation.figures.generating": "Generating the figures…",
        "simulation.figures.generated": "{count} figure(s) generated.",
        "simulation.figures.empty": "No figure was produced.",
        "simulation.figures.error": "The figures could not be generated.",

        # --- Notifications ---
        "notif.simulation.success": "Base case simulation completed.",
        "notif.simulation.failed": "The base case simulation failed.",
        "notif.report.generated": "Base case report generated.",
        "notif.figures.generated": "{count} base case figure(s) generated.",
                # --- Input forms ---
        "input.form.instruction": (
            "Enter the process parameters, then run the simulation."
        ),
        "input.form.submit": "Run the simulation",
        "input.form.reset": "Reset values",

        "input.composition.total": "Total",
        "input.composition.balanced": "Balanced composition (100%).",
        "input.composition.unbalanced": "Deviation from 100%: {difference}%.",

        "input.feed.title": "Feed juice",
        "input.feed.description": "Flow rate, temperature and mass composition of the juice.",
        "input.feed.flow": "Mass flow rate (kg/h)",
        "input.feed.temperature": "Temperature (°C)",
        "input.feed.composition": "Mass composition",
        "input.feed.water": "Water (%)",
        "input.feed.sucrose": "Sucrose (%)",
        "input.feed.reducing_sugars": "Reducing sugars (%)",
        "input.feed.soluble_non_sugars": "Soluble non-sugars (%)",
        "input.feed.insoluble_solids": "Insoluble solids (%)",

        "input.evaporator.title": "Evaporator train",
        "input.evaporator.description": (
            "Number of effects, steam pressure and target concentration."
        ),
        "input.evaporator.number_of_effects": "Number of effects",
        "input.evaporator.steam_pressure": "Heating steam pressure (MPa abs)",
        "input.evaporator.target_solids": "Target soluble solids (%)",
        "input.evaporator.last_effect_pressure": "Last effect pressure (MPa abs)",

        "input.crystallizer.title": "Vacuum crystallization",
        "input.crystallizer.description": "Operating conditions of the crystallizer.",
        "input.crystallizer.temperature": "Crystallization temperature (°C)",
        "input.crystallizer.seed_flow": "Seed crystal flow (kg/h)",
        "input.crystallizer.pressure": "Crystallization pressure (MPa abs)",
        "input.crystallizer.evaporated_water": "Water evaporated in the crystallizer (kg/h)",

        "input.param.feed_flow_kg_h": "Feed flow rate",
        "input.param.feed_temperature_C": "Feed temperature",
        "input.param.water_fraction": "Water fraction",
        "input.param.sucrose_fraction": "Sucrose fraction",
        "input.param.reducing_sugars_fraction": "Reducing sugars fraction",
        "input.param.soluble_non_sugars_fraction": "Soluble non-sugars fraction",
        "input.param.insoluble_solids_fraction": "Insoluble solids fraction",
        "input.param.number_of_effects": "Number of effects",
        "input.param.target_soluble_solids_fraction": "Target soluble solids",
        "input.param.steam_pressure_MPa_abs": "Heating steam pressure",
        "input.param.last_effect_pressure_MPa_abs": "Last effect pressure",
        "input.param.crystallization_temperature_C": "Crystallization temperature",
        "input.param.crystallization_pressure_MPa_abs": "Crystallization pressure",
        "input.param.seed_crystals_kg_h": "Seed crystal flow",
        "input.param.crystallizer_evaporated_water_kg_h": "Water evaporated in the crystallizer",

        "input.validation.boolean": "{parameter}: a boolean value is not accepted.",
        "input.validation.numeric": "{parameter}: the value must be numeric.",
        "input.validation.finite": "{parameter}: the value must be finite.",
        "input.validation.fraction_range": (
            "{parameter}: the fraction must be between 0 and 1."
        ),
        "input.validation.composition_sum": (
            "The mass fractions must add up to 1 "
            "(currently {total}, i.e. {percent}%)."
        ),
        "input.validation.effects_integer": "The number of effects must be an integer.",
        "input.validation.effects_range": (
            "The number of effects must be between {minimum} and {maximum}."
        ),
        "input.validation.positive": "{parameter}: the value must be strictly positive.",
        "input.validation.nonnegative": "{parameter}: the value must be zero or positive.",
        "input.validation.absolute_zero": (
            "{parameter}: the temperature must be above absolute zero (−273.15 °C)."
        ),
        "input.validation.pressure_order": (
            "The last effect pressure must be lower "
            "than the heating steam pressure."
        ),
        "input.validation.collection_error": "Unable to read the entered values.",
        "input.validation.construction_error": (
            "The parameters could not be passed to the simulator."
        ),
        "input.validation.unexpected_error": (
            "An unexpected error occurred during validation."
        ),
                # --- Results ---
        "results.title": "Results",
        "results.scope": (
            "View, compare and export the results "
            "of your sugar process simulations."
        ),
        "results.refresh": "Refresh",
        "results.tab.summary": "Summary",
        "results.tab.profiles": "Profiles by effect",
        "results.tab.balances": "Balances",
        "results.tab.compare": "Compare",
        "results.tab.export": "Export",

        "results.not_available": "Not available",
        "results.not_applicable": "—",
        "results.unavailable": "Unavailable",
        "results.yes": "Yes",
        "results.no": "No",
        "results.data_available": "Data available",
        "results.unit.kb": "KB",

        "results.no_simulation": (
            "No simulation available. Run the base case from the Simulation page."
        ),
        "results.no_simulation_short": "No base case result available.",
        "results.metrics.steam_consumption": "Steam consumption",
        "results.metrics.steam_economy": "Steam economy",
        "results.metrics.evaporated_water": "Evaporated water",
        "results.metrics.syrup_brix": "Syrup Brix",
        "results.help.steam_consumption": "Heating steam consumed by the evaporator train.",
        "results.help.steam_economy": (
            "Mass of water evaporated per unit mass of steam consumed."
        ),
        "results.calculation_status": "Calculation status",
        "results.base_case": "Base case",
        "results.sensitivity": "Sensitivity",
        "results.optimization": "Optimization",
        "results.available": "Available",
        "results.not_performed": "Not performed",

        "results.remember_case": "Save this case for comparison",
        "results.case_name": "Case name",
        "results.case_name_placeholder": "Case name (e.g. 4 effects, 1.2 bar)",
        "results.remember": "Save",
        "results.enter_case_name": "Enter a name for this case.",
        "results.duplicate_case": "A case with this name already exists.",
        "results.case_saved": "Case \"{name}\" saved.",
        "notif.results.case_saved": "Case \"{name}\" saved for comparison.",

        "results.profiles_unavailable": (
            "Profiles by effect are not provided by the current simulation."
        ),
        "results.vapor_unavailable": "Steam flows by effect are not available.",
        "results.temperature_unavailable": "Temperatures by effect are not available.",
        "results.chart.vapor": "Steam",
        "results.chart.temperature": "Temperature",
        "results.chart.steam_by_effect": "Steam by effect",
        "results.chart.temperature_by_effect": "Temperature by effect",
        "results.chart.steam_comparison": "Steam consumption by case",
        "results.effect_table": "Table by effect",

        "results.no_detailed_data": "No detailed data available.",
        "results.no_tabular_data": "No tabular data to display.",
        "results.no_additional_indicators": "No additional indicators.",
        "results.invalid_result_structure": "The result structure cannot be used.",
        "results.section.feed": "Feed",
        "results.section.evaporation": "Evaporation",
        "results.section.crystallization": "Crystallization",
        "results.validation_status": "Model validation",
        "results.checks_total": "Checks",
        "results.checks_passed": "Passed",
        "results.checks_failed": "Failed",
        "results.validation_success": "All validation checks passed.",
        "results.validation_failure": "Some validation checks failed.",
        "results.validation_unknown": "The validation status is not provided.",
        "results.scientific_warnings": "Scientific warnings",

        "results.no_sensitivity": "No sensitivity analysis available.",
        "results.details_unavailable": "The result details are not available.",
        "results.sensitivity_table_title": "Sensitivity analysis results",
        "results.sensitivity_table_error": "The sensitivity table could not be displayed.",
        "results.additional_indicators": "Additional indicators",
        "results.no_sensitivity_table": "No detailed table is provided.",
        "results.no_optimization": "No optimization available.",
        "results.no_optimal_solution": "No optimal solution was found.",
        "results.better_solution_found": "An optimal solution was found.",
        "results.best_solution": "Best solution",
        "results.solution_parameters_unavailable": (
            "The solution parameters are not available."
        ),
        "results.optimization_indicators": "Optimization indicators",
        "results.no_additional_data": "No additional data.",

        "results.compare_need_two_cases": (
            "Save at least two cases from the Summary tab to compare them."
        ),
        "results.compare_select_cases": "Cases to compare",
        "results.compare_select_at_least_two": "Select at least two cases.",
        "results.compare_reference": "Reference case",
        "results.no_reference": "No reference",
        "results.compare.steam": "Steam consumption (kg/h)",
        "results.compare.steam_economy": "Steam economy",
        "results.compare.evaporated": "Evaporated water (kg/h)",
        "results.compare.syrup_brix": "Syrup Brix (°Bx)",
        "results.compare.efficiency": "Thermal efficiency (%)",
        "results.compare.heat_duty": "Heat duty (kW)",
        "results.clear_history": "Clear saved cases",

        "results.file_category": "Category",
        "results.category.all": "All results",
        "results.category.base_case": "Base case",
        "results.category.sensitivity": "Sensitivity",
        "results.category.optimization": "Optimization",
        "results.category.other": "Other",
        "results.file_type.report": "Report",
        "results.file_type.figure": "Figure",
        "results.file_type.table": "Table",
        "results.file_count.reports": "Reports",
        "results.file_count.figures": "Figures",
        "results.file_count.tables": "Tables",
        "results.files_directory_error": "The results folders are not accessible.",
        "results.no_files": "No generated file for this category.",
        "results.download_preview": "Download and preview",
        "results.select_file": "File",
        "results.selected_file_unavailable": "The selected file is no longer available.",
        "results.selected_file_inaccessible": "The selected file is not accessible.",
        "results.file_type_label": "Type",
        "results.file_format": "Format",
        "results.file_size": "Size",
        "results.download": "Download {name}",
        "results.preview_figure_error": "The figure could not be displayed.",
        "results.preview_report": "Report preview",
        "results.preview_report_error": "The report could not be read.",
        "results.preview_character_limit": "Preview limited to {count} characters.",
        "results.preview_table": "Table preview",
        "results.preview_row_limit": "Preview limited to the first 100 rows.",
        "results.preview_table_error": "The table could not be read.",
        "results.json_information": (
            "JSON files are not displayed: download the file to view it."
        ),
        "results.pdf_information": (
            "PDF preview is not available: download the file to view it."
        ),

        "results.table.parameter": "Parameter",
        "results.table.value": "Value",
        "results.table.element": "Item",
        "results.table.result": "Result",
        "results.table.effect": "Effect",
        "results.table.vapor": "Steam (kg/h)",
        "results.table.temperature": "Temperature (°C)",
        "results.table.type": "Type",
        "results.table.name": "Name",
        "results.table.format": "Format",
        "results.table.size": "Size (KB)",
        "results.table.modified": "Last modified",
        "results.table.indicator": "Indicator",

        "results.fields.feed_flow": "Feed flow rate",
        "results.fields.feed_temperature": "Feed temperature",
        "results.fields.feed_brix": "Feed Brix",
        "results.fields.target_syrup_brix": "Target syrup Brix",
        "results.fields.juice_purity": "Juice purity",
        "results.fields.number_of_effects": "Number of effects",
        "results.fields.live_steam_pressure": "Live steam pressure",
        "results.fields.steam_pressure": "Steam pressure",
        "results.fields.steam_consumption": "Steam consumption",
        "results.fields.evaporated_water": "Evaporated water",
        "results.fields.evaporation_rate": "Evaporation rate",
        "results.fields.syrup_flow": "Syrup flow rate",
        "results.fields.syrup_brix": "Syrup Brix",
        "results.fields.brix": "Brix",
        "results.fields.temperature": "Temperature",
        "results.fields.pressure": "Pressure",
        "results.fields.heat_duty": "Heat duty",
        "results.fields.energy_consumption": "Energy consumption",
        "results.fields.thermal_efficiency": "Thermal efficiency",
        "results.fields.efficiency": "Efficiency",
        "results.fields.total_simulations": "Total simulations",
        "results.fields.successful_simulations": "Successful simulations",
        "results.fields.failed_simulations": "Failed simulations",
        "results.fields.feasible_candidates": "Feasible candidates",
        "results.fields.best_objective_value": "Best objective value",
        "results.fields.objective_value": "Objective value",
        "results.fields.success_rate": "Success rate",
        "results.fields.total_checks": "Total checks",
        "results.fields.passed_checks": "Passed checks",
        "results.fields.failed_checks": "Failed checks",
        "results.fields.is_valid": "Valid result",
                # --- Analysis ---
        "analysis.title": "Process analysis",
        "analysis.scope": (
            "Sensitivity study and optimization of the energy "
            "performance of the sugar mill."
        ),
        "analysis.section.tools": "Analysis tools",
        "analysis.section.analyses": "Analyses",
        "analysis.sensitivity.title": "Sensitivity",
        "analysis.sensitivity.description": (
            "Study the influence of input parameters on the simulation results."
        ),
        "analysis.sensitivity.tags": "Input parameters · Simulation results",
        "analysis.sensitivity.tab": "Sensitivity analysis",
        "analysis.optimization.title": "Optimization",
        "analysis.optimization.description": (
            "Search for the operating conditions that meet the defined objectives."
        ),
        "analysis.optimization.tags": "Operating conditions · Objectives",
        "analysis.optimization.tab": "Optimization",
        "analysis.sensitivity.name": "Sensitivity analysis",
        "analysis.optimization.name": "Process optimization",
        "analysis.error.module_not_found": "The module {module} could not be found.",
        "analysis.error.check_file": (
            "Check that the corresponding file exists in the gui/ folder."
        ),
        "analysis.error.import_failed": "The module {module} could not be loaded.",
        "analysis.error.no_render_function": (
            "No recognized render function in {module}."
        ),
        "analysis.error.render_function_hint": (
            "The module must expose a public render function, for example "
            "render_sensitivity_page() or render_optimization_page()."
        ),
        "analysis.error.runtime": "An error occurred in: {name}.",
                # --- Help ---
        "help.title": "Help center",
        "help.scope": "Documentation, support and scientific information.",
        "help.tab.start": "Getting started",
        "help.tab.faq": "FAQ",
        "help.tab.glossary": "Glossary",
        "help.tab.docs": "Documentation",
        "help.tab.developers": "Developers",
        "help.tab.report": "Report a problem",

        "help.guide.title": "Getting started",
        "help.guide.intro": (
            "Follow these steps to run your first simulation with BRIXIA."
        ),
        "help.guide.step1.title": "Open the simulation.",
        "help.guide.step1.text": "Choose the {simulation} page in the side menu.",
        "help.guide.step2.title": "Set up the feed.",
        "help.guide.step2.text": (
            "Enter the flow rate, temperature and composition of the juice."
        ),
        "help.guide.step3.title": "Set up the evaporation.",
        "help.guide.step3.text": (
            "Define the number of effects, the pressures and the target concentration."
        ),
        "help.guide.step4.title": "Set up the crystallization.",
        "help.guide.step4.text": (
            "Enter the parameters available in the form."
        ),
        "help.guide.step5.title": "Run the calculation.",
        "help.guide.step5.text": (
            "Correct any reported errors, then submit."
        ),
        "help.guide.step6.title": "Review the results.",
        "help.guide.step6.text": (
            "The {summary}, {flowsheet} and {validation} tabs present the balances, "
            "the process flowsheet and the checks."
        ),
        "help.guide.step7.title": "Keep a record.",
        "help.guide.step7.text": (
            "In the {documents} tab, generate the scientific report and the figures; "
            "the {results} page then lets you find and download them."
        ),
        "help.guide.open_simulation": "Open the simulation",
        "help.guide.navigation_unavailable": (
            "Automatic navigation is not available. Use the side menu."
        ),

        "help.faq.title": "Frequently asked questions",
        "help.faq.search_label": "Search the FAQ",
        "help.faq.search_placeholder": "Example: Brix, language, failure…",
        "help.faq.none": "No question matches this search.",
        "help.faq.purpose.q": "What is BRIXIA for?",
        "help.faq.purpose.a": (
            "BRIXIA is an interface for simulating and analyzing a sugar process "
            "that includes multiple-effect evaporation and vacuum crystallization "
            "of sucrose."
        ),
        "help.faq.calculations.q": "Are the calculations performed in the interface?",
        "help.faq.calculations.a": (
            "No. The scientific calculations are performed by the "
            "SUGAR_PROCESS_SIMULATOR engine. BRIXIA handles data entry, parameter "
            "transmission and the presentation of results."
        ),
        "help.faq.brix.q": "What does Brix mean?",
        "help.faq.brix.a": (
            "The Brix degree is the equivalent sucrose mass concentration of an "
            "aqueous solution. In real juices, other soluble matter affects how "
            "this measurement should be interpreted."
        ),
        "help.faq.failure.q": "Why can a simulation fail?",
        "help.faq.failure.a": (
            "A simulation can fail because of invalid parameters, an incompatible "
            "configuration, a convergence problem or an unavailable scientific engine."
        ),
        "help.faq.results_vs_analysis.q": (
            "What is the difference between Results and Analysis?"
        ),
        "help.faq.results_vs_analysis.a": (
            "The Results page presents the outputs of a simulation. The Analysis "
            "page lets you study the influence of parameters (sensitivity) and "
            "optimization possibilities."
        ),
        "help.faq.persistence.q": "Are my results kept after I close the application?",
        "help.faq.persistence.a": (
            "No. Results and history are kept only during the Streamlit session: "
            "they are lost when the browser is closed or the application restarts. "
            "Generate the scientific report and the figures, then download them, "
            "to keep a lasting record."
        ),
        "help.faq.settings.q": "How do I change the language or the unit system?",
        "help.faq.settings.a": (
            "Open the Settings page: there you choose the interface language "
            "(French or English) and the unit system, and manage notifications. "
            "These preferences are kept during the session."
        ),
        "help.faq.effects.q": "Can I change the number of effects?",
        "help.faq.effects.a": (
            "The number of effects is set in the process parameters, within the "
            "limits allowed by the scientific engine."
        ),

        "help.glossary.title": "Scientific glossary",
        "help.glossary.search_label": "Search for a term",
        "help.glossary.search_placeholder": "Example: supersaturation",
        "help.glossary.none": "No term matches this search.",
        "help.glossary.energy_balance.term": "Energy balance",
        "help.glossary.energy_balance.definition": (
            "Energy conservation relation accounting for incoming flows, outgoing "
            "flows and any losses."
        ),
        "help.glossary.mass_balance.term": "Mass balance",
        "help.glossary.mass_balance.definition": (
            "Conservation relation for matter between inputs, outputs and any "
            "accumulation."
        ),
        "help.glossary.brix.term": "Brix (°Bx)",
        "help.glossary.brix.definition": (
            "Indicator of the mass concentration of soluble matter, expressed as "
            "sucrose equivalent for a reference solution."
        ),
        "help.glossary.heat_duty.term": "Heat duty",
        "help.glossary.heat_duty.definition": (
            "Thermal power required or transferred during an operation."
        ),
        "help.glossary.convergence.term": "Convergence",
        "help.glossary.convergence.definition": (
            "Situation in which the numerical method reaches a stable solution "
            "that meets the set tolerance criteria."
        ),
        "help.glossary.crystallization.term": "Crystallization",
        "help.glossary.crystallization.definition": (
            "Operation in which crystals form from a supersaturated solution."
        ),
        "help.glossary.steam_economy.term": "Steam economy",
        "help.glossary.steam_economy.definition": (
            "Ratio between the amount of water evaporated and the amount of live "
            "steam consumed, according to the calculation convention used."
        ),
        "help.glossary.bpe.term": "BPE",
        "help.glossary.bpe.definition": (
            "Boiling point elevation: the increase in the boiling temperature of a "
            "solution compared with that of the pure solvent at the same pressure."
        ),
        "help.glossary.multiple_effects.term": "Multiple effects",
        "help.glossary.multiple_effects.definition": (
            "Arrangement of several evaporators in thermal series, in which the "
            "vapor produced in one effect can heat the next."
        ),
        "help.glossary.mother_liquor.term": "Mother liquor",
        "help.glossary.mother_liquor.definition": (
            "Liquid phase remaining after the crystals formed during crystallization "
            "are separated."
        ),
        "help.glossary.purity.term": "Purity",
        "help.glossary.purity.definition": (
            "Share of sucrose in the dry matter of a juice or syrup, expressed as "
            "a percentage."
        ),
        "help.glossary.supersaturation.term": "Supersaturation",
        "help.glossary.supersaturation.definition": (
            "State in which the solute concentration exceeds the equilibrium "
            "saturation concentration under the conditions considered."
        ),

        "help.docs.title": "Model assumptions and limits",
        "help.docs.evaporation.title": "Evaporation modeling",
        "help.docs.evaporation.text": (
            "The behavior of the sugar solution and its thermodynamic properties "
            "depend on the models and correlations implemented in the scientific "
            "engine."
        ),
        "help.docs.crystallization.title": "Crystallization modeling",
        "help.docs.crystallization.text": (
            "Results depend on the assumptions made for solid-liquid equilibrium, "
            "sucrose solubility and any crystallization kinetics."
        ),
        "help.docs.limits.title": "Limits of interpretation",
        "help.docs.limits.text": (
            "Results are conditioned by the assumptions, physical properties, input "
            "data and numerical methods of the engine. They must be interpreted "
            "within this framework and compared with available experimental data."
        ),
        "help.docs.references": "References",

        "help.developers.title": "Contact the developers",
        "help.developers.none": "Developer contact details are not configured yet.",
        "help.developers.default_name": "Developer {number}",
        "help.developers.default_role": "BRIXIA developer",
        "help.developers.email": "E-mail",
        "help.developers.send_email": "Send an e-mail",
        "help.developers.email_missing": "E-mail address to be added.",
        "help.developers.linkedin": "LinkedIn profile",
        "help.developers.linkedin_missing": "LinkedIn profile to be added.",

        "help.report.title": "Report a problem",
        "help.report.intro": "Describe the problem you encountered to help diagnose it.",
        "help.report.category": "Problem category",
        "help.report.category.simulation": "Simulation error",
        "help.report.category.display": "Display problem",
        "help.report.category.parameters": "Parameter problem",
        "help.report.category.export": "Export problem",
        "help.report.category.other": "Other",
        "help.report.page": "Page concerned",
        "help.report.page_other": "Other",
        "help.report.description": "Problem description",
        "help.report.description_placeholder": (
            "Describe the steps to reproduce the problem, the error message "
            "and the behavior observed…"
        ),
        "help.report.include_diagnostics": (
            "Attach technical information (version, language, simulation status)"
        ),
        "help.report.submit": "Prepare the report",
        "help.report.empty": "Please describe the problem before continuing.",
        "help.report.prepared": "Your report has been prepared.",
        "help.report.content": "Report content",
        "help.report.download": "Download the report (.txt)",
        "help.report.no_recipient": (
            "No developer e-mail address is configured yet. "
            "Download or copy the report to send it."
        ),
        "help.report.open_mail": "Open the mail application",
        "help.report.truncated": (
            "The message is shortened in the e-mail: attach the downloaded file "
            "to send the complete report."
        ),
        "notif.help.report_prepared": "Problem report prepared.",
                "simulation.documents.download_report": "Download the report (PDF)",
        "simulation.report.pdf_title": "Base case report",
        "help.report.download": "Download the report (PDF)",
    },
}



def current_language_code() -> str:
    """Code de la langue active ('fr' ou 'en')."""
    label = st.session_state.get("selected_language", "Français")
    return LANGUAGE_CODES.get(label, DEFAULT_CODE)



def t(key: str, **kwargs) -> str:
    """
    Retourne le texte traduit dans la langue active.


    Repli : français, puis la clé elle-même.
    Les paramètres nommés remplissent les champs {nom} du texte.
    """
    code = current_language_code()


    text = TRANSLATIONS.get(code, {}).get(key)
    if text is None:
        text = TRANSLATIONS[DEFAULT_CODE].get(key, key)


    if kwargs:
        try:
            return text.format(**kwargs)
        except (KeyError, IndexError, ValueError):
            return text


    return text