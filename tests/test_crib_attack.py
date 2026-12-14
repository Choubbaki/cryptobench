from attacks.crib_attack import crib_attack
from ciphers import vigenere
from gui import reformat


def test_crib_attack_recovers_key_with_nonzero_offset():
    plaintext = "XXBONJOURJESUISUNMESSAGE"
    cipher = vigenere.encrypt(plaintext, "KEY")

    result = crib_attack(cipher, ["BONJOUR"])

    assert result == ("BONJOUR", 2, "KEY", plaintext)


def test_crib_attack_skips_short_cribs():
    assert crib_attack("ABCDEFGHIJK", ["NO"]) is None


def test_reformat_preserves_punctuation_and_letter_case():
    assert reformat("bCd, eF!", "HOLAQ") == "hOl, aQ!"
