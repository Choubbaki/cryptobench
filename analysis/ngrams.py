import re
import math
from collections import Counter
from ciphers.utils import normalize, ALPHA

def load_clean(path: str) -> str:
    """Lit un livre, retire l'en-tête/pied Gutenberg s'il existe, normalise A-Z."""
    raw = open(path, encoding="utf-8-sig", errors="ignore").read()
    m = re.search(r"\*\*\*\s*START OF[^\n]*", raw)
    if m:
        raw = raw[m.end():]
    e = re.search(r"\*\*\*\s*END OF", raw)
    if e:
        raw = raw[:e.start()]
    return normalize(raw)

def split(text: str, ratio: float = 0.8):
    """80 % calibration / 20 % test, sans chevauchement."""
    cut = int(len(text) * ratio)
    return text[:cut], text[cut:]

class LanguageModel:
    """Statistiques d'une langue : fréquences des lettres + score par quadgrammes."""
    def __init__(self, train_text: str):
        cnt = Counter(train_text[i:i + 4] for i in range(len(train_text) - 3))
        total = sum(cnt.values())
        self.logp = {q: math.log10(c / total) for q, c in cnt.items()}
        self.floor = math.log10(0.01 / total)
        letters = Counter(train_text)
        self.order = sorted(ALPHA, key=lambda c: -letters.get(c, 0))

    def score(self, text: str) -> float:
        get, fl = self.logp.get, self.floor
        return sum(get(text[i:i + 4], fl) for i in range(len(text) - 3))
