import random
from .utils import ALPHA

def reduce_key(key: str) -> str:
    """Reduce an exactly periodic Vigenere key to its shortest period."""
    for period in range(1, len(key) + 1):
        if len(key) % period == 0 and key == key[:period] * (len(key) // period):
            return key[:period]
    return key

def random_key(length: int, rng=random) -> str:
    return "".join(rng.choice(ALPHA) for _ in range(length))

def encrypt(text: str, key: str) -> str:
    return "".join(
        ALPHA[(ALPHA.index(c) + ALPHA.index(key[i % len(key)])) % 26]
        for i, c in enumerate(text)
    )

def decrypt(text: str, key: str) -> str:
    return "".join(
        ALPHA[(ALPHA.index(c) - ALPHA.index(key[i % len(key)])) % 26]
        for i, c in enumerate(text)
    )
