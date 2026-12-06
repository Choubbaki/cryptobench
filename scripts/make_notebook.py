import nbformat as nbf
nb = nbf.v4.new_notebook()
nb.cells = [
    nbf.v4.new_markdown_cell("# CryptoBench : expériences\nReproduit les résultats à partir de `results/benchmark.csv`."),
    nbf.v4.new_code_cell("import pandas as pd\ndf = pd.read_csv('../results/benchmark.csv')\ndf.head()"),
    nbf.v4.new_markdown_cell("## Taux de réussite par attaque, langue et taille"),
    nbf.v4.new_code_cell("df.pivot_table(index=['lang','cipher','attack'], columns='size', values='success').round(2)"),
    nbf.v4.new_markdown_cell("## Temps moyen (s)"),
    nbf.v4.new_code_cell("df.pivot_table(index=['lang','cipher','attack'], columns='size', values='time').round(3)"),
    nbf.v4.new_markdown_cell("## Étude Vigenère : longueur de clé"),
    nbf.v4.new_code_cell("v = pd.read_csv('../results/vigenere_keylen.csv')\nv.groupby(['lang','keylen','size'])[['kasiski_ok','ioc_ok','success_kasiski','success_ioc']].mean().round(2)"),
    nbf.v4.new_markdown_cell("## Figures"),
    nbf.v4.new_code_cell("from IPython.display import Image, display\nfor f in ['caesar_success','substitution_success','vigenere_success']:\n    display(Image(f'../report/figures/{f}.png'))"),
]
nbf.write(nb, "notebooks/experiments.ipynb")
