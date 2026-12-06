import random
from collections import Counter
from analysis.ngrams import load_clean, split, LanguageModel
from analysis.detector import detect, caesar_best
from ciphers import caesar, substitution, vigenere

BOOKS = {"FR": "data/corpus/calibration/notre_dame_fr.txt",
         "EN": "data/corpus/test/moby_dick.txt"}
rng = random.Random(7)
models, tests = {}, {}
for lang, path in BOOKS.items():
    train, test = split(load_clean(path))
    models[lang], tests[lang] = LanguageModel(train), test

def make(algo, plain):
    if algo == "caesar":
        return caesar.encrypt(plain, caesar.random_key(rng))
    if algo == "substitution":
        return substitution.encrypt(plain, substitution.random_key(rng))
    return vigenere.encrypt(plain, vigenere.random_key(rng.randint(4, 10), rng))

ALGOS = ["caesar", "substitution", "vigenere"]
for size in (200, 500, 1000):
    conf = {a: Counter() for a in ALGOS}
    lang_ok = lang_tot = 0
    for algo in ALGOS:
        for lang in models:
            for _ in range(50):
                t = tests[lang]
                s = rng.randrange(len(t) - size)
                plain = t[s:s + size]
                pred, pl = detect(make(algo, plain), models)
                conf[algo][pred] += 1
                if pl is not None and algo == "caesar":
                    lang_tot += 1
                    lang_ok += (pl == lang)
    print(f"\n=== taille {size} (100 essais par algo) ===")
    print(f"{'vrai \\ prédit':14s}" + "".join(f"{a:>14s}" for a in ALGOS))
    for a in ALGOS:
        print(f"{a:14s}" + "".join(f"{conf[a][p]:14d}" for p in ALGOS))
    print(f"Langue correcte (hors Vigenère) : {lang_ok}/{lang_tot}")

# Aide à la calibration du seuil César
print("\nScore moyen du meilleur décalage César (FR) :")
for algo in ("caesar", "substitution"):
    vals = []
    for _ in range(30):
        t = tests["FR"]; s = rng.randrange(len(t) - 500)
        vals.append(caesar_best(make(algo, t[s:s + 500]), models["FR"])[1])
    print(f"  {algo:13s} min {min(vals):.2f} | max {max(vals):.2f}")
