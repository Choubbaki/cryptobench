from ciphers import caesar
from ciphers.utils import normalize
from attacks.bruteforce import attack

plain = normalize("""Les chiffrements classiques presentent des faiblesses differentes
espace de cles reduit conservation des statistiques du langage ou periodicite de la cle""")
cipher = caesar.encrypt(plain, 11)
k, found, _ = attack(cipher)
print("Clé trouvée :", k, "| succès :", found == plain)
print(found[:60])
