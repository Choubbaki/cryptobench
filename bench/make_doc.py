import pathlib
import pandas as pd

def md(df, idx_names):
    cols = list(idx_names) + [str(c) for c in df.columns]
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for idx, row in df.iterrows():
        idx = idx if isinstance(idx, tuple) else (idx,)
        out.append("| " + " | ".join([str(i) for i in idx] + [str(v) for v in row.values]) + " |")
    return "\n".join(out)

def tables():
    df = pd.read_csv("results/benchmark.csv")
    n = int(df.groupby(["lang", "cipher", "attack", "size"]).size().min())
    keys = ["lang", "cipher", "attack"]
    succ = (df.pivot_table(index=keys, columns="size", values="success") * 100).round(0).astype(int)
    acc = (df.pivot_table(index=keys, columns="size", values="accuracy") * 100).round(0).astype(int)
    tim = df.pivot_table(index=keys, columns="size", values="time").round(3)
    parts = [f"Chaque cellule est la moyenne sur **N = {n} essais** (clés et extraits aléatoires, graine fixe).",
             "\n#### Taux de réussite (%), clair entièrement retrouvé\n", md(succ, keys),
             "\n#### Lettres correctes (%)\n", md(acc, keys),
             "\n#### Temps d'exécution moyen (s)\n", md(tim, keys)]
    try:
        v = pd.read_csv("results/vigenere_keylen.csv")
        g = v.groupby(["lang", "keylen", "size"])[["kasiski_ok", "ioc_ok", "success_kasiski", "success_ioc"]].mean()
        g = (g * 100).round(0).astype(int)
        parts += ["\n#### Vigenère : longueur de clé exacte et succès final (%), Kasiski contre IoC\n",
                  md(g, ["lang", "keylen", "size"])]
    except FileNotFoundError:
        pass
    return "\n".join(parts)

def main():
    tpl = pathlib.Path("docs/DOCUMENTATION_template.md").read_text(encoding="utf-8")
    doc = tpl.replace("<!--TABLES-->", tables())
    cap = pathlib.Path("docs/captures")
    for f in cap.glob("*.txt"):
        body = f.read_text(encoding="utf-8-sig").strip()
        doc = doc.replace(f"<!--CAPTURE:{f.name}-->", "```text\n" + body + "\n```")
    pathlib.Path("docs/DOCUMENTATION.md").write_text(doc, encoding="utf-8")
    print("docs/DOCUMENTATION.md généré")

if __name__ == "__main__":
    main()
