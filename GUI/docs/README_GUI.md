# Documentation technique — BRIXIA (SUGAR_PROCESS_GUI)

**Version :** 1.0.0
**Interface :** Streamlit
**Langage :** Python
**Langues de l'interface :** Français, English

---

## Sommaire

1. [Introduction](#1-introduction)
2. [Environnement logiciel](#2-environnement-logiciel)
3. [Organisation des modules](#3-organisation-des-modules)
4. [Communication avec le moteur scientifique](#4-communication-avec-le-moteur-scientifique)
5. [Paramètres d'entrée](#5-paramètres-dentrée)
6. [Validation des entrées](#6-validation-des-entrées)
7. [Fonctionnement des pages](#7-fonctionnement-des-pages)
8. [Sorties et interprétation](#8-sorties-et-interprétation)
9. [Rapports et fichiers exportés](#9-rapports-et-fichiers-exportés)
10. [Lancement et exploitation](#10-lancement-et-exploitation)
11. [Scénario de démonstration](#11-scénario-de-démonstration)
12. [Captures d'écran](#12-captures-décran)
13. [Limites et précautions](#13-limites-et-précautions)

---

## 1. Introduction

BRIXIA est l'interface utilisateur du projet SUGAR PROCESS. Elle pilote le
moteur scientifique **SUGAR_PROCESS_SIMULATOR** sans reproduire les
équations physiques et thermodynamiques dans le code graphique.

L'interface assure quatre fonctions :

1. Collecte et validation des paramètres opératoires.
2. Transmission des paramètres au moteur scientifique.
3. Exécution des simulations et des analyses.
4. Présentation et exportation des résultats.

---

## 2. Environnement logiciel

### 2.1. Technologies

| Outil | Fonction |
|---|---|
| Python 3.11 ou compatible | Développement |
| Streamlit | Interface utilisateur |
| NumPy | Calcul numérique |
| Pandas | Traitement des données |
| SciPy | Calcul scientifique, optimisation, centrage du logo |
| Plotly | Visualisation interactive |
| Matplotlib | Graphiques scientifiques |
| IAPWS | Propriétés de l'eau et de la vapeur |
| Pillow | Traitement des images (logo, icônes) |
| OpenPyXL | Fichiers Excel |
| ReportLab | Génération des PDF (rapport, signalement) |

### 2.2. Dépendances

Les dépendances sont déclarées dans `requirements.txt` :

```powershell
python -m pip install -r requirements.txt
```

Le moteur scientifique a ses propres dépendances, déclarées dans son
`requirements.txt` :

```powershell
python -m pip install -r ..\SUGAR_PROCESS_SIMULATOR\requirements.txt
```

La police IBM Plex Sans est chargée depuis Google Fonts. Hors ligne,
l'interface utilise une police système de repli.

---

## 3. Organisation des modules

### 3.1. Point d'entrée : `app.py`

- Configuration de Streamlit (titre, icône, mise en page).
- Chargement et validation de `config.py`.
- Initialisation de la session et du thème.
- Construction de la navigation (six pages, URL propres) et de la barre
  latérale (logo, ovale d'icônes, contacts, version).
- Chargement des modules de pages par leur fonction `main()`.

### 3.2. `core/`

`simulator_connector.py` est l'unique interface entre l'interface et le
moteur scientifique. Il permet de :

- Vérifier la disponibilité du simulateur.
- Récupérer le scénario de référence.
- Construire les objets d'entrée.
- Lancer la simulation de référence.
- Lancer les analyses de sensibilité et l'optimisation.
- Générer les rapports et graphiques.

### 3.3. `gui/`

| Fichier | Fonction |
|---|---|
| `navigation.py` | Enregistrement des pages et changement de page. |
| `theme_manager.py` | Thème actif, couleurs et CSS global. |
| `components.py` | Composants graphiques réutilisables. |
| `input_forms.py` | Formulaires de saisie. |
| `home_page.py` | Page Accueil. |
| `simulation_page.py` | Page Simulation. |
| `analysis_page.py` | Page Analyse : regroupe les deux modules suivants. |
| `sensitivity_page.py` | Volet Sensibilité, chargé par `analysis_page.py`. |
| `optimization_page.py` | Volet Optimisation, chargé par `analysis_page.py`. |
| `results_page.py` | Page Résultats. |
| `settings_page.py` | Page Paramètres. |
| `help_page.py` | Page Aide. |

`sensitivity_page.py` et `optimization_page.py` ne sont pas des pages de
navigation : `analysis_page.py` les charge par leurs fonctions
`render_sensitivity_page` et `render_optimization_page`.

### 3.4. `utils/`

| Fichier | Fonction |
|---|---|
| `validators.py` | Validation des paramètres. |
| `helpers.py` | Fonctions utilitaires, conversions et tableaux. |
| `i18n.py` | Textes de l'interface en Français et en English. |
| `pdf_export.py` | Génération des PDF avec ReportLab. |

### 3.5. Autres fichiers

| Fichier | Fonction |
|---|---|
| `config.py` | Configuration de l'interface (nom, version, pages, chemin du simulateur, thèmes). |
| `demo.py` | Script de démonstration en ligne de commande (hors interface). |
| `assets/` | Logo et icônes de navigation. |

### 3.6. Traduction

Tous les textes passent par `t(clé)` dans `utils/i18n.py`. Le français est la
langue de repli ; si une clé manque dans les deux langues, la clé elle-même
est affichée. La langue se choisit dans la page Paramètres et est conservée
dans `st.session_state["selected_language"]`.

---

## 4. Communication avec le moteur scientifique

L'architecture repose sur deux projets indépendants :

```text
Python/
│
├── SUGAR_PROCESS_SIMULATOR/
│   ├── models/
│   ├── solver/
│   ├── scenarios/
│   ├── validation/
│   └── results/
│
└── SUGAR_PROCESS_GUI/
    ├── app.py
    ├── core/
    ├── gui/
    └── utils/
```

Le connecteur ajoute le chemin du moteur scientifique au chemin de
recherche des modules Python, puis appelle directement les fonctions de
simulation depuis leurs modules.

Le moteur reste responsable des calculs, des bilans et des contrôles
numériques.

---

## 5. Paramètres d'entrée

### 5.1. Alimentation

| Paramètre | Unité | Plage prévue |
|---|---|---|
| Débit d'alimentation | kg/h | 1 à 1 000 000 |
| Température d'alimentation | °C | -273,14 à 200 |
| Fraction d'eau | fraction | 0 à 1 |
| Fraction de saccharose | fraction | 0 à 1 |
| Fraction de sucres réducteurs | fraction | 0 à 1 |
| Fraction de non-sucres solubles | fraction | 0 à 1 |
| Fraction de matières insolubles | fraction | 0 à 1 |

La somme des fractions massiques doit être égale à 1.

### 5.2. Évaporation

| Paramètre | Unité | Plage prévue |
|---|---|---|
| Nombre d'effets | - | 1 à 20 |
| Concentration cible | % (fraction dans le moteur) | 0 à 100, bornes exclues |
| Pression vapeur vive | MPa abs. | 0,001 à 10 |
| Pression dernier effet | MPa abs. | 0,001 à 5 |

La pression du dernier effet doit être inférieure à la pression de vapeur
vive.

### 5.3. Cristallisation

| Paramètre | Unité | Plage prévue |
|---|---|---|
| Température de cristallisation | °C | -273,14 à 200 |
| Pression de cristallisation | MPa abs. | 0,001 à 5 |
| Débit de semences | kg/h | 0 à 100 000 |
| Eau évaporée au cristalliseur | kg/h | 0 à 1 000 000 |

Les contraintes physiques et les validations du moteur scientifique restent
prioritaires sur les plages de l'interface.

### 5.4. Systèmes d'unités

La page Paramètres propose le système international (SI) et un système
industriel (`selected_unit_system` : `"SI"` ou `"INDUSTRIAL"`). Le choix
modifie l'affichage et la saisie ; les calculs restent effectués dans les
unités internes du simulateur.

---

## 6. Validation des entrées

La validation est faite avant la construction de l'objet de simulation, par
`utils/validators.py`, appelée depuis `gui/input_forms.py`. Elle contrôle :

- La présence des valeurs numériques.
- La validité des débits.
- Les températures et les pressions.
- La composition massique (somme égale à 1).
- Le nombre d'effets (entier positif).
- La concentration cible.
- Les débits associés à la cristallisation.

Les valeurs non finies, les compositions incohérentes et les paramètres hors
limites sont rejetés avec un message d'erreur.

---

## 7. Fonctionnement des pages

La navigation se fait par l'ovale d'icônes de la barre latérale. Ordre de
haut en bas : Accueil, Simulation, Analyse, Résultats ; puis Paramètres et
Aide en bas.

### 7.1. Accueil

Tableau de bord : état de connexion au simulateur, version, état des
modules, accès rapides vers les autres pages.

### 7.2. Simulation

1. Chargement des valeurs de référence.
2. Modification éventuelle des paramètres.
3. Validation des entrées.
4. Construction de l'objet `BaseCaseInputs`.
5. Appel de `run_base_case()`.
6. Récupération des résultats.
7. Affichage des indicateurs.
8. Génération des rapports (dont le PDF) et des graphiques.

### 7.3. Analyse

La page Analyse regroupe deux volets.

**Analyse de sensibilité.** L'utilisateur définit les valeurs à explorer
pour les paramètres sélectionnés ; le connecteur appelle `run_sensitivity()`.
Les résultats sont présentés en tableaux et en graphiques. Les simulations
réussies et échouées sont conservées.

**Optimisation.** L'utilisateur choisit un objectif (maximiser la
récupération du saccharose, ou minimiser la demande thermique estimée) ; le
connecteur appelle `run_optimization()`. Les candidats sont évalués selon les
paramètres, les contraintes et les critères de faisabilité du moteur.

### 7.4. Résultats

Consultation des données produites par les différents modules : simulation de
référence, sensibilité, optimisation, rapports, tableaux et graphiques.
Export du rapport en PDF.

### 7.5. Paramètres

Langue, système d'unités, notifications, thème, réglages d'affichage et de
calcul, réinitialisation des résultats de la session.

### 7.6. Aide

Guide d'utilisation, interprétation des sorties, signalement d'un problème
sous forme de PDF.

---

## 8. Sorties et interprétation

### 8.1. Simulation de référence

- Débit de sirop.
- Débit d'eau évaporée.
- Concentration obtenue.
- Puissance thermique estimée (kW).
- Production de cristaux.
- Récupération du saccharose.
- Indicateurs de fermeture des bilans.

### 8.2. Analyse de sensibilité

Une variation importante d'un indicateur en réponse à un paramètre traduit
une sensibilité plus élevée à cette variable.

### 8.3. Optimisation

Le meilleur candidat est sélectionné suivant la fonction objectif et les
contraintes. Il faut distinguer une solution optimale du modèle d'une
condition optimale industriellement validée.

### 8.4. Contrôles de cohérence

Résidu massique = Entrées − Sorties − Accumulation. Un bilan est fermé
lorsque son résidu respecte la tolérance numérique définie dans le
simulateur. Les indicateurs de validation doivent être examinés avant toute
interprétation.

### 8.5. Statuts

| Statut | Signification |
|---|---|
| Non exécutée | Aucun calcul lancé pour ce module. |
| En cours | Calcul en cours. |
| Terminée / Convergée | Le calcul a abouti. |
| Avertissement | Le calcul a abouti, mais un critère de validation est à examiner. |
| Erreur / Échec | Le calcul n'a pas abouti ; consulter le message d'erreur. |

---

## 9. Rapports et fichiers exportés

Les résultats du moteur sont enregistrés dans :

```text
SUGAR_PROCESS_SIMULATOR/
└── results/
    ├── figures/
    ├── tables/
    └── reports/
```

Formats utilisés :

- PNG pour les graphiques.
- CSV pour les tableaux.
- TXT et JSON pour les rapports et les données structurées.
- PDF pour le rapport de simulation et le signalement, générés par
  l'interface (`utils/pdf_export.py`).

---

## 10. Lancement et exploitation

Depuis le dossier de l'interface :

```powershell
python -m streamlit run app.py
```

Vérification de la syntaxe de tous les fichiers :

```powershell
python -m compileall .
```

Vérification du connecteur :

```powershell
python -c "from core.simulator_connector import check_simulator_available; print(check_simulator_available())"
```

Exécution du scénario en ligne de commande :

```powershell
python demo.py
```

---

## 11. Scénario de démonstration

Le scénario de référence est défini dans
`SUGAR_PROCESS_SIMULATOR/scenarios/base_case.py`.

| Paramètre | Valeur |
|---|---:|
| Débit d'alimentation | 10 000 kg/h |
| Température d'alimentation | 80 °C |
| Fraction d'eau | 0,30 |
| Fraction de saccharose | 0,60 |
| Fraction de sucres réducteurs | 0,02 |
| Fraction de non-sucres solubles | 0,08 |
| Fraction de matières insolubles | 0 (somme des fractions = 1,00) |
| Nombre d'effets | 4 |
| Concentration cible | 0,80 (soit 80 %) |
| Pression vapeur vive | 0,35 MPa abs. |
| Pression dernier effet | 0,020 MPa abs. |
| Température de cristallisation | 60 °C |
| Pression de cristallisation | 0,020 MPa abs. |
| Débit de semences | 50 kg/h |
| Eau évaporée au cristalliseur | 0 kg/h |

### Procédure

1. Lancer l'application.
2. Dans Paramètres : langue Français, système d'unités SI.
3. Ouvrir Simulation et conserver les valeurs initiales.
4. Exécuter le calcul.
5. Examiner les bilans et les indicateurs dans Résultats.
6. Générer le rapport (PDF) et les graphiques.
7. Ouvrir Analyse et lancer la sensibilité, puis l'optimisation.

### Résultats attendus

| Indicateur | Valeur | Unité |
|---|---|---|
| Résidu massique global | _à renseigner après exécution_ | kg/h |
| Débit d'eau évaporée | _à renseigner après exécution_ | kg/h |
| Débit de sirop | _à renseigner après exécution_ | kg/h |
| Puissance thermique estimée | _à renseigner après exécution_ | kW |
| Masse de cristaux produite | _à renseigner après exécution_ | kg/h |
| Taux de récupération du saccharose | _à renseigner après exécution_ | % |

Les résultats doivent être conservés avec les paramètres utilisés, la
version de Python et les versions des bibliothèques (`pip freeze`), afin de
garantir la reproductibilité.

---

## 12. Captures d'écran

Les captures proviennent d'une exécution réelle de l'application avec le
scénario de démonstration, et sont placées dans `docs/_static/` :

| Page | Fichier |
|---|---|
| Accueil | `accueil.png` |
| Simulation | `simulation.png` |
| Analyse | `analyse.png` |
| Résultats | `resultats.png` |
| Paramètres | `parametres.png` |
| Aide | `aide.png` |

---

## 13. Limites et précautions

- Les résultats sont conditionnés par les hypothèses du modèle scientifique.
- La demande thermique estimée ne doit pas être considérée comme une
  consommation industrielle mesurée.
- Les résultats d'optimisation dépendent de l'espace de recherche, des
  contraintes et des modèles employés.
- Une validation avec des données expérimentales ou des références
  industrielles est nécessaire avant toute utilisation décisionnelle.

---

**BRIXIA — Documentation technique de l'interface**