Résultats et comparaison DWSIM/Python
=====================================

Puissances
----------

.. list-table::
   :header-rows: 1

   * - Poste
     - Puissance (kW)
   * - Préchauffage initial
     - 107,67
   * - Effet 1
     - 1 069,82
   * - Effet 2
     - 167,74
   * - Effet 3
     - 294,55
   * - Récupération (65,00 + 68,30)
     - −133,30
   * - Cristallisation sous vide
     - 222,73
   * - **Total déclaré**
     - **1 700,63**
   * - Somme arithmétique
     - 1 729,21

L'écart de 28,58 kW entre le total déclaré et la somme arithmétique reste à expliquer
(convention de signe du vessel ou prise en compte du préchauffage).

Indicateurs
-----------

.. _coherence-bilan:

Cible : sirop à 60 % m/m
^^^^^^^^^^^^^^^^^^^^^^^^

.. list-table::
   :header-rows: 1

   * - Grandeur
     - Valeur
   * - Saccharose alimenté
     - 1 403 kg/h
   * - Sirop à 60 %
     - 2 338,33 kg/h
   * - **Eau évaporée requise**
     - **7 661,67 kg/h**
   * - Puissance de changement de phase
     - 4 895 kW
   * - CES minimale
     - 0,639 kWh/kg d'eau
   * - Énergie par tonne de jus
     - 489,5 kWh/t

Simulation DWSIM actuelle
^^^^^^^^^^^^^^^^^^^^^^^^^

.. list-table::
   :header-rows: 1

   * - Grandeur
     - Valeur
   * - Eau évaporée
     - 2 071,71 kg/h (27 % de la cible)
   * - Vapeur vive
     - 1 926,80 kg/h
   * - EV, CSV, CES, EE
     - 1,075 ; 0,930 ; 0,821 kWh/kg ; 77,8 %
   * - Concentration du sirop obtenue
     - 17,7 % m/m

La simulation n'évapore que 27 % de l'eau nécessaire. Pour atteindre 60 %, la puissance
d'évaporation doit être multipliée par environ 3,7 (7 661,67 / 2 071,71).

Comparaison Python / DWSIM
--------------------------

Le modèle Python reprend les débits DWSIM : les indicateurs sont identiques par
construction. Une comparaison indépendante exigerait un bilan thermique propre au modèle
Python.
