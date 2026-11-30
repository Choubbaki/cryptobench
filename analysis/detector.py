from analysis.scoring import ioc
from ciphers import caesar

def caesar_best(cipher: str, model):
    """Meilleur décalage César selon le score quadgrammes (par caractère)."""
    best_k = max(range(26), key=lambda k: model.score(caesar.decrypt(cipher, k)))
    return best_k, model.score(caesar.decrypt(cipher, best_k)) / max(1, len(cipher) - 3)

def detect(cipher: str, models: dict, ioc_threshold: float = 0.055,
           caesar_threshold: float = -5.5):
    """Retourne (algorithme, langue).
    models = {"FR": LanguageModel, "EN": LanguageModel}.
    caesar_threshold : score moyen par quadgramme au-dessus duquel un décalage
    donne un texte plausible (à calibrer, voir demo_detector.py)."""
    if ioc(cipher) < ioc_threshold:
        return "vigenere", None
    best_lang, best_score = None, float("-inf")
    for lang, model in models.items():
        _, s = caesar_best(cipher, model)
        if s > best_score:
            best_lang, best_score = lang, s
    algo = "caesar" if best_score > caesar_threshold else "substitution"
    return algo, best_lang
