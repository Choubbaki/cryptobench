import random
from analysis.ngrams import load_clean, split, LanguageModel
from analysis.detector import detect
from ciphers import caesar, substitution, vigenere
from attacks.bruteforce import attack as attack_caesar
from attacks.vigenere_attack import attack_refined
from attacks.substitution_attack import attack as attack_subst

rng = random.Random(1)
train, test = split(load_clean("data/corpus/calibration/notre_dame_fr.txt"))
model = LanguageModel(train)
plain = test[1000:1400]

cases = {
    "caesar": caesar.encrypt(plain, 11),
    "substitution": substitution.encrypt(plain, substitution.random_key(rng)),
    "vigenere": vigenere.encrypt(plain, "CLEF"),
}
for name, cipher in cases.items():
    algo, _ = detect(cipher, {"FR": model})
    if algo == "caesar":
        found = attack_caesar(cipher)[1]
    elif algo == "substitution":
        found = attack_subst(cipher, model)[1]
    else:
        found = attack_refined(cipher, model)[1]
    ok = sum(a == b for a, b in zip(plain, found)) / len(plain)
    print(f"{name:13s} -> détecté : {algo:13s} | texte récupéré : {ok:.0%}")
    print("   ", found[:60])
