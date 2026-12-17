Interface graphique et utilisation
==================================

Une interface Tkinter permet de saisir le débit de jus, la composition, le débit d'eau
évaporée, la vapeur vive et les puissances, puis d'afficher les indicateurs EV, CSV, CES
et EE.

.. code-block:: python

   import tkinter as tk
   from tkinter import ttk

   def calculer():
       V = float(e_V.get()); S = float(e_S.get()); Q = float(e_Q.get())
       res.config(text=f"EV = {V/S:.3f}\nCSV = {S/V:.3f}\n"
                       f"CES = {Q/V:.3f} kWh/kg\nEE = {V*2300/3600/Q:.1%}")

   root = tk.Tk(); root.title("Indicateurs sucrerie")
   for i, (lab, val) in enumerate([("V (kg/h)", "2071.71"), ("S (kg/h)", "1926.80"),
                                   ("Q (kW)", "1700.63")]):
       ttk.Label(root, text=lab).grid(row=i, column=0)
       ent = ttk.Entry(root); ent.insert(0, val); ent.grid(row=i, column=1)
       globals()["e_" + lab[0]] = ent
   ttk.Button(root, text="Calculer", command=calculer).grid(row=3, column=0, columnspan=2)
   res = ttk.Label(root); res.grid(row=4, column=0, columnspan=2)
   root.mainloop()
