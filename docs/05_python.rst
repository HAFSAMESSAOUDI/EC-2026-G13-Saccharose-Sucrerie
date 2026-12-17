Développement et simulation avec Python
=======================================

Le modèle Python reproduit les bilans et calcule les indicateurs à partir des résultats
DWSIM.

.. code-block:: python

   F = 10_000
   x = {"eau": 0.83959, "saccharose": 0.1403, "glucose": 0.008,
        "acide": 0.007, "K2SO4": 0.005}

   puissances = {"preheater": 107.67, "effet1": 1069.82, "effet2": 167.74,
                 "effet3": 294.55, "recuperation": -133.30, "vessel": 222.73}

   def indicateurs(V, S, Q):
       return {"EV": V / S, "CSV": S / V, "CES_kWh_kg": Q / V,
               "EE": V * 2300 / 3600 / Q}

   print(indicateurs(2071.71, 1926.80, 1700.63))

Résultats du script
-------------------

.. code-block:: python

   suc = F * x["saccharose"]        # 1403 kg/h
   L = suc / 0.60                   # 2338.33 kg/h
   V = F - L                        # 7661.67 kg/h
   Q_evap = V * 2300 / 3600         # 4895 kW

.. list-table::
   :header-rows: 1

   * - Grandeur
     - Valeur
   * - Sirop à 60 %
     - 2 338,33 kg/h
   * - Eau évaporée
     - 7 661,67 kg/h
   * - Puissance de changement de phase
     - 4 895 kW
   * - CES minimale (4 895 kW / 7 661,67 kg/h)
     - 0,639 kWh/kg d'eau
   * - CES par tonne de jus
     - 489,5 kWh/t (au minimum)

Les indicateurs EV, CSV et EE sont à recalculer après nouvelle simulation DWSIM, car la
vapeur vive et la puissance totale simulées (1 926,80 kg/h ; 1 700,63 kW) correspondent à
une évaporation de 2 071,71 kg/h.
