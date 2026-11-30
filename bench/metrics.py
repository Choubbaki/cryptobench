import time

def accuracy(plain: str, found: str) -> float:
    """Part des lettres correctement récupérées."""
    return sum(a == b for a, b in zip(plain, found)) / len(plain)

def timed(fn, *args, **kwargs):
    """Retourne (résultat, durée en secondes)."""
    t0 = time.perf_counter()
    out = fn(*args, **kwargs)
    return out, time.perf_counter() - t0
