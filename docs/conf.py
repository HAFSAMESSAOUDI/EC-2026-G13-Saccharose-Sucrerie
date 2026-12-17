project = "Performance énergétique d'une sucrerie"
author = "Étudiant en génie des procédés et ingénierie chimique"
copyright = "2026, Groupe 13"
release = "1.0"

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.mathjax",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
    "sphinx.ext.todo",
]

templates_path = ["_templates"]
exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]
language = "fr"

html_theme = "sphinx_rtd_theme"
html_static_path = ["_static"]
html_title = "Sucrerie — Évaporation et cristallisation"
numfig = True
todo_include_todos = True

math_number_all = True
math_eqref_format = "Éq. {number}"
