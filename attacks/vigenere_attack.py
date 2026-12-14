from collections import Counter
from math import gcd
from functools import reduce
from analysis.scoring import ioc, chi2, FR
from ciphers import vigenere

def kasiski(cipher: str, n: int = 3, max_len: int = 20):
    """Retourne les longueurs de clé candidates classées par fréquence
    (diviseurs des distances entre répétitions de n-grammes)."""
    positions = {}
    for i in range(len(cipher) - n + 1):
        positions.setdefault(cipher[i:i + n], []).append(i)
    votes = Counter()
    for pos in positions.values():
        for a in range(len(pos)):
            for b in range(a + 1, len(pos)):
                d = pos[b] - pos[a]
                for m in range(2, max_len + 1):
                    if d % m == 0:
                        votes[m] += 1
    return votes.most_common()

def ioc_by_length(cipher: str, max_len: int = 20):
    """IoC moyen des colonnes pour chaque longueur de clé m."""
    res = {}
    for m in range(1, max_len + 1):
        cols = [cipher[i::m] for i in range(m)]
        res[m] = sum(ioc(c) for c in cols) / m
    return res

def friedman_length(cipher: str, expected_ioc: float = 0.067,
                    max_len: int = 20):
    """Estimate a repeating-key length with the Friedman IoC formula."""
    if len(cipher) < 20:
        return None
    random_ioc = 1 / 26
    observed_ioc = ioc(cipher)
    if observed_ioc <= random_ioc + 0.001:
        return None
    estimate = (expected_ioc - random_ioc) / (observed_ioc - random_ioc)
    return max(1.0, min(float(max_len), estimate))

def best_length(cipher: str, max_len: int = 20, target: float = 0.065):
    """Plus petite longueur dont l'IoC moyen est proche du langage
    (évite de choisir un multiple de la vraie longueur)."""
    scores = ioc_by_length(cipher, max_len)
    best = max(scores.values())
    for m in range(1, max_len + 1):
        if scores[m] >= max(target, best * 0.9):
            return m
    return max(scores, key=scores.get)

def recover_key(cipher: str, m: int, freqs=FR) -> str:
    """Recover each key letter by the lowest chi-square column shift."""
    key = ""
    for i in range(m):
        col = cipher[i::m]
        best = min(range(26), key=lambda k: chi2("".join(
            chr((ord(c) - 65 - k) % 26 + 65) for c in col), freqs))
        key += chr(65 + best)
    return vigenere.reduce_key(key)

def column_chi2(cipher: str, m: int, freqs=FR) -> float:
    """Return mean per-column chi-square after the best Caesar shift."""
    scores = []
    for i in range(m):
        column = cipher[i::m]
        best = min(
            chi2("".join(
                chr((ord(char) - 65 - shift) % 26 + 65)
                for char in column
            ), freqs)
            for shift in range(26)
        )
        scores.append(best / max(1, len(column)))
    return sum(scores) / max(1, len(scores))

def length_analysis(cipher: str, max_len: int = 20,
                    expected_ioc: float = 0.067, kasiski_scores=None):
    """Combine Kasiski, Friedman, and column IoC to propose key lengths."""
    limit = min(max_len, max(2, len(cipher) // 3))
    if kasiski_scores is None:
        kasiski_scores = kasiski(cipher, max_len=limit)
    else:
        kasiski_scores = [
            (length, votes) for length, votes in kasiski_scores
            if length <= limit
        ]
    column_iocs = ioc_by_length(cipher, limit)
    friedman = friedman_length(cipher, expected_ioc, limit)

    candidates = {length for length, _ in kasiski_scores[:4]}
    candidates.update(sorted(column_iocs, key=column_iocs.get, reverse=True)[:4])
    if friedman is not None:
        center = round(friedman)
        candidates.update(
            length for length in (center - 1, center, center + 1)
            if 2 <= length <= limit
        )
    candidates = sorted(length for length in candidates if 2 <= length <= limit)
    if not candidates:
        candidates = list(range(2, limit + 1))

    return {
        "candidates": candidates,
        "kasiski": kasiski_scores[:5],
        "friedman": friedman,
        "column_ioc": sorted(
            column_iocs.items(), key=lambda item: item[1], reverse=True
        )[:5],
    }

def attack(cipher: str, max_len: int = 20):
    m = best_length(cipher, max_len)
    key = recover_key(cipher, m)
    return key, vigenere.decrypt(cipher, key)

def refine_key(cipher: str, key: str, model) -> str:
    """Améliore la clé lettre par lettre avec le score quadgrammes du texte entier."""
    key = list(key)
    best = model.score(vigenere.decrypt(cipher, "".join(key)))
    improved = True
    while improved:
        improved = False
        for i in range(len(key)):
            for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
                if c == key[i]:
                    continue
                old, key[i] = key[i], c
                s = model.score(vigenere.decrypt(cipher, "".join(key)))
                if s > best:
                    best, improved = s, True
                else:
                    key[i] = old
    return vigenere.reduce_key("".join(key))

def attack_refined(cipher: str, model, max_len: int = 20):
    m = best_length(cipher, max_len)
    key = refine_key(cipher, recover_key(cipher, m), model)
    return key, vigenere.decrypt(cipher, key)
