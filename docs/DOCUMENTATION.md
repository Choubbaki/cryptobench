# CryptoBench : documentation technique

Banc d'essai de cryptanalyse classique (César, substitution monoalphabétique, Vigenère).
Auteurs : Zakaria Hadhoudi, Mohamed Choubbaki (EMSI, 5e année cybersécurité).

## 1. Objectif et périmètre

Appliquer, comparer et **sélectionner** des attaques adaptées à plusieurs chiffrements classiques. Le système chiffre des textes, détecte l'algorithme d'un cryptogramme inconnu, applique l'attaque adaptée, puis mesure temps, taux de réussite et qualité du texte récupéré.

## 2. Architecture

```mermaid
flowchart LR
    A[Corpus FR / EN] --> B[Chiffrement<br/>César, substitution, Vigenère]
    B --> C[Analyse multi-hypothèses<br/>Kasiski, Friedman, IoC, χ², n-grammes]
    C --> D[Classement et fusion des résultats]
    D --> E[Évaluation<br/>temps, réussite, exactitude]
```

| Dossier | Contenu | Dépend de |
|---|---|---|
| `ciphers/` | chiffrements, normalisation, génération de clés | n/a |
| `analysis/` | IoC, chi², modèles de bigrammes, trigrammes et quadgrammes, détecteur | `ciphers` |
| `attacks/` | brute force, fréquences, hill climbing, Kasiski, IoC, colonnes, raffinement | `ciphers`, `analysis` |
| `bench/` | métriques, runner, étude Vigenère, graphiques, génération de ce document | tous |
| `challenge.py` | pipeline sur cryptogrammes inconnus | tous |
| `data/` | corpus (non versionné) et fichiers du challenge | n/a |
| `results/` | CSV de résultats | n/a |
| `tests/` | tests unitaires et non-régression | `analysis`, `attacks`, `ciphers`, interface |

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

Le classement de l'interface combine les scores moyens de bigrammes, trigrammes et quadgrammes (poids respectifs 0,2, 0,3 et 0,5) avec une couverture lexicale issue des corpus français et anglais. Les frontières de mots saisies sont privilégiées ; lorsque le texte est groupé artificiellement, une segmentation lexicale pénalisée évite de survaloriser quelques mots isolés. Le score lexical pèse moins lorsque le texte s'allonge.

Une pénalité de complexité dépend du modèle et du nombre de lettres observées par caractère de clé Vigenère, afin de limiter le surapprentissage sur les messages courts. Un mot probable ne contribue qu'en présence d'une corroboration lexicale ; il ne suffit pas à confirmer un résultat. Le score combiné sert à classer les hypothèses, pas à exprimer une probabilité, et les critères d'abstention restent appliqués.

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

## 5. Détecteur et classement des hypothèses

L'interface compare le texte inchangé et les meilleurs candidats César, substitution et Vigenère, pour chacune des langues disponibles. La détection ne repose pas sur le seul IoC :

- Pour Vigenère, Kasiski, Friedman, l'IoC moyen des colonnes et le khi-deux par colonne proposent et évaluent les longueurs de clé.
- Les déchiffrements sont classés avec les scores linguistiques de bigrammes, trigrammes et quadgrammes.
- Le score lexical bilingue, dérivé des corpus, complète les n-grammes ; une pénalité de complexité adaptée à la longueur des messages limite le surapprentissage des clés longues.
- Un mot probable n'est valorisé que s'il est corroboré par la qualité lexicale du texte obtenu. La présence d'un mot isolé ne confirme pas le chiffrement.
- Les clés Vigenère périodiques sont réduites à leur période minimale ; une clé réduite à une lettre est classée comme César.
- Les hypothèses produisant le même texte clair sont fusionnées avant le calcul de la marge de confiance.

L'interface affiche jusqu'à trois hypothèses distinctes. Elle indique **« Chiffrement indéterminé »** si le message est inférieur à 50 lettres, si le meilleur score reste sous −4,5 ou si la marge entre les deux meilleures hypothèses distinctes est inférieure à 0,12. Si le texte inchangé est le meilleur candidat et atteint le seuil de qualité −4,5 avec au moins 50 lettres, le résultat est **« Texte clair — aucun chiffrement détecté »**. Ces seuils ne remplacent pas l'analyse statistique des messages courts : ils signalent son incertitude.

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
```text
.........................                                              [100%]
25 passed
```

