import sys
import random
import pathlib
import pandas as pd
from analysis.ngrams import load_clean, split, LanguageModel
from analysis.detector import detect
from analysis.scoring import ioc
from ciphers import caesar, substitution, vigenere
from attacks import bruteforce
from attacks.substitution_attack import attack as subst_attack
from attacks.vigenere_attack import attack_refined

BOOKS = {"FR": "data/corpus/calibration/notre_dame_fr.txt",
         "EN": "data/corpus/test/moby_dick.txt"}
CHALLENGE_DIR = pathlib.Path("data/challenge")

def load_models():
    models, tests = {}, {}
    for lang, path in BOOKS.items():
        train, test = split(load_clean(path))
        models[lang], tests[lang] = LanguageModel(train), test
    return models, tests

def solve(cipher, models, rng):
    """Retourne (algo, langue, clair, score par quadgramme)."""
    algo, _ = detect(cipher, models)
    if algo == "indeterminate":
        return algo, None, cipher, 0.0
    best = None
    for lang, model in models.items():
        if algo == "caesar":
            k = max(range(26), key=lambda k: model.score(caesar.decrypt(cipher, k)))
            plain = caesar.decrypt(cipher, k)
        elif algo == "substitution":
            plain = subst_attack(cipher, model, restarts=20, rng=rng)[1]
        else:
            plain = attack_refined(cipher, model)[1]
        score = model.score(plain) / max(1, len(plain) - 3)
        if best is None or score > best[3]:
            best = (algo, lang, plain, score)
    return best

def make_samples(tests, rng):
    """6 cryptogrammes d'exemple (3 algos x 2 langues) pour tester le pipeline."""
    CHALLENGE_DIR.mkdir(parents=True, exist_ok=True)
    i = 1
    for lang in ("FR", "EN"):
        for algo in ("caesar", "substitution", "vigenere"):
            t = tests[lang]
            s = rng.randrange(len(t) - 600)
            plain = t[s:s + 600]
            if algo == "caesar":
                c = caesar.encrypt(plain, caesar.random_key(rng))
            elif algo == "substitution":
                c = substitution.encrypt(plain, substitution.random_key(rng))
            else:
                c = vigenere.encrypt(plain, vigenere.random_key(7, rng))
            (CHALLENGE_DIR / f"exemple_{i}.txt").write_text(c, encoding="utf-8")
            (CHALLENGE_DIR / f"exemple_{i}.verite.txt").write_text(f"{algo} {lang}", encoding="utf-8")
            i += 1

def main():
    rng = random.Random(2024)
    models, tests = load_models()
    files = sorted(f for f in CHALLENGE_DIR.glob("*.txt") if ".verite" not in f.name)
    if not files:
        print("Dossier vide : génération de 6 exemples.")
        make_samples(tests, rng)
        files = sorted(f for f in CHALLENGE_DIR.glob("*.txt") if ".verite" not in f.name)
    rows = []
    for f in files:
        cipher = load_clean(str(f))
        algo, lang, plain, score = solve(cipher, models, rng)
        truth_file = f.with_suffix(".verite.txt")
        truth = truth_file.read_text().strip() if truth_file.exists() else ""
        rows.append(dict(fichier=f.name, longueur=len(cipher), ioc=round(ioc(cipher), 4),
                         algo=algo, langue=lang, score=round(score, 2),
                         verite=truth, apercu=plain[:50]))
        print(f"{f.name:16s} {algo:13s} {lang}  score {score:6.2f}  {plain[:40]}")
    pd.DataFrame(rows).to_csv("results/challenge_results.csv", index=False)
    print("\nRésultats : results/challenge_results.csv")

if __name__ == "__main__":
    main()
