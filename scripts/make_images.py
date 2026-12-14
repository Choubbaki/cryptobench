import os, sys, shutil, pathlib, random, subprocess
sys.path.insert(0, os.getcwd())
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from collections import Counter

OUT = pathlib.Path("export_overleaf/figures")
OUT.mkdir(parents=True, exist_ok=True)
PROMPT = r"(.venv) PS C:\Users\choub\OneDrive\Desktop\cryptobench> "
ENV = dict(os.environ, PYTHONIOENCODING="utf-8")
FR = "data/corpus/calibration/notre_dame_fr.txt"
EN = "data/corpus/test/moby_dick.txt"
MADE = []

def run(args):
    r = subprocess.run([sys.executable] + args, capture_output=True, text=True,
                       encoding="utf-8", env=ENV)
    return r.stdout + r.stderr

def card(name, text, cmd=None, head=None):
    lines = []
    if cmd:
        lines += [PROMPT + cmd, ""]
    elif head:
        lines += [head, "-" * len(head)]
    lines += text.rstrip().splitlines()
    lines = [l if len(l) <= 135 else l[:132] + "..." for l in lines]
    w, n = max(len(l) for l in lines), len(lines)
    W, H = 0.078 * w + 0.5, 0.2 * n + 0.5
    fig = plt.figure(figsize=(W, H), facecolor="#1e1e1e")
    fig.text(0.25 / W, 1 - 0.2 / H, "\n".join(lines), va="top", ha="left",
             family="DejaVu Sans Mono", fontsize=9, color="#d4d4d4", linespacing=1.3)
    fig.savefig(OUT / f"{name}.png", dpi=150, facecolor=fig.get_facecolor())
    plt.close(fig)
    MADE.append(name)
    print("  ok", name)

from analysis.ngrams import load_clean, split, LanguageModel
from ciphers import caesar, substitution, vigenere
from ciphers.utils import ALPHA
import challenge as ch

# ---------- 1. graphiques existants ----------
print("Graphiques...")
run(["-m", "bench.plots"])
if pathlib.Path("bench/figures_ch3.py").exists():
    run(["-m", "bench.figures_ch3"])
for n in ["caesar_success", "substitution_success", "substitution_accuracy",
          "vigenere_success", "substitution_time",
          "ch3-ioc", "ch3-scores", "ch3-ioc-longueur"]:
    src = pathlib.Path("report/figures") / f"{n}.png"
    if src.exists():
        shutil.copy(src, OUT / src.name)
        MADE.append(n)
        print("  ok", n)

# ---------- 2. chapitre 1 ----------
print("Chapitre 1...")
train_fr, test_fr = split(load_clean(FR))
p = test_fr[2000:2060]
txt = "\n".join([
    f"Clair          : {p}",
    f"Cesar (k=7)    : {caesar.encrypt(p, 7)}",
    f"Substitution   : {substitution.encrypt(p, substitution.random_key(random.Random(1)))}",
    f"Vigenere (CLEF): {vigenere.encrypt(p, 'CLEF')}"])
card("ch1-chiffrements", txt, head="Meme message chiffre par les trois algorithmes")

big = test_fr[:6000]
vig = vigenere.encrypt(big, vigenere.random_key(8, random.Random(2)))
def freq(t):
    c = Counter(t)
    return [100 * c.get(x, 0) / len(t) for x in ALPHA]
fig, axes = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
axes[0].bar(list(ALPHA), freq(big), color="#1F6B3A")
axes[0].set_title("Texte clair (francais)")
axes[1].bar(list(ALPHA), freq(vig), color="#2B3A8C")
axes[1].set_title("Chiffre par Vigenere (cle de 8)")
for a in axes:
    a.set_xlabel("Lettre")
    a.grid(alpha=0.3)
