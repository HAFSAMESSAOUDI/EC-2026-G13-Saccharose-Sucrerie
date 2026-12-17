Performance énergétique d'une sucrerie
======================================

**Évaporation à multiples effets et cristallisation sous vide du saccharose**

*Projet de 3ᵉ année du cycle d'ingénieur — Génie des procédés et ingénierie chimique — Groupe 13, 2026*

.. toctree::
   :maxdepth: 2
   :caption: Sommaire

   01_contexte
   02_procede_pfd
   03_modelisation
   04_dwsim
   05_python
   06_gui
   07_resultats
   08_optimisation
   09_conclusion
   10_references
   11_reproductibilite

Résumé
------

Ce travail évalue la performance énergétique d'une chaîne de concentration de jus sucré
comprenant trois effets d'évaporation, une récupération de chaleur par échangeurs
intermédiaires et une cristallisation sous vide. Le procédé est simulé avec DWSIM pour
un jus de 10 000 kg/h à 95 °C contenant 14,03 % m/m de saccharose.

Pour atteindre un sirop à 60 % m/m de saccharose, le bilan matière impose d'évaporer
**7 661,67 kg/h** d'eau (sirop : 2 338,33 kg/h). Cela correspond à une puissance
thermique de changement de phase d'environ **4 895 kW**, soit près de trois fois la
puissance totale simulée (1 700,63 kW) : la simulation DWSIM doit être réajustée
(pressions des effets, énergies fournies) pour atteindre cette cible.
