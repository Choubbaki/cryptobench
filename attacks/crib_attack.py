from ciphers import vigenere
from ciphers.utils import ALPHA, normalize

CRIBS = ["BONJOUR", "BONSOIR", "BIENVENUE", "SALUT", "MERCI", "MESSAGE",
         "HELLO", "WELCOME", "CRYPTO"]


def crib_attack(cipher, cribs=CRIBS):
    """Return (crib, position, key, plaintext) for the first periodic key match."""
    for crib in cribs:
        crib = normalize(crib)
        if len(crib) < 5 or len(crib) > len(cipher):
            continue
        for pos in range(len(cipher) - len(crib) + 1):
            key_stream = [
                (ALPHA.index(cipher[pos + i]) - ALPHA.index(crib[i])) % 26
                for i in range(len(crib))
            ]
            for period in range(1, len(crib) - 2):
                if all(key_stream[i] == key_stream[i % period]
                       for i in range(len(crib))):
                    key = [""] * period
                    for i in range(period):
                        key[(pos + i) % period] = ALPHA[key_stream[i]]
                    key = vigenere.reduce_key("".join(key))
                    return crib, pos, key, vigenere.decrypt(cipher, key)
    return None