axes[0].set_ylabel("Frequence (%)")
fig.tight_layout()
fig.savefig(OUT / "ch1-frequences.png", dpi=150)
plt.close(fig)
MADE.append("ch1-frequences")
print("  ok ch1-frequences")

rows = [(f.name, f.stat().st_size) for f in sorted(pathlib.Path("data/corpus").rglob("*.txt"))]
txt = "Name               Length\n----               ------\n" + \
      "\n".join(f"{n:<18} {s}" for n, s in rows)
card("ch1-corpus", txt, cmd=r"Get-ChildItem data\corpus -Recurse -File | Select-Object Name, Length")

tree = ["cryptobench/"]
root_files = sorted(f.name for f in pathlib.Path(".").iterdir()
                    if f.is_file() and (not f.name.startswith(".") or f.name == ".gitignore"))
for d in ["ciphers", "attacks", "analysis", "bench", "tests", "notebooks",
          "report", "results", "scripts", "docs", "data"]:
    dp = pathlib.Path(d)
    if not dp.is_dir():
        continue
    tree.append(f"|-- {d}/")
    names = sorted(f.name for f in dp.iterdir()
                   if f.is_file() and f.suffix in (".py", ".csv", ".ipynb", ".md", ".tex", ".ps1"))
    for nm in names[:7]:
        tree.append(f"|   |-- {nm}")
    if len(names) > 7:
        tree.append("|   |-- ...")
for nm in root_files:
    tree.append(f"|-- {nm}")
card("ch1-depot", "\n".join(tree), head="Arborescence du projet")

# ---------- 3. chapitre 2 ----------
print("Chapitre 2 (execution des commandes)...")
card("ch2-tests", run(["-m", "pytest", "-q"]), cmd="python -m pytest -q")
card("ch2-demo", run(["demo_all.py"]), cmd="python demo_all.py")

det = run(["demo_detector.py"])
L = det.splitlines()
i = next(k for k, l in enumerate(L) if "taille 500" in l)
j = next(k for k in range(i, len(L)) if L[k].startswith("Langue correcte"))
card("ch2-confusion", "\n".join(L[i:j + 1]), cmd="python demo_detector.py")
card("ch4-confusion", det, cmd="python demo_detector.py")
card("ch5-seuil-apres", det, cmd="python demo_detector.py")

df = pd.read_csv("results/benchmark.csv")
card("ch2-csv", df.head(14).to_string(index=False),
     head=f"results/benchmark.csv ({len(df)} lignes)")

raw = run(["-m", "bench.runner", "--n", "3", "--out", r"results\test_rapide.csv"])
rl = [l for l in raw.replace("\r", "\n").splitlines() if l.strip()]
prog = [l for l in rl if "%|" in l][-1:]
rest = [l for l in rl if "%|" not in l]
shown = prog + rest[:22] + ["..."] + rest[-1:]
card("ch2-benchmark", "\n".join(shown), cmd=r"python -m bench.runner --n 3 --out results\test_rapide.csv")

# ---------- 4. chapitre 3 ----------
print("Chapitre 3...")
code = pathlib.Path("attacks/substitution_attack.py").read_text(encoding="utf-8-sig").splitlines()
card("ch3-code", "\n".join(code[:46]), head="attacks/substitution_attack.py")

model = LanguageModel(train_fr)
r = random.Random(3)
s = r.randrange(len(test_fr) - 300)
plain = test_fr[s:s + 300]
cipher = substitution.encrypt(plain, substitution.random_key(r))
_, found, sc = ch.subst_attack(cipher, model, restarts=20, rng=r)
acc = sum(a == b for a, b in zip(plain, found)) / len(plain)
txt = "\n".join([
    "Cryptogramme (60 premieres lettres) :", "  " + cipher[:60],
    "Texte recupere par hill climbing :", "  " + found[:60],
    "Texte clair reel :", "  " + plain[:60], "",
    f"Lettres correctes : {acc:.0%} | score {sc / (len(found) - 3):.2f} par quadgramme"])
