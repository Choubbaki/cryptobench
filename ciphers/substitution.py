import random
from .utils import ALPHA

def random_key(rng=random) -> str:
    letters = list(ALPHA)
    rng.shuffle(letters)
    return "".join(letters)

def encrypt(text: str, key: str) -> str:
    return text.translate(str.maketrans(ALPHA, key))

def decrypt(text: str, key: str) -> str:
    return text.translate(str.maketrans(key, ALPHA))
