Étapes de production et PFD
===========================

Flowsheet réalisé
-----------------

.. figure:: _static/flowsheet_dwsim.jpg
   :alt: Flowsheet DWSIM
   :width: 100%

   Flowsheet DWSIM du procédé (trois effets, récupération de chaleur et vessel sous vide).

Description des étapes
----------------------

.. list-table::
   :header-rows: 1
   :widths: 18 40 18

   * - Équipement
     - Rôle
     - Énergie (kW)
   * - Heater_1
     - Préchauffage du jus d'entrée
     - 107,67
   * - Effet_1
     - Première évaporation, séparation gaz-liquide
     - 1 069,82
   * - Cooler_1
     - Condensation de la buée 1, chaleur récupérée
     - 65,00
   * - Heater_2
     - Réchauffage du sirop 1 avant l'effet 2
     - (récupération)
   * - Effet_2
     - Deuxième évaporation
     - 167,74
   * - Cooler_2
     - Condensation de la buée 2, chaleur récupérée
     - 68,30
   * - Chauffe_3
     - Réchauffage du sirop 2 avant l'effet 3
     - (récupération)
   * - Effet_3
     - Troisième évaporation
     - 294,55
   * - VALVE-1
     - Détente du sirop 3
     - —
   * - Vessel
     - Cristallisation sous vide
     - −222,73

Le jus est préchauffé, concentré successivement dans trois effets, détendu par une vanne,
puis envoyé dans un vessel sous vide produisant une vapeur et le sirop final. La chaleur
des buées de l'effet 1 et de l'effet 2 est récupérée par deux échangeurs, pour un total de
133,30 kW.

Principe de la récupération
---------------------------

Contrairement à un montage classique où la vapeur secondaire chauffe directement l'effet
suivant, la récupération est ici réalisée par des échangeurs indépendants (``Cooler`` vers
``Heater``). Cela limite le gain d'économie de vapeur (voir chapitre 7).