### 8.2 Démonstration des trois algorithmes
```text
caesar        -> d├⌐tect├⌐ : caesar        | texte r├⌐cup├⌐r├⌐ : 100%
    SONTRIVIALEQUELEFEURECHAUFFENOSPIEDSOUCUITNOTRESOUPEMAISPARC
substitution  -> d├⌐tect├⌐ : substitution  | texte r├⌐cup├⌐r├⌐ : 100%
    SONTRIVIALEQUELEFEURECHAUFFENOSPIEDSOUCUITNOTRESOUPEMAISPARC
vigenere      -> d├⌐tect├⌐ : vigenere      | texte r├⌐cup├⌐r├⌐ : 100%
    SONTRIVIALEQUELEFEURECHAUFFENOSPIEDSOUCUITNOTRESOUPEMAISPARC
```

### 8.3 Détecteur : matrices de confusion
```text
=== taille 200 (100 essais par algo) ===
vrai \ pr├⌐dit         caesar  substitution      vigenere
caesar                    99             0             1
substitution               0           100             0
vigenere                   0             0           100
Langue correcte (hors Vigen├¿re) : 99/99

=== taille 500 (100 essais par algo) ===
vrai \ pr├⌐dit         caesar  substitution      vigenere
caesar                   100             0             0
substitution               0           100             0
vigenere                   0             0           100
Langue correcte (hors Vigen├¿re) : 100/100

=== taille 1000 (100 essais par algo) ===
vrai \ pr├⌐dit         caesar  substitution      vigenere
caesar                   100             0             0
substitution               0           100             0
vigenere                   0             1            99
Langue correcte (hors Vigen├¿re) : 100/100

Score moyen du meilleur d├⌐calage C├⌐sar (FR) :
  caesar        min -4.11 | max -3.84
  substitution  min -7.44 | max -6.94
```

### 8.4 Pipeline du challenge
```text
exemple_1.txt    caesar        FR  score  -3.97  PANDITSURSAROBEBLANCHEPOURLAMASQUERMITDE
exemple_2.txt    substitution  FR  score  -3.94  NEVITPASBIENCENESTPASQUESONILUNIQUENEUTC
exemple_3.txt    vigenere      FR  score  -3.88  USENPLUSRAPPROCHEDECETTEMULTITUDEFURIEUS
exemple_4.txt    caesar        EN  score  -4.13  VOYAGEILLBEGUNILLCONTINUEDLETMESQUARETHE
exemple_5.txt    substitution  EN  score  -4.24  MARINERSDIDRUNFROMHIMINATERROROFDISMAYCH
exemple_6.txt    vigenere      EN  score  -4.18  NDEDSOTHATSKYANDAIRSEEMEDVASTOUTBELLYING

R├⌐sultats : results/challenge_results.csv
```

## 9. Résultats

Chaque cellule est la moyenne sur **N = 100 essais** (clés et extraits aléatoires, graine fixe).

#### Taux de réussite (%), clair entièrement retrouvé

| lang | cipher | attack | 50 | 100 | 200 | 300 | 500 | 1000 |
|---|---|---|---|---|---|---|---|---|
| EN | caesar | chi2 | 64 | 61 | 69 | 72 | 85 | 76 |
| EN | caesar | quadgrammes | 100 | 100 | 100 | 100 | 100 | 100 |
| EN | substitution | frequences | 0 | 0 | 0 | 0 | 0 | 0 |
| EN | substitution | hill_climbing | 0 | 6 | 57 | 74 | 90 | 96 |
| EN | vigenere | chi2 | 0 | 0 | 1 | 4 | 13 | 4 |
| EN | vigenere | chi2+raffinement | 5 | 44 | 91 | 99 | 100 | 100 |
| FR | caesar | chi2 | 100 | 100 | 100 | 100 | 100 | 100 |
| FR | caesar | quadgrammes | 100 | 100 | 100 | 100 | 100 | 100 |
| FR | substitution | frequences | 0 | 0 | 0 | 0 | 0 | 0 |
| FR | substitution | hill_climbing | 1 | 16 | 70 | 87 | 98 | 100 |
| FR | vigenere | chi2 | 6 | 46 | 85 | 95 | 100 | 100 |
| FR | vigenere | chi2+raffinement | 22 | 78 | 100 | 100 | 100 | 100 |

