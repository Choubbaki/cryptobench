from ciphers import vigenere
from ciphers.utils import normalize
from attacks.vigenere_attack import attack, kasiski, ioc_by_length

plain = normalize("""Les chiffrements classiques presentent des faiblesses differentes
espace de cles reduit conservation des statistiques du langage ou periodicite de la cle
Une attaque pertinente depend donc des proprietes observees dans le cryptogramme
Comment concevoir un banc dessai capable dappliquer comparer et selectionner des techniques
de cryptanalyse adaptees a plusieurs familles de chiffrements classiques""")
cipher = vigenere.encrypt(plain, "CLEF")
print("Kasiski (top 5) :", kasiski(cipher)[:5])
print("IoC par longueur :", {m: round(v, 3) for m, v in ioc_by_length(cipher, 8).items()})
key, found = attack(cipher)
print("Clé trouvée :", key, "| succès :", found == plain)
