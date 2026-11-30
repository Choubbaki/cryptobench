from ciphers import caesar
from analysis.scoring import chi2

def attack(cipher: str):
    """Retourne (clé, texte clair) du meilleur candidat, et le classement complet."""
    ranked = sorted(((chi2(caesar.decrypt(cipher, k)), k) for k in range(26)))
    best_k = ranked[0][1]
    return best_k, caesar.decrypt(cipher, best_k), ranked
