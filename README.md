# CryptoBench

Banc d'essai de cryptanalyse classique : César, substitution monoalphabétique et Vigenère.

Projet réalisé par Zakaria Hadhoudi et Mohamed Choubbaki (EMSI, 5e année cybersécurité).

## Objectif

Concevoir un banc d'essai capable d'appliquer, comparer et sélectionner des techniques de cryptanalyse adaptées à plusieurs familles de chiffrements classiques.

## Contenu

- **Chiffrements** : César, substitution monoalphabétique, Vigenère
- **Attaques** : brute force, analyse fréquentielle, Kasiski, indice de coïncidence (IoC)
- **Métriques** : temps d'exécution, taux de réussite, qualité du texte récupéré
- **Analyse** : impact de la taille du message, limites de chaque technique
- **Challenge final** : cryptogrammes inconnus (algorithme non annoncé)

## Structure

    ciphers/     chiffrements et normalisation
    attacks/     attaques de cryptanalyse
    analysis/    outils de score (IoC, chi²)
    bench/       exécution et métriques des benchmarks
    tests/       tests unitaires
    data/        corpus, cryptogrammes, challenge
    notebooks/   expériences
    report/      rapport LaTeX

## Installation

    python -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install -r requirements.txt

## Utilisation

    python -m pytest -q
    python demo_caesar.py

## Statut

- [x] Chiffrements + tests unitaires
- [x] Attaque brute force sur César (chi² et quadgrammes)
- [x] Substitution (analyse fréquentielle, hill climbing)
- [x] Vigenère (Kasiski, IoC, analyse par colonnes, raffinement quadgrammes)
- [x] Détecteur d'algorithme (matrice de confusion)
- [x] Benchmark (temps, taux de réussite, qualité du texte)
- [ ] Graphiques
- [ ] Challenge final
- [ ] Rapport, slides, vidéo