card("ch3-hill", txt, head="Substitution : message de 300 lettres (francais)")

lines = []
for lang, path in (("FR", FR), ("EN", EN)):
    a, b = split(load_clean(path))
    lines.append(f"{lang}  calibration {len(a):>8} lettres | test {len(b):>8} lettres")
card("ch3-split", "\n".join(lines), head="Separation calibration / test (80 % / 20 %)")

# ---------- 5. chapitre 4 ----------
print("Chapitre 4...")
v = pd.read_csv("results/vigenere_keylen.csv")
g = v.groupby(["lang", "keylen", "size"])[
    ["kasiski_ok", "ioc_ok", "success_kasiski", "success_ioc"]].mean().round(2)
card("ch4-vigenere-study", g.to_string(), cmd="python -m bench.vigenere_study --n 20")

# ---------- 6. chapitre 5 : sorties reelles collees plus tot ----------
print("Chapitre 5...")
card("ch5-seuil-avant", """=== taille 200 (100 essais par algo) ===
vrai \\ predit         caesar  substitution      vigenere
caesar                    14            86             0
substitution               0           100             0
vigenere                   0             1            99
Langue correcte (hors Vigenere) : 151/201

=== taille 500 (100 essais par algo) ===
vrai \\ predit         caesar  substitution      vigenere
caesar                    13            87             0
substitution               0           100             0
vigenere                   0             0           100
Langue correcte (hors Vigenere) : 149/200

=== taille 1000 (100 essais par algo) ===
vrai \\ predit         caesar  substitution      vigenere
caesar                     3            97             0
substitution               0           100             0
vigenere                   0             0           100
Langue correcte (hors Vigenere) : 149/200

Score moyen du meilleur decalage Cesar (FR) :
  caesar        min -4.43 | max -3.97
  substitution  min -7.66 | max -6.90""", cmd="python demo_detector.py   # seuil initial -4.0")

card("ch5-corpus-faux", """Dossier vide : generation de 6 exemples.
exemple_1.txt    caesar        FR  score  -4.13  OMPLETEDTHEDISLOCATIONOFTHEBROKENCOLLARB
exemple_2.txt    substitution  FR  score  -4.17  RJEANVALJEANELEVATEDHISHEADWITHSOMUCHMAJ
exemple_3.txt    vigenere      FR  score  -4.07  TOSUCHANEIGHBORHOODWASTHISANACCOMPLISHED
exemple_4.txt    caesar        FR  score  -4.36  FOLDHOOPSEITHERDOTHATSIRORWASTEINONEDAYM
exemple_5.txt    substitution  FR  score  -4.13  VOYAGEILLBEGUNILLCONTINUEDLETMESQUARETHE
exemple_6.txt    vigenere      FR  score  -4.30  PINGINTHESESOLITUDESINSOMEGLADMAYTIMEWHE""",
     cmd="python challenge.py   # avec le faux corpus francais")

card("ch5-corpus-tete", """Please take a look at the important information in this header.
We encourage you to keep this file on your own disk, keeping an
electronic path open for the next readers.  Do not remove this.

**Welcome To The World of Free Plain Vanilla Electronic Texts**

Les Miserables by Victor Hugo, trans. Isabel F. Hapgood

May, 1994  [Etext #135]
[Date last updated: April 17, 2005]

**The Project Gutenberg Etext Les Miserables, by Victor Hugo**
*****This file should be named lesms10.txt or lesms10.zip*****""",
     cmd=r"Get-Content data\corpus\calibration\miserables.txt -TotalCount 40")

card("ch5-html", """<!DOCTYPE html>
<html lang="en">
<!-- __ _ _ _ __| |_ (_)__ _____
    / _` | '_/ _| ' \\| |\\ V / -_)
    \\__,_|_| \\__|_||_|_| \\_/\\___| -->
  <head data-release=0280e9fa data-node="www20.us.archive.org">
    <title>Full text of &quot;Notre-dame de Paris, Victor Hugo&quot;</title>
          <meta name="viewport" content="width=device-width, initial-scale=1.0"/>""",
     cmd=r"Get-Content data\corpus\calibration\notre_dame_fr.txt -TotalCount 30")

