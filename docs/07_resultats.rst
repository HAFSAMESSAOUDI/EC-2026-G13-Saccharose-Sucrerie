Résultats et comparaison DWSIM/Python
=====================================

Comparer les modèles sur des scénarios identiques. Définir les indicateurs :
rendement, pureté, consommation énergétique, récupération d'eau, productivité
ou granulométrie selon le sujet.

Le fichier CSV fourni contient uniquement les en-têtes, sans valeurs inventées :

.. literalinclude:: ../Resultats/comparaison.csv
   :language: text

Après ajout des résultats, remplacer cet extrait par un tableau avec cette syntaxe :

.. code-block:: rst

   .. csv-table:: Comparaison des scénarios
      :file: ../Resultats/comparaison.csv
      :header-rows: 1

Ajouter les graphiques, les valeurs numériques avec unités et les scripts associés.
Quantifier les écarts et discuter leurs causes : hypothèses, propriétés, solveurs,
convergence et données d'entrée. Ne pas utiliser le seul accord entre deux modèles
comme preuve de validation physique.
