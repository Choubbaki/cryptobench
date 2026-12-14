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
    """Language statistics and smoothed bigram, trigram, and quadgram scores."""
    def __init__(self, train_text: str):
        self.ngram_logp = {}
        self.ngram_floor = {}
        for order in (2, 3, 4):
            counts = Counter(
                train_text[i:i + order]
                for i in range(len(train_text) - order + 1)
            )
            total = sum(counts.values())
            self.ngram_logp[order] = {
                gram: math.log10(count / total)
                for gram, count in counts.items()
            }
            self.ngram_floor[order] = math.log10(0.01 / total)
        self.logp = self.ngram_logp[4]
        self.floor = self.ngram_floor[4]
        letters = Counter(train_text)
        self.order = sorted(ALPHA, key=lambda c: -letters.get(c, 0))

    def score(self, text: str) -> float:
        return sum(
            self.logp.get(text[i:i + 4], self.floor)
            for i in range(len(text) - 3)
        )

    def ngram_score(self, text: str, order: int) -> float:
        """Return the average log probability for an n-gram order."""
        logp = self.ngram_logp[order]
        floor = self.ngram_floor[order]
        count = max(1, len(text) - order + 1)
        return sum(
            logp.get(text[i:i + order], floor)
            for i in range(len(text) - order + 1)
        ) / count

    def score_profile(self, text: str) -> dict:
        return {order: self.ngram_score(text, order) for order in (2, 3, 4)}

    def combined_score(self, text: str) -> float:
        scores = self.score_profile(text)
        return 0.2 * scores[2] + 0.3 * scores[3] + 0.5 * scores[4]
