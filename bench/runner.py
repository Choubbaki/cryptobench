import argparse
import random
import pandas as pd
from tqdm import tqdm
from analysis.ngrams import load_clean, split, LanguageModel
from bench.metrics import accuracy, timed
from ciphers import caesar, substitution, vigenere
from attacks import bruteforce
from attacks.substitution_attack import freq_init, attack as subst_climb
from attacks.vigenere_attack import attack as vig_chi2, attack_refined

BOOKS = {"FR": "data/corpus/calibration/notre_dame_fr.txt",
         "EN": "data/corpus/test/moby_dick.txt"}
SIZES = [50, 100, 200, 300, 500, 1000]

# --- attaques : chacune retourne le texte clair récupéré ---
def caesar_chi2(c, model, rng):
    return bruteforce.attack(c)[1]

def caesar_quad(c, model, rng):
    k = max(range(26), key=lambda k: model.score(caesar.decrypt(c, k)))
    return caesar.decrypt(c, k)

def subst_freq(c, model, rng):
    return substitution.decrypt(c, freq_init(c, model))

def subst_hill(c, model, rng):
    return subst_climb(c, model, rng=rng)[1]

def vig_basic(c, model, rng):
    return vig_chi2(c)[1]

def vig_refined(c, model, rng):
    return attack_refined(c, model)[1]

ATTACKS = {
    "caesar": {"chi2": caesar_chi2, "quadgrammes": caesar_quad},
    "substitution": {"frequences": subst_freq, "hill_climbing": subst_hill},
    "vigenere": {"chi2": vig_basic, "chi2+raffinement": vig_refined},
}

def make_cipher(name, plain, rng, keylen):
    if name == "caesar":
        return caesar.encrypt(plain, caesar.random_key(rng))
    if name == "substitution":
        return substitution.encrypt(plain, substitution.random_key(rng))
    return vigenere.encrypt(plain, vigenere.random_key(keylen, rng))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=30, help="essais par configuration")
    ap.add_argument("--keylen", type=int, default=6, help="longueur de clé Vigenère")
    ap.add_argument("--seed", type=int, default=2024)
    ap.add_argument("--out", default="results/benchmark.csv")
    a = ap.parse_args()

    rng = random.Random(a.seed)
    models, tests = {}, {}
    for lang, path in BOOKS.items():
        train, test = split(load_clean(path))
        models[lang], tests[lang] = LanguageModel(train), test

    rows = []
    total = len(BOOKS) * len(SIZES) * a.n
    with tqdm(total=total) as bar:
        for lang in BOOKS:
            for size in SIZES:
                for trial in range(a.n):
                    t = tests[lang]
                    s = rng.randrange(len(t) - size)
                    plain = t[s:s + size]
                    for cname, attacks in ATTACKS.items():
                        cipher = make_cipher(cname, plain, rng, a.keylen)
                        for aname, fn in attacks.items():
                            found, dt = timed(fn, cipher, models[lang], rng)
                            acc = accuracy(plain, found)
                            rows.append(dict(
                                lang=lang, cipher=cname, attack=aname, size=size,
                                trial=trial, success=int(acc == 1.0),
                                accuracy=acc, time=dt,
                                ling_score=models[lang].score(found) / max(1, size - 3)))
                    bar.update(1)

    df = pd.DataFrame(rows)
    df.to_csv(a.out, index=False)
    pd.set_option("display.width", 200)
    summ = df.groupby(["lang", "cipher", "attack", "size"])[
        ["success", "accuracy", "time"]].mean().round(3)
    print(summ.to_string())
    print(f"\n{len(df)} lignes écrites dans {a.out}")

if __name__ == "__main__":
    main()
