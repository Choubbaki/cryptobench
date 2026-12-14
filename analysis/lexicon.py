import re
from collections import Counter

from ciphers.utils import normalize

WORD_PATTERN = re.compile(r"[^\W\d_]+", re.UNICODE)


def word_lengths_from_layout(text):
    lengths = []
    for token in WORD_PATTERN.findall(text):
        word = normalize(token)
        if word:
            lengths.append(len(word))
    if len(lengths) == 1 or (
        len(lengths) > 3
        and all(length == 5 for length in lengths[:-1])
        and lengths[-1] <= 5
    ):
        return ()
    return tuple(lengths)


class LexicalModel:
    def __init__(self, words):
        self.counts = Counter(word for word in words if word)
        self.max_count = max(self.counts.values(), default=1)
        self.max_word_length = max(
            (len(word) for word in self.counts), default=1
        )

    @classmethod
    def from_text(cls, text):
        return cls(normalize(token) for token in WORD_PATTERN.findall(text))

    def score(self, text, word_lengths=None):
        if not text:
            return 0.0

        if word_lengths and sum(word_lengths) == len(text):
            return self._layout_coverage(text, word_lengths)
        return self._segmented_coverage(text)

    def _word_weight(self, word):
        count = self.counts.get(word, 0)
        if not count:
            return 0.0
        frequency = (
            min(1.0, (count.bit_length() / self.max_count.bit_length()))
            if self.max_count > 1 else 1.0
        )
        return len(word) * (0.8 + 0.2 * frequency)

    def _layout_coverage(self, text, word_lengths):
        offset = 0
        matched = 0.0
        for length in word_lengths:
            word = text[offset:offset + length]
            matched += self._word_weight(word)
            offset += length
        return matched / max(1, len(text))

    def _segmented_coverage(self, text):
        best = [0.0] * (len(text) + 1)
        for start in range(len(text) - 1, -1, -1):
            best[start] = best[start + 1]
            stop = min(len(text), start + self.max_word_length)
            for end in range(start + 3, stop + 1):
                weight = self._word_weight(text[start:end])
                if weight:
                    best[start] = max(
                        best[start], max(0.0, weight - 1.5) + best[end]
                    )
        return best[0] / max(1, len(text))


def load_lexicon(path):
    with open(path, encoding="utf-8-sig", errors="ignore") as corpus:
        text = corpus.read()
    start = re.search(r"\*\*\*\s*START OF[^\n]*", text)
    if start:
        text = text[start.end():]
    end = re.search(r"\*\*\*\s*END OF", text)
    if end:
        text = text[:end.start()]
    return LexicalModel.from_text(text)
