import random
from collections import Counter
from ciphers import substitution
from ciphers.utils import ALPHA

def freq_init(cipher: str, model) -> str:
    """Clé initiale : lettre la plus fréquente du chiffré -> lettre la plus fréquente de la langue."""
    cc = Counter(cipher)
    cipher_order = sorted(ALPHA, key=lambda c: -cc.get(c, 0))
    key = [""] * 26
    for plain, cl in zip(model.order, cipher_order):
        key[ALPHA.index(plain)] = cl
    return "".join(key)

def climb(cipher: str, key: str, model):
    """Hill climbing : on échange deux lettres de la clé tant que le score quadgrammes monte."""
    key = list(key)
    best = model.score(substitution.decrypt(cipher, "".join(key)))
    improved = True
    while improved:
        improved = False
        for i in range(25):
            for j in range(i + 1, 26):
                key[i], key[j] = key[j], key[i]
                s = model.score(substitution.decrypt(cipher, "".join(key)))
                if s > best:
                    best, improved = s, True
                else:
                    key[i], key[j] = key[j], key[i]
    return "".join(key), best

def attack(cipher: str, model, restarts: int = 4, rng=None):
    """Départ fréquentiel + redémarrages aléatoires. Retourne (clé, clair, score)."""
    rng = rng or random.Random(0)
    starts = [freq_init(cipher, model)]
    starts += [substitution.random_key(rng) for _ in range(restarts - 1)]
    best_key, best_score = None, float("-inf")
    for k0 in starts:
        k, s = climb(cipher, k0, model)
        if s > best_score:
            best_key, best_score = k, s
    return best_key, substitution.decrypt(cipher, best_key), best_score
