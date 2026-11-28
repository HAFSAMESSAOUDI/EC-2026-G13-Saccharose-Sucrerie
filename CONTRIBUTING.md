# Contribuer au projet

1. Créer une branche courte : `groupeXX/bilan-matiere`, par exemple.
2. Déposer les fichiers sources, puis décrire chaque changement dans un commit clair.
3. Actualiser les pages Sphinx, leurs figures et leurs tableaux.
4. Ouvrir une Pull Request vers `main` et demander la revue de HAFSAMESSAOUDI.
5. Corriger les observations et attendre le contrôle `docs-build` et l'approbation de l'enseignante.
6. Après fusion dans `main`, GitHub Actions reconstruit et publie la documentation.

Chaque membre utilise son propre compte GitHub. Le nombre de commits seul ne mesure pas la contribution scientifique : préciser aussi les tâches effectuées dans les Issues et les Pull Requests.

Conserver les paramètres, versions logicielles, données d'entrée et scripts de calcul. Les fichiers de résultats doivent pouvoir être reliés à un scénario et à une version du modèle.

Les autres groupes peuvent lire le dépôt et proposer des Pull Requests depuis leurs forks ; ils ne reçoivent pas d'accès direct en écriture.

## Construire la documentation localement

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r docs/requirements.txt
.\.venv\Scripts\python -m sphinx -n -W --keep-going -b html docs docs/_build/html
```

Ouvrir ensuite `docs/_build/html/index.html`.

## Conservation

À la fin du module, l'enseignante vérifie le dépôt, conserve une version finale et crée un tag `v1.0-promotion-2026`. Elle peut retirer les accès des étudiants puis archiver le dépôt. Ces opérations de clôture restent manuelles.

## Réutilisation

Les sources sont consultables publiquement. Une licence de réutilisation du code et une licence pour les textes/figures pourront être ajoutées après choix de l'enseignante et accord des auteurs ; aucune licence n'est imposée par ce modèle.
