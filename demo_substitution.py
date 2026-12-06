import random
import time
from analysis.ngrams import load_clean, split, LanguageModel
from ciphers import substitution
from attacks.substitution_attack import attack

BOOKS = {"FR": "data/corpus/calibration/notre_dame_fr.txt",
         "EN": "data/corpus/test/moby_dick.txt"}
rng = random.Random(42)

for lang, path in BOOKS.items():
    train, test = split(load_clean(path))
    model = LanguageModel(train)
    print(f"\n=== {lang} : calibration {len(train)} lettres, test {len(test)} lettres ===")
    for size in (100, 300, 1000):
        start = rng.randrange(len(test) - size)
        plain = test[start:start + size]
        key = substitution.random_key(rng)
        cipher = substitution.encrypt(plain, key)
        t0 = time.time()
        _, found, _ = attack(cipher, model, rng=rng)
        ok = sum(a == b for a, b in zip(plain, found)) / size
        print(f"taille {size:5d} | lettres correctes {ok:6.1%} | {time.time() - t0:5.1f}s")
