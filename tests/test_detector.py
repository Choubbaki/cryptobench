import random

import pytest

from analysis.detector import (
    _candidate,
    analyze_hypotheses,
    detect,
    hypothesis_margin,
    is_clear_text_hypothesis,
    merge_equivalent_hypotheses,
)
from analysis.lexicon import load_lexicon, word_lengths_from_layout
from analysis.ngrams import LanguageModel, load_clean, split
from analysis.scoring import FR
from attacks.vigenere_attack import column_chi2, length_analysis
from ciphers import caesar, substitution, vigenere
from ciphers.utils import normalize


@pytest.fixture(scope="module")
def corpus_models_and_lexicons():
    books = {
        "FR": "data/corpus/calibration/notre_dame_fr.txt",
        "EN": "data/corpus/test/moby_dick.txt",
    }
    models = {
        lang: LanguageModel(split(load_clean(path))[0])
        for lang, path in books.items()
    }
    lexicons = {lang: load_lexicon(path) for lang, path in books.items()}
    return models, lexicons


def test_vigenere_analysis_combines_kasiski_friedman_and_column_chi2():
    plain = split(load_clean("data/corpus/calibration/notre_dame_fr.txt"))[1][:900]
    cipher = vigenere.encrypt(plain, "LEMON")

    report = length_analysis(cipher, expected_ioc=0.077)

    assert 5 in report["candidates"]
    assert report["friedman"] is not None
    assert abs(report["friedman"] - 5) < 3
    assert column_chi2(cipher, 5, FR) < column_chi2(cipher, 3, FR)


def test_short_cipher_returns_three_hypotheses_but_abstains():
    french = "CECI EST UNE PHRASE EN FRANCAIS POUR CALCULER LES STATISTIQUES " * 30
    english = "THIS IS AN ENGLISH SENTENCE FOR CALCULATING LANGUAGE STATISTICS " * 30
    models = {
        "FR": LanguageModel(french),
        "EN": LanguageModel(english),
    }

    result = analyze_hypotheses("LXFOPVEF", models, random.Random(1))

    assert result["indeterminate"] is True
    assert len(result["hypotheses"]) == 3
    assert detect("LXFOPVEF", models) == ("indeterminate", None)
    degenerate = analyze_hypotheses("AAAAAAAA", models, random.Random(1))
    assert 1 < len(degenerate["hypotheses"]) <= 3
    assert len({item["plain"] for item in degenerate["hypotheses"]}) == len(
        degenerate["hypotheses"]
    )


def test_language_model_scores_bigrams_trigrams_and_quadgrams():
    model = LanguageModel("THISISALANGUAGECORPUS" * 10)

    profile = model.score_profile("THISISALANGUAGECORPUS")

    assert set(profile) == {2, 3, 4}
    assert all(isinstance(score, float) for score in profile.values())


def test_detector_uses_language_and_repeating_key_evidence():
    books = {
        "FR": "data/corpus/calibration/notre_dame_fr.txt",
        "EN": "data/corpus/test/moby_dick.txt",
    }
    models = {
        lang: LanguageModel(split(load_clean(path))[0])
        for lang, path in books.items()
    }
    plain = split(load_clean(books["FR"]))[1][2000:2600]
    samples = [
        ("caesar", caesar.encrypt(plain, 7)),
        (
            "substitution",
            substitution.encrypt(plain, substitution.random_key(random.Random(3))),
        ),
        ("vigenere", vigenere.encrypt(plain, "LEMON")),
    ]

    assert [(expected, detect(cipher, models)[0]) for expected, cipher in samples] == [
        (expected, expected) for expected, _ in samples
    ]


def test_vigenere_candidate_keys_are_canonical_and_single_letter_is_caesar():
    model = LanguageModel("THISISALANGUAGECORPUS" * 10)

    periodic = _candidate("vigenere", "EN", "ABCABC", "THIS", model)
    caesar_key = _candidate("vigenere", "EN", "RR", "THIS", model)

    assert (periodic["algo"], periodic["key"]) == ("vigenere", "ABC")
    assert (caesar_key["algo"], caesar_key["key"]) == ("caesar", "R")


