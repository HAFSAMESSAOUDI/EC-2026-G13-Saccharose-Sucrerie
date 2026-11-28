# Groupe 13 — Évaporation et Cristallisation 2026

**Performance énergétique d’une sucrerie : évaporation à multiples effets et cristallisation sous vide du saccharose.**

**Étudiants :** TRAORÉ Bamoryba Habasse ; TANKOANO Y. Annick Axelle  
**Encadrement et propriétaire :** [HAFSAMESSAOUDI](https://github.com/HAFSAMESSAOUDI)

> Structure initiale à compléter par les étudiants. Aucun résultat scientifique ni application fonctionnelle n'est fourni par ce modèle.

[Documentation Sphinx](https://HAFSAMESSAOUDI.github.io/EC-2026-G13-Saccharose-Sucrerie/) · [Catalogue du module](https://github.com/HAFSAMESSAOUDI/Evaporation-Cristallisation-2026)

Le lien de documentation devient accessible après activation de GitHub Pages et réussite du premier déploiement.

## Objectif

Étudier le procédé attribué, établir les bilans de matière et d'énergie, justifier les modèles thermodynamiques et comparer les simulations DWSIM et Python. Développer une interface graphique et analyser les possibilités d'optimisation.

## Organisation

| Dossier | Contenu attendu |
| --- | --- |
| `DWSIM/` | Flowsheet natif, données d'entrée et version DWSIM |
| `Python/` | Modèles, calculs, dépendances et instructions d'exécution |
| `GUI/` | Sources de l'interface et guide de lancement |
| `Resultats/` | Données CSV, graphiques, scénarios et comparaison |
| `docs/` | Documentation scientifique Sphinx en français |
| `Presentation/` | Présentation finale : 15 diapositives maximum |

## Installation et utilisation

**DWSIM :** installer la version précisée dans `DWSIM/README.md`, puis ouvrir le fichier de simulation qui y sera indiqué. Documenter les composants, le modèle thermodynamique, les unités et la convergence.

**Python et GUI :** les commandes exactes, les versions et les dépendances seront ajoutées par le groupe dans `Python/README.md` et `GUI/README.md`. Choix possibles pour la GUI : Streamlit, Dash ou PySide ; le choix doit être justifié et les sources doivent être déposées.

**Application en ligne :** non déployée initialement. Ajouter son URL si le groupe choisit un hébergement compatible. GitHub Pages héberge la documentation statique ; une GUI nécessitant un serveur Python doit être lancée localement ou hébergée séparément.

## Documentation Sphinx

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r docs/requirements.txt
.\.venv\Scripts\python -m sphinx -n -W --keep-going -b html docs docs/_build/html
```

Ouvrir `docs/_build/html/index.html`. Les textes Sphinx remplacent le rapport PDF traditionnel. Ils doivent intégrer équations, figures, sources, paramètres et résultats permettant de reproduire le travail.

## Dépôt et validation

Suivre [CONTRIBUTING.md](CONTRIBUTING.md) : branche de travail, commits explicites, Pull Request, contrôle Sphinx puis revue de l'enseignante. La fusion dans `main` déclenche la publication automatique.