#### Lettres correctes (%)

| lang | cipher | attack | 50 | 100 | 200 | 300 | 500 | 1000 |
|---|---|---|---|---|---|---|---|---|
| EN | caesar | chi2 | 64 | 61 | 69 | 72 | 85 | 76 |
| EN | caesar | quadgrammes | 100 | 100 | 100 | 100 | 100 | 100 |
| EN | substitution | frequences | 16 | 19 | 25 | 28 | 33 | 36 |
| EN | substitution | hill_climbing | 23 | 43 | 76 | 87 | 96 | 99 |
| EN | vigenere | chi2 | 16 | 32 | 44 | 52 | 62 | 59 |
| EN | vigenere | chi2+raffinement | 21 | 67 | 96 | 100 | 100 | 100 |
| FR | caesar | chi2 | 100 | 100 | 100 | 100 | 100 | 100 |
| FR | caesar | quadgrammes | 100 | 100 | 100 | 100 | 100 | 100 |
| FR | substitution | frequences | 26 | 27 | 30 | 32 | 36 | 40 |
| FR | substitution | hill_climbing | 37 | 69 | 94 | 99 | 100 | 100 |
| FR | vigenere | chi2 | 38 | 79 | 98 | 100 | 100 | 100 |
| FR | vigenere | chi2+raffinement | 43 | 89 | 100 | 100 | 100 | 100 |

#### Temps d'exécution moyen (s)

| lang | cipher | attack | 50 | 100 | 200 | 300 | 500 | 1000 |
|---|---|---|---|---|---|---|---|---|
| EN | caesar | chi2 | 0.001 | 0.002 | 0.002 | 0.003 | 0.005 | 0.01 |
| EN | caesar | quadgrammes | 0.001 | 0.002 | 0.003 | 0.005 | 0.008 | 0.016 |
| EN | substitution | frequences | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| EN | substitution | hill_climbing | 0.073 | 0.138 | 0.337 | 0.512 | 0.786 | 1.512 |
| EN | vigenere | chi2 | 0.006 | 0.005 | 0.006 | 0.006 | 0.007 | 0.01 |
| EN | vigenere | chi2+raffinement | 0.055 | 0.09 | 0.133 | 0.15 | 0.195 | 0.399 |
| FR | caesar | chi2 | 0.001 | 0.001 | 0.002 | 0.003 | 0.005 | 0.01 |
| FR | caesar | quadgrammes | 0.001 | 0.002 | 0.003 | 0.005 | 0.008 | 0.019 |
| FR | substitution | frequences | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| FR | substitution | hill_climbing | 0.082 | 0.146 | 0.321 | 0.487 | 0.783 | 1.575 |
| FR | vigenere | chi2 | 0.006 | 0.005 | 0.005 | 0.005 | 0.006 | 0.01 |
| FR | vigenere | chi2+raffinement | 0.047 | 0.054 | 0.046 | 0.056 | 0.076 | 0.163 |

#### Vigenère : longueur de clé exacte et succès final (%), Kasiski contre IoC

| lang | keylen | size | kasiski_ok | ioc_ok | success_kasiski | success_ioc |
|---|---|---|---|---|---|---|
| EN | 3 | 300 | 55 | 35 | 100 | 100 |
| EN | 3 | 1000 | 60 | 60 | 95 | 95 |
| EN | 6 | 300 | 50 | 80 | 85 | 100 |
| EN | 6 | 1000 | 75 | 75 | 100 | 100 |
| EN | 9 | 300 | 30 | 85 | 90 | 100 |
| EN | 9 | 1000 | 55 | 75 | 100 | 100 |
| EN | 12 | 300 | 60 | 100 | 60 | 100 |
| EN | 12 | 1000 | 100 | 100 | 100 | 100 |
| FR | 3 | 300 | 45 | 90 | 100 | 100 |
| FR | 3 | 1000 | 55 | 100 | 100 | 100 |
| FR | 6 | 300 | 45 | 100 | 85 | 100 |
| FR | 6 | 1000 | 70 | 100 | 100 | 100 |
| FR | 9 | 300 | 45 | 100 | 95 | 100 |
| FR | 9 | 1000 | 55 | 100 | 100 | 100 |
| FR | 12 | 300 | 50 | 100 | 50 | 100 |
| FR | 12 | 1000 | 100 | 100 | 100 | 100 |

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
