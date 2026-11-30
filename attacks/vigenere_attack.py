from collections import Counter
from math import gcd
from functools import reduce
from analysis.scoring import ioc, chi2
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

def best_length(cipher: str, max_len: int = 20, target: float = 0.065):
    """Plus petite longueur dont l'IoC moyen est proche du langage
    (évite de choisir un multiple de la vraie longueur)."""
    scores = ioc_by_length(cipher, max_len)
    best = max(scores.values())
    for m in range(1, max_len + 1):
        if scores[m] >= max(target, best * 0.9):
            return m
    return max(scores, key=scores.get)

def recover_key(cipher: str, m: int) -> str:
    """Chaque colonne est un César : on retient le décalage au meilleur chi²."""
    key = ""
    for i in range(m):
        col = cipher[i::m]
        best = min(range(26), key=lambda k: chi2("".join(
            chr((ord(c) - 65 - k) % 26 + 65) for c in col)))
        key += chr(65 + best)
    return key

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
    return "".join(key)

def attack_refined(cipher: str, model, max_len: int = 20):
    m = best_length(cipher, max_len)
    key = refine_key(cipher, recover_key(cipher, m), model)
    return key, vigenere.decrypt(cipher, key)
