# CryptoBench

Banc d'essai de cryptanalyse classique : César, substitution monoalphabétique et Vigenère.
Projet de Zakaria Hadhoudi et Mohamed Choubbaki (EMSI, 5e année cybersécurité).

## Contenu

- **Chiffrements** : `ciphers/` (César, substitution, Vigenère)
- **Attaques** : `attacks/` (brute force chi² et quadgrammes, fréquences, hill climbing, Kasiski, IoC, colonnes, raffinement)
- **Analyse** : `analysis/` (IoC, chi², modèle de quadgrammes, détecteur d'algorithme)
- **Benchmark** : `bench/` (temps, taux de réussite, exactitude, graphiques, étude Vigenère)
- **Challenge** : `challenge.py` (détection de l'algorithme et de la langue, puis attaque)
- **Notebook** : `notebooks/experiments.ipynb`

## Installation

    python -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install -r requirements.txt

## Corpus (non versionné)

Placer deux textes bruts dans `data/corpus/` :

- `calibration/notre_dame_fr.txt` : texte français (archive.org, Notre-Dame de Paris)
- `test/moby_dick.txt` : texte anglais (Project Gutenberg)

80 % de chaque texte sert à la calibration, 20 % au test, sans chevauchement.

## Reproduction

    python -m pytest -q                       # tests unitaires
    python demo_all.py                        # démo des 3 algorithmes
    python demo_detector.py                   # matrice de confusion du détecteur
    python -m bench.runner --n 100            # benchmark (results/benchmark.csv)
    python -m bench.vigenere_study --n 20     # Kasiski vs IoC, longueur de clé
    python -m bench.plots                     # figures dans report/figures/
    python challenge.py                       # challenge (fichiers dans data/challenge/)

## Challenge final

Copier les cryptogrammes `.txt` dans `data/challenge/` (supprimer les `exemple_*`), puis lancer
`python challenge.py`. Résultats dans `results/challenge_results.csv`.

## Résultats principaux (N=100 essais par configuration)

- Détecteur d'algorithme : 99 à 100 % (César, substitution, Vigenère).
- César : quadgrammes à 100 % dès 50 lettres ; le chi² dépend de la langue (100 % FR, 61 à 85 % EN).
- Substitution : fréquences seules 0 % ; hill climbing de 16 % (100 lettres) à 98 % (500 lettres) en FR.
- Vigenère : chi² seul faible sur textes courts ; avec raffinement quadgrammes, 100 % dès 200 lettres en FR et 300 à 500 en EN.
- Kasiski moins fiable que l'IoC pour estimer la longueur de clé, surtout à 300 lettres.

## Limites

- Un seul livre par langue.
- Chi² de César calibré sur le français.
- Kasiski peu fiable sur textes courts et clés longues (voir `results/vigenere_keylen.csv`).
- Un premier corpus « français » s'est révélé être une traduction anglaise ; corrigé, résultats relancés.
