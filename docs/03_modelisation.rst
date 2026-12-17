Modélisation mathématique et thermodynamique
============================================

Hypothèses
----------

- Régime permanent.
- Chaque effet est assimilé à un séparateur gaz-liquide à l'équilibre.
- Le saccharose, le glucose, l'acide et le sulfate de potassium sont non volatils.
- Pertes thermiques non explicitées dans le flowsheet.

Alimentation
------------

.. list-table::
   :header-rows: 1

   * - Composé
     - Fraction massique
     - Débit (kg/h)
   * - Eau
     - 0,83959
     - 8 395,9
   * - Saccharose
     - 0,1403
     - 1 403,0
   * - Glucose
     - 0,008
     - 80,0
   * - Acide
     - 0,007
     - 70,0
   * - Sulfate de potassium
     - 0,005
     - 50,0

Le débit total est de 10 000 kg/h à 95 °C. La somme des fractions vaut 0,99989 ; l'écart
de 0,00011 provient de l'arrondi de la fraction d'eau.

Bilans
------

.. math::
   :label: eq-bilan-global

   F = L + V

.. math::
   :label: eq-bilan-sucre

   F x_{F} = L x_{L}

La concentration du sirop est donc :

.. math::
   :label: eq-xL

   x_{L} = \frac{F x_{F}}{F - V}


Débit d'eau évaporée pour un sirop à 60 %
-----------------------------------------

Le saccharose entrant vaut \(F x_F = 10\,000 \times 0{,}1403 = 1\,403\) kg/h. D'après
l'équation :eq:`eq-bilan-sucre`, le sirop à \(x_L = 0{,}60\) a pour débit :

.. math::

   L = \frac{1\,403}{0{,}60} = 2\,338{,}33\ \text{kg/h}

L'eau évaporée est donc (équation :eq:`eq-bilan-global`) :

.. math::
   :label: eq-V60

   V = F - L = 10\,000 - 2\,338{,}33 = 7\,661{,}67\ \text{kg/h}

La puissance de changement de phase correspondante, avec \(\Delta h_v \approx 2\,300\) kJ/kg, est :

.. math::

   Q_{évap} = \frac{7\,661{,}67 \times 2\,300}{3\,600} \approx 4\,895\ \text{kW}

Bilan énergétique
-----------------

La puissance nette consommée s'écrit :

.. math::
   :label: eq-puissance

   Q_{tot} = Q_{pré} + Q_{1} + Q_{2} + Q_{3} - Q_{réc} + Q_{vessel}

Indicateurs de performance
--------------------------

.. math::
   :label: eq-ev

   EV = \frac{V}{S}

.. math::
   :label: eq-csv

   CSV = \frac{S}{V}

.. math::
   :label: eq-ces

   CES = \frac{Q_{tot}}{V}

.. math::
   :label: eq-ee

   EE = \frac{V \, \Delta h_{v}}{3600\, Q_{tot}}

avec \(\Delta h_v \approx 2\,300\) kJ/kg, \(V\) le débit d'eau évaporée, \(S\) la vapeur
vive et \(Q_{tot}\) en kW.

Thermodynamique et cristallisation
----------------------------------

La force motrice de la cristallisation est la sursaturation :

.. math::
   :label: eq-sursat

   \sigma = \frac{C - C_{s}(T)}{C_{s}(T)}

où \(C_s(T)\) est la solubilité du saccharose. La détente sous vide abaisse la température
d'ébullition et concentre le sirop jusqu'à la zone métastable.

Exemple de notation Sphinx
--------------------------

.. code-block:: rst

   .. math::
      :label: eq-exemple

      EV = \frac{V}{S}

   Voir l'équation :eq:`eq-exemple`.
