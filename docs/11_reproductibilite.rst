Reproduction du travail
=======================

.. code-block:: bash

   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   sphinx-build -b html source build/html

Ouvrir ensuite ``build/html/index.html``. Le fichier DWSIM (``.dwxmz``) doit être placé
dans ``simulation/`` ; ouvrir, vérifier les composés puis lancer le calcul.
