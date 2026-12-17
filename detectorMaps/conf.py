# Configuration file for the Sphinx documentation builder.
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information

project = 'PFS 2D Pipeline: detectorMaps and Focus Changes'
copyright = '2026, Paul Price and the PFS 2D Pipeline Team'
author = 'Paul Price (PFS 2D Pipeline Team)'

# -- General configuration ---------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration

extensions = [
    'sphinx.ext.todo',
    'sphinx.ext.imgmath',
]

# Show todo items (points to be confirmed) in the output
todo_include_todos = True

# Number figures and tables; activates ":numref:"
numfig = True
numfig_format = {'figure': "Figure %s", 'table': "Table %s"}

templates_path = ['_templates']
exclude_patterns = ['_build', 'Thumbs.db', '.DS_Store', 'scripts']


# -- Options for HTML output -------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-html-output

html_theme = 'alabaster'
html_static_path = ['_static']

# -- Options for LaTeX output ------------------------------------------------

latex_elements = {
    # Plain chapter headings: the default fncychap style ("Bjarne") puts them in capitals
    'fncychap': '',
    # ...and use the same (sans-serif) font as the section headings
    'preamble': r'''
\titleformat{\chapter}[display]
  {\normalfont\sffamily\huge\bfseries}{\chaptertitlename\ \thechapter}{16pt}{\Huge}
% Ragged-right table columns: the default (justified) stretches short headings across the column
\makeatletter
\newcolumntype{\X}[2]{>{\raggedright\arraybackslash}p{\dimexpr
      (\linewidth-\spx@arrayrulewidth)*#1/#2-\tw@\tabcolsep-\spx@arrayrulewidth\relax}}
\makeatother
''',
    # Disable extra pages: https://stackoverflow.com/a/5741112/834250
    'extraclassoptions': 'openany,oneside'
}
