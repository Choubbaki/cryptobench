import random
from ciphers import caesar, substitution, vigenere
from ciphers.utils import normalize

TEXT = normalize("Le chiffrement de César décale chaque lettre d'un nombre fixe.")

def test_normalize():
    assert normalize("Été, à Noël !") == "ETEANOEL"

def test_caesar():
    for k in range(1, 26):
        assert caesar.decrypt(caesar.encrypt(TEXT, k), k) == TEXT
    assert caesar.encrypt("ABC", 3) == "DEF"

def test_substitution():
    key = substitution.random_key(random.Random(1))
    assert sorted(key) == list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    assert substitution.decrypt(substitution.encrypt(TEXT, key), key) == TEXT

def test_vigenere():
    assert vigenere.encrypt("ATTACKATDAWN", "LEMON") == "LXFOPVEFRNHR"
    key = vigenere.random_key(5, random.Random(1))
    assert vigenere.decrypt(vigenere.encrypt(TEXT, key), key) == TEXT

def test_vigenere_reduces_periodic_keys():
    assert vigenere.reduce_key("RR") == "R"
    assert vigenere.reduce_key("ABCABC") == "ABC"
    assert vigenere.reduce_key("ABACA") == "ABACA"