def test_equivalent_hypotheses_are_merged_before_margin():
    candidates = [
        {"algo": "caesar", "key": "R", "plain": "SAME", "score": -2.0},
        {"algo": "vigenere", "key": "R", "plain": "SAME", "score": -1.99},
        {"algo": "substitution", "key": "KEY", "plain": "OTHER", "score": -3.0},
    ]

    merged = merge_equivalent_hypotheses(candidates)

    assert len(merged) == 2
    assert merged[0]["equivalent_algorithms"] == ["caesar", "vigenere"]
    assert hypothesis_margin(merged) == 1.01


def test_identity_transform_is_accepted_only_with_sufficient_text_quality():
    books = {
        "FR": "data/corpus/calibration/notre_dame_fr.txt",
        "EN": "data/corpus/test/moby_dick.txt",
    }
    models = {
        lang: LanguageModel(split(load_clean(path))[0])
        for lang, path in books.items()
    }
    plain = split(load_clean(books["FR"]))[1][:500]

    result = analyze_hypotheses(plain, models, random.Random(1))

    assert result["clear_text_confirmed"] is True
    assert result["indeterminate"] is False
    assert result["hypotheses"][0]["algo"] == "plaintext"
    assert "caesar" in result["hypotheses"][0]["equivalent_algorithms"]
    assert is_clear_text_hypothesis(
        {"algo": "plaintext", "score": -4.5}, "A" * 50
    )
    assert not is_clear_text_hypothesis(
        {"algo": "plaintext", "score": -4.5}, "A" * 49
    )


def test_short_french_vigenere_is_ranked_first_but_not_confirmed(
    corpus_models_and_lexicons,
):
    models, lexicons = corpus_models_and_lexicons
    raw = "Dzrlzyt, ui ufmu pr GXWK"
    result = analyze_hypotheses(
        normalize(raw),
        models,
        random.Random(1),
        ["BONJOUR"],
        lexicons,
        word_lengths_from_layout(raw),
    )

    best = result["hypotheses"][0]
    assert (best["algo"], best["key"], best["plain"]) == (
        "vigenere",
        "CLE",
        "BONJOURJESUISENEMSI",
    )
    assert result["indeterminate"] is True


def test_random_short_text_does_not_become_a_confirmed_hypothesis(
    corpus_models_and_lexicons,
):
    models, lexicons = corpus_models_and_lexicons
    source = random.Random(137)
    cipher = "".join(source.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(80))

    result = analyze_hypotheses(
        cipher, models, random.Random(2), (), lexicons
    )

    assert result["indeterminate"] is True


def test_unconfirmed_crib_does_not_add_lexical_bonus_or_confidence(
    corpus_models_and_lexicons,
):
    models, lexicons = corpus_models_and_lexicons
    source = random.Random(137)
    random_text = "".join(
        source.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(80)
    )
    cipher = caesar.encrypt("HELLO" + random_text[5:], 7)
    candidate = _candidate(
        "caesar",
        "EN",
        "H",
        caesar.decrypt(cipher, 7),
        models["EN"],
        method="crib",
        lexicons=lexicons,
    )

    result = analyze_hypotheses(
        cipher, models, random.Random(2), ["HELLO"], lexicons
    )

    assert candidate["lexical_score"] < 0.25
    assert candidate["crib_bonus"] == 0
    assert result["indeterminate"] is True


def test_long_vigenere_text_retains_correct_top_hypothesis(
    corpus_models_and_lexicons,
):
    models, lexicons = corpus_models_and_lexicons
    plain = split(load_clean("data/corpus/calibration/notre_dame_fr.txt"))[1][
        2000:2600
    ]
    cipher = vigenere.encrypt(plain, "LEMON")

    result = analyze_hypotheses(
        cipher, models, random.Random(3), (), lexicons
    )

    assert result["hypotheses"][0]["algo"] == "vigenere"
    assert result["hypotheses"][0]["key"] == "LEMON"
    assert result["indeterminate"] is False
