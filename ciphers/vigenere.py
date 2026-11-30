import random
from .utils import ALPHA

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
