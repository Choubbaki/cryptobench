import argparse
import random
import pandas as pd
from tqdm import tqdm
from analysis.ngrams import load_clean, split, LanguageModel
from bench.metrics import accuracy
from ciphers import vigenere
from attacks.vigenere_attack import kasiski, best_length, recover_key, refine_key

BOOKS = {"FR": "data/corpus/calibration/notre_dame_fr.txt",
         "EN": "data/corpus/test/moby_dick.txt"}

def kasiski_length(c, max_len=20):
    """Plus grande longueur dont les votes atteignent 50 % du maximum."""
    v = {m: n for m, n in kasiski(c, 3, max_len) if m >= 2}
    if not v:
        return 0
    mx = max(v.values())
    return max(m for m, n in v.items() if n >= 0.5 * mx)

def solve(c, m, model):
    if m < 1:
        return None
    return vigenere.decrypt(c, refine_key(c, recover_key(c, m), model))

ap = argparse.ArgumentParser()
ap.add_argument("--n", type=int, default=20)
a = ap.parse_args()
rng = random.Random(11)
models, tests = {}, {}
for lang, path in BOOKS.items():
    train, test = split(load_clean(path))
    models[lang], tests[lang] = LanguageModel(train), test

rows = []
KEYLENS, SIZES = [3, 6, 9, 12], [300, 1000]
total = len(BOOKS) * len(KEYLENS) * len(SIZES) * a.n
with tqdm(total=total) as bar:
    for lang in BOOKS:
        for kl in KEYLENS:
            for size in SIZES:
                for _ in range(a.n):
                    t = tests[lang]
                    s = rng.randrange(len(t) - size)
                    plain = t[s:s + size]
                    c = vigenere.encrypt(plain, vigenere.random_key(kl, rng))
                    mk, mi = kasiski_length(c), best_length(c)
                    fk, fi = solve(c, mk, models[lang]), solve(c, mi, models[lang])
                    rows.append(dict(
                        lang=lang, keylen=kl, size=size,
                        kasiski_ok=int(mk == kl), ioc_ok=int(mi == kl),
                        success_kasiski=int(fk == plain),
                        success_ioc=int(fi == plain),
                        acc_ioc=accuracy(plain, fi) if fi else 0.0))
                    bar.update(1)

df = pd.DataFrame(rows)
df.to_csv("results/vigenere_keylen.csv", index=False)
print(df.groupby(["lang", "keylen", "size"])[
    ["kasiski_ok", "ioc_ok", "success_kasiski", "success_ioc"]].mean().round(2).to_string())