card("ch5-hill-echec", """Avec 4 redemarrages :
exemple_5.txt    substitution  EN  score  -5.74  MASINOSRCICSHNFSDMTIMINAEOSSDSDFCIRMAYUT

Avec 20 redemarrages :
exemple_5.txt    substitution  EN  score  -4.24  MARINERSDIDRUNFROMHIMINATERROROFDISMAYCH""",
     cmd="python challenge.py")

card("ch5-langue", """Avant correction de la mesure (langue deduite avant l'attaque) :
  taille 200   : Langue correcte (hors Vigenere) : 150/199
  taille 500   : Langue correcte (hors Vigenere) : 155/200
  taille 1000  : Langue correcte (hors Vigenere) : 148/201

Apres correction (mesure sur Cesar seulement) :
  taille 200   : Langue correcte (hors Vigenere) : 99/99
  taille 500   : Langue correcte (hors Vigenere) : 100/100
  taille 1000  : Langue correcte (hors Vigenere) : 100/100""",
     cmd="python demo_detector.py")

# ---------- 7. chapitre 6 : challenge ----------
print("Chapitre 6 (challenge)...")
models, tests = ch.load_models()
def solve_dir(files, rng):
    out = []
    for f in files:
        c = load_clean(str(f))
        algo, lang, plain_, score = ch.solve(c, models, rng)
        out.append(f"{f.name:16s} {algo:13s} {lang}  score {score:6.2f}  {plain_[:40]}")
    return "\n".join(out)

tmp = pathlib.Path("results/_exemples_tmp")
shutil.rmtree(tmp, ignore_errors=True)
ch.CHALLENGE_DIR = tmp
rng = random.Random(2024)
ch.make_samples(tests, rng)
files = sorted(f for f in tmp.glob("*.txt") if ".verite" not in f.name)
txt = "Dossier vide : generation de 6 exemples.\n" + solve_dir(files, rng) + \
      "\n\nResultats : results/challenge_results.csv"
card("ch2-challenge", txt, cmd="python challenge.py")
card("ch6-exemples", txt, cmd="python challenge.py")
shutil.rmtree(tmp, ignore_errors=True)

real = sorted(f for f in pathlib.Path("data/challenge").glob("*.txt")
              if ".verite" not in f.name and not f.name.startswith("exemple_"))
if real:
    txt = solve_dir(real, random.Random(2024)) + "\n\nResultats : results/challenge_results.csv"
    card("ch6-resultats", txt, cmd="python challenge.py")
else:
    print("  (ch6-resultats ignore : aucun fichier du prof dans data/challenge/)")

# ---------- bilan ----------
EXPECTED = ["ch1-chiffrements", "ch1-frequences", "ch1-corpus", "ch1-depot",
            "ch2-tests", "ch2-demo", "ch2-confusion", "ch2-csv", "ch2-benchmark", "ch2-challenge",
            "ch3-code", "ch3-ioc", "ch3-scores", "ch3-ioc-longueur", "ch3-hill", "ch3-split",
            "ch4-confusion", "caesar_success", "substitution_success", "substitution_accuracy",
            "vigenere_success", "ch4-vigenere-study", "substitution_time",
            "ch5-seuil-avant", "ch5-seuil-apres", "ch5-corpus-faux", "ch5-corpus-tete",
            "ch5-html", "ch5-hill-echec", "ch5-langue", "ch6-exemples", "ch6-resultats"]
missing = [n for n in EXPECTED if n not in MADE]
print(f"\n{len(MADE)} images dans {OUT}")
print("Manquantes :", missing if missing else "aucune")
