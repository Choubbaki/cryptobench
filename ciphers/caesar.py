import random
from .utils import ALPHA

def random_key(rng=random) -> int:
    return rng.randint(1, 25)

def encrypt(text: str, k: int) -> str:
    return "".join(ALPHA[(ALPHA.index(c) + k) % 26] for c in text)

def decrypt(text: str, k: int) -> str:
    return encrypt(text, -k)
