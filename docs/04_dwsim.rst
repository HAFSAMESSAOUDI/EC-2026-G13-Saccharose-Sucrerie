Simulation du procédé avec DWSIM
================================

Composés et alimentation
------------------------

Cinq composés sont définis : eau, saccharose, glucose, acide et sulfate de potassium.
Le courant ``Jus_entrée`` est de 10 000 kg/h à 95 °C (voir chapitre 3 pour les fractions).

Équipements utilisés
--------------------

- 2 heaters principaux (``Heater_1``, ``Heater_2``) et un réchauffeur ``Chauffe_3`` ;
- 2 coolers (``Cooler_1``, ``Cooler_2``) pour condenser les buées ;
- 3 séparateurs gaz-liquide (``Effet_1``, ``Effet_2``, ``Effet_3``) ;
- 1 vanne de détente (``VALVE-1``) ;
- 1 vessel sous vide pour la cristallisation.

Séquence de calcul
------------------

1. Préchauffage du jus (E1 = 107,67 kW).
2. Séparation dans l'effet 1 (E10 = 1 069,82 kW). La buée est condensée dans ``Cooler_1``.
3. Réchauffage du sirop 1 par la chaleur récupérée (65,00 kW).
4. Séparation dans l'effet 2 (167,74 kW). La buée est condensée dans ``Cooler_2``.
5. Réchauffage du sirop 2 (68,30 kW) puis séparation dans l'effet 3 (294,55 kW).
6. Détente du sirop 3 puis cristallisation sous vide (−222,73 kW).

Données à compléter
-------------------

.. todo::

   Modèle thermodynamique, pressions et températures de chaque effet, pression du vessel.
   Ces données ne figurent pas dans le dossier fourni et doivent être renseignées ici.
