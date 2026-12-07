# CryptoBench : documentation technique

Banc d'essai de cryptanalyse classique (César, substitution monoalphabétique, Vigenère).
Auteurs : Zakaria Hadhoudi, Mohamed Choubbaki (EMSI, 5e année cybersécurité).

## 1. Objectif et périmètre

Appliquer, comparer et **sélectionner** des attaques adaptées à plusieurs chiffrements classiques. Le système chiffre des textes, détecte l'algorithme d'un cryptogramme inconnu, applique l'attaque adaptée, puis mesure temps, taux de réussite et qualité du texte récupéré.

## 2. Architecture

```mermaid
flowchart LR
    A[Corpus FR / EN] --> B[Chiffrement<br/>César, substitution, Vigenère]
    B --> C[Détecteur<br/>IoC + score quadgrammes]
    C --> D[Attaque adaptée]
    D --> E[Évaluation<br/>temps, réussite, exactitude]
```

| Dossier | Contenu | Dépend de |
|---|---|---|
| `ciphers/` | chiffrements, normalisation, génération de clés | n/a |
| `analysis/` | IoC, chi², modèle de quadgrammes, détecteur | `ciphers` |
| `attacks/` | brute force, fréquences, hill climbing, Kasiski, IoC, colonnes, raffinement | `ciphers`, `analysis` |
| `bench/` | métriques, runner, étude Vigenère, graphiques, génération de ce document | tous |
| `challenge.py` | pipeline sur cryptogrammes inconnus | tous |
| `data/` | corpus (non versionné) et fichiers du challenge | n/a |
| `results/` | CSV de résultats | n/a |
| `tests/` | tests unitaires | `ciphers` |

Les dépendances vont dans un seul sens (`bench` → `attacks` → `analysis` → `ciphers`). Toutes les attaques partagent la même signature (cryptogramme, modèle de langue) → texte clair.

## 3. Modèle mathématique

Alphabet A–Z identifié à $\mathbb{Z}/26\mathbb{Z}$. Textes normalisés : majuscules, sans accents, uniquement A–Z.

| Chiffrement | Définition | Espace de clés |
|---|---|---|
| César | $C_i = (P_i + k) \bmod 26$ | $26$ |
| Substitution | $C_i = \sigma(P_i)$, $\sigma$ permutation | $26! \approx 4\cdot 10^{26}$ |
| Vigenère | $C_i = (P_i + K_{i \bmod m}) \bmod 26$ | $26^m$ |

**Indice de coïncidence** (probabilité que deux lettres tirées soient égales) :

$$\mathrm{IoC} = \frac{\sum_c n_c (n_c - 1)}{N (N - 1)}$$

Références : ≈ 0,075 (français), ≈ 0,067 (anglais), ≈ 0,038 (aléatoire). César et substitution conservent l'IoC de la langue ; Vigenère le fait chuter.

**Score χ²** : $\chi^2 = \sum_c \frac{(O_c - E_c)^2}{E_c}$ avec $E_c = N f_c$. Faible = proche de la langue (lettres isolées seulement).

**Score par quadgrammes** : $S(T) = \sum_i \log_{10} P(q_i)$, avec $P$ estimée sur le corpus de calibration et un plancher pour les quadgrammes absents. Élevé = texte vraisemblable, y compris sur textes courts.

## 4. Attaques implémentées

| Chiffrement | Attaque | Principe |
|---|---|---|
| César | Brute force + χ² | 26 clés, χ² minimal |
| César | Brute force + quadgrammes | 26 clés, $S$ maximal |
| Substitution | Fréquences | lettre la plus fréquente du chiffré → celle de la langue |
| Substitution | Hill climbing | départ fréquentiel + redémarrages aléatoires, échange de deux lettres de la clé tant que $S$ augmente |
| Vigenère | Kasiski | répétitions de trigrammes, diviseurs des distances |
| Vigenère | IoC par longueur | plus petite longueur $m$ dont l'IoC moyen des colonnes approche celui de la langue |
| Vigenère | Colonnes + χ² | chaque colonne est un César |
| Vigenère | Raffinement | pour chaque lettre de clé, on garde la valeur qui maximise $S$ du texte entier |

## 5. Détecteur d'algorithme

1. IoC < 0,055 → **Vigenère**.
2. Sinon, meilleur décalage César ; score moyen par quadgramme > −5,5 → **César**, sinon **substitution**.

Le seuil −5,5 est placé entre les plages mesurées : [−4,11 ; −3,84] pour César, [−7,44 ; −6,94] pour la substitution. La langue est choisie **après** l'attaque, par le meilleur score du texte récupéré.

## 6. Protocole expérimental

- Corpus : *Notre-Dame de Paris* (FR), *Moby Dick* (EN). 80 % calibration, 20 % test, sans chevauchement.
- Tailles : 50, 100, 200, 300, 500, 1000 lettres. Clé Vigenère de longueur 6 (étude dédiée : 3, 6, 9, 12).
- Métriques : taux de réussite (clair exact), exactitude (lettres correctes), temps, score linguistique.
- Graine fixe : résultats reproductibles.

## 7. Installation et reproduction

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
# corpus : data/corpus/calibration/notre_dame_fr.txt et data/corpus/test/moby_dick.txt
powershell -File scripts\final_test.ps1     # tests, démos, challenge, graphiques, ce document
python -m bench.runner --n 100              # benchmark complet (environ 14 min)
python -m bench.vigenere_study --n 20       # Kasiski contre IoC
```

## 8. Captures : test final

### 8.1 Tests unitaires
<!--CAPTURE:01_tests.txt-->

### 8.2 Démonstration des trois algorithmes
<!--CAPTURE:02_demo_all.txt-->

### 8.3 Détecteur : matrices de confusion
<!--CAPTURE:03_detecteur.txt-->

### 8.4 Pipeline du challenge
<!--CAPTURE:04_challenge.txt-->

## 9. Résultats

<!--TABLES-->

### Graphiques

![César : réussite](../report/figures/caesar_success.png)
![Substitution : réussite](../report/figures/substitution_success.png)
![Vigenère : réussite](../report/figures/vigenere_success.png)
![Substitution : temps](../report/figures/substitution_time.png)

### Lecture des résultats

- **César** : les quadgrammes réussissent dès 50 lettres dans les deux langues ; le χ², calibré sur le français, dépend de la langue.
- **Substitution** : les fréquences seules échouent ; le hill climbing a un seuil net entre 100 et 300 lettres.
- **Vigenère** : le χ² seul est faible sur textes courts ; le raffinement par quadgrammes corrige. L'IoC estime la longueur de clé plus fiablement que Kasiski, qui renvoie souvent un multiple de la vraie longueur (clé encore correcte une fois répétée).

## 10. Erreurs analysées et limites

- **Seuil César** : un seuil de −4,0 classait 86 % des Césars en substitution ; recalé à −5,5 d'après les plages mesurées.
- **Corpus mal étiqueté** : le premier texte « français » était une traduction anglaise ; détecté par l'échec de la langue sur le challenge d'exemple, corrigé, benchmark relancé.
- **Optimum local** : une substitution anglaise est restée en charabia avec 4 redémarrages, correcte avec 20.
- **Limites** : un seul livre par langue, χ² de César calibré sur le français, clé Vigenère fixée à 6 dans le benchmark principal, Kasiski fragile sur textes courts.
