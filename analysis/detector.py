import random
import math

from analysis.scoring import FR, LANGUAGE_FREQUENCIES, ioc
from attacks.substitution_attack import attack as substitution_attack
from attacks.vigenere_attack import (
    column_chi2,
    kasiski,
    length_analysis,
    recover_key,
    refine_key,
)
from ciphers import caesar, vigenere


def caesar_best(cipher: str, model):
    """Return the best Caesar shift and its normalized quadgram score."""
    best_k = max(range(26), key=lambda k: model.score(caesar.decrypt(cipher, k)))
    return best_k, model.score(caesar.decrypt(cipher, best_k)) / max(1, len(cipher) - 3)


def _candidate(algo, lang, key, plain, model, method="stat", note="",
               lexicons=None, word_lengths=None):
    if algo == "vigenere":
        key = vigenere.reduce_key(key)
        if len(key) == 1:
            algo = "caesar"
    profile = model.score_profile(plain)
    lexical_model = (lexicons or {}).get(lang)
    lexical_score = (
        lexical_model.score(plain, word_lengths) if lexical_model else 0.0
    )
    lexical_weight = 0.9 * min(1.0, 100 / max(1, len(plain)))
    key_bits = {
        "plaintext": 0.0,
        "caesar": math.log2(26),
        "substitution": math.lgamma(27) / math.log(2),
        "vigenere": len(key) * math.log2(26),
    }.get(algo, 0.0)
    complexity_penalty = math.log10(2) * key_bits / max(1, len(plain))
    if algo == "vigenere":
        observations_per_key_letter = len(plain) / max(1, len(key))
        complexity_penalty *= max(1.0, 8 / observations_per_key_letter)
    crib_bonus = (
        0.35 * lexical_score
        if method == "crib" and lexical_score >= 0.25
        else 0.0
    )
    score = (
        0.2 * profile[2]
        + 0.3 * profile[3]
        + 0.5 * profile[4]
        + lexical_weight * lexical_score
        + crib_bonus
        - complexity_penalty
    )
    return {
        "algo": algo,
        "lang": lang,
        "key": key,
        "plain": plain,
        "score": score,
        "profile": profile,
        "lexical_score": lexical_score,
        "lexical_weight": lexical_weight,
        "complexity_penalty": complexity_penalty,
        "crib_bonus": crib_bonus,
        "method": method,
        "note": note,
    }


def merge_equivalent_hypotheses(hypotheses):
    """Merge candidates that produce the same plaintext before comparing scores."""
    groups = {}
    for hypothesis in hypotheses:
        plaintext = hypothesis["plain"]
        group = groups.get(plaintext)
        if group is None:
            groups[plaintext] = {
                "best": dict(hypothesis),
                "algorithms": {hypothesis["algo"]},
            }
            continue

        group["algorithms"].add(hypothesis["algo"])
        current = group["best"]
        candidate_rank = (
            hypothesis["score"],
            hypothesis["algo"] == "plaintext",
        )
        current_rank = (current["score"], current["algo"] == "plaintext")
        if candidate_rank > current_rank:
            group["best"] = dict(hypothesis)

    merged = []
    for group in groups.values():
        best = group["best"]
        best["equivalent_algorithms"] = sorted(group["algorithms"])
        merged.append(best)
    return sorted(merged, key=lambda result: result["score"], reverse=True)


def hypothesis_margin(hypotheses):
    if len(hypotheses) < 2:
        return 0.0
    return hypotheses[0]["score"] - hypotheses[1]["score"]


def is_clear_text_hypothesis(hypothesis, text):
    return (
        hypothesis["algo"] == "plaintext"
        and len(text) >= 50
        and hypothesis["score"] >= -4.5
    )


def _best_caesar(cipher, models, lexicons, word_lengths):
    candidates = []
    for lang, model in models.items():
        key = max(
            range(26),
            key=lambda shift: model.combined_score(caesar.decrypt(cipher, shift)),
        )
        key_text = chr(65 + key)
        candidates.append(
            _candidate(
                "caesar", lang, key_text, caesar.decrypt(cipher, key), model,
                lexicons=lexicons, word_lengths=word_lengths,
            )
        )
    return max(candidates, key=lambda result: result["score"])


def _best_plaintext(cipher, models, lexicons, word_lengths):
    candidates = [
        _candidate(
            "plaintext", lang, "", cipher, model,
            lexicons=lexicons, word_lengths=word_lengths,
        )
        for lang, model in models.items()
    ]
    return max(candidates, key=lambda result: result["score"])


def _best_substitution(cipher, models, rng, lexicons, word_lengths):
    candidates = []
    restarts = 4 if len(cipher) < 100 else 8
    for lang, model in models.items():
        key, plain, _ = substitution_attack(
            cipher, model, restarts=restarts, rng=rng
        )
        candidates.append(
            _candidate(
                "substitution", lang, key, plain, model,
                lexicons=lexicons, word_lengths=word_lengths,
            )
        )
    return max(candidates, key=lambda result: result["score"])


def _best_vigenere(cipher, models, length_reports, lexicons, word_lengths):
    candidates = []
    for lang, model in models.items():
        freqs = LANGUAGE_FREQUENCIES.get(lang, FR)
        analysis = length_reports[lang]
        trials = []
        for length in analysis["candidates"]:
            key = recover_key(cipher, length, freqs)
            plain = vigenere.decrypt(cipher, key)
            note = "clé constante, équivalente à César" if len(set(key)) == 1 else ""
            trials.append(
                _candidate(
                    "vigenere", lang, key, plain, model, note=note,
                    lexicons=lexicons, word_lengths=word_lengths,
                )
            )
        trials.sort(key=lambda result: result["score"], reverse=True)

        for trial in trials[:3]:
            key = refine_key(cipher, trial["key"], model)
            plain = vigenere.decrypt(cipher, key)
            candidates.append(
                _candidate(
                    "vigenere", lang, key, plain, model,
                    lexicons=lexicons, word_lengths=word_lengths,
                )
            )

    return max(candidates, key=lambda result: result["score"]) if candidates else None


def _metrics(cipher, models, length_reports):
    report = {
        "ioc": ioc(cipher),
        "kasiski": next(iter(length_reports.values()))["kasiski"],
        "friedman": {},
        "columns": {},
    }
    for lang in models:
        analysis = length_reports[lang]
        report["friedman"][lang] = analysis["friedman"]
        freqs = LANGUAGE_FREQUENCIES.get(lang, FR)
        report["columns"][lang] = [
            {
                "length": length,
                "ioc": value,
                "chi2": column_chi2(cipher, length, freqs),
            }
            for length, value in analysis["column_ioc"][:3]
        ]
    return report


def analyze_hypotheses(cipher: str, models: dict, rng=None, cribs=(),
                       lexicons=None, word_lengths=None):
    """Rank the best Caesar, substitution, and Vigenere hypotheses."""
    rng = rng or random.Random(0)
    lexicons = lexicons or {}
    kasiski_scores = kasiski(cipher, max_len=20)
    length_reports = {
        lang: length_analysis(
            cipher,
            expected_ioc=0.077 if lang == "FR" else 0.067,
            kasiski_scores=kasiski_scores,
        )
        for lang in models
    }
    hypotheses = [
        _best_plaintext(cipher, models, lexicons, word_lengths),
        _best_caesar(cipher, models, lexicons, word_lengths),
        _best_substitution(cipher, models, rng, lexicons, word_lengths),
    ]
    vigenere_result = _best_vigenere(
        cipher, models, length_reports, lexicons, word_lengths
    )
    if vigenere_result is not None:
        hypotheses.append(vigenere_result)

    if cribs:
        from attacks.crib_attack import crib_attack

        hit = crib_attack(cipher, cribs)
        if hit is not None:
            crib, position, key, plain = hit
            lang = max(
                models,
                key=lambda name: models[name].combined_score(plain),
            )
            note = f"mot probable {crib} à la position {position + 1}"
            key = vigenere.reduce_key(key)
            algo = "caesar" if len(key) == 1 else "vigenere"
            hypotheses.append(
                _candidate(
                    algo, lang, key, plain, models[lang],
                    method="crib", note=note,
                    lexicons=lexicons, word_lengths=word_lengths,
                )
            )

    best_by_algo = {}
    for hypothesis in hypotheses:
        current = best_by_algo.get(hypothesis["algo"])
        if current is None or hypothesis["score"] > current["score"]:
            best_by_algo[hypothesis["algo"]] = hypothesis

    ranked = merge_equivalent_hypotheses(best_by_algo.values())
    metrics = _metrics(cipher, models, length_reports)
    margin = hypothesis_margin(ranked)
    clear_text_confirmed = is_clear_text_hypothesis(ranked[0], cipher)
    indeterminate = not clear_text_confirmed and (
        len(cipher) < 50 or ranked[0]["score"] < -4.5 or margin < 0.12
    )
    return {
        "hypotheses": ranked[:3],
        "indeterminate": indeterminate,
        "clear_text_confirmed": clear_text_confirmed,
        "metrics": metrics,
        "margin": margin,
    }


def detect(cipher: str, models: dict, ioc_threshold: float = 0.055,
           caesar_threshold: float = -5.5):
    """Classify with language scores and repeating-key evidence, not IoC alone."""
    if len(cipher) < 20:
        return "indeterminate", None

    best_lang, best_score = None, float("-inf")
    for lang, model in models.items():
        _, score = caesar_best(cipher, model)
        if score > best_score:
            best_lang, best_score = lang, score

    if best_score > caesar_threshold:
        return "caesar", best_lang

    repeated_key_evidence = False
    for lang, model in models.items():
        expected_ioc = 0.077 if lang == "FR" else 0.067
        analysis = length_analysis(cipher, expected_ioc=expected_ioc)
        estimate = analysis["friedman"]
        if estimate is None or estimate < 1.5:
            continue
        freqs = LANGUAGE_FREQUENCIES.get(lang, FR)
        for length in analysis["candidates"]:
            if length < 2:
                continue
            key = recover_key(cipher, length, freqs)
            plain = vigenere.decrypt(cipher, key)
            score = model.combined_score(plain) - 0.08 * (length - 1)
            ioc_support = dict(analysis["column_ioc"]).get(length, 0.0)
            kasiski_support = any(
                candidate == length for candidate, _ in analysis["kasiski"]
            )
            if score > best_score and (
                ioc_support >= ioc_threshold or kasiski_support
            ):
                repeated_key_evidence = True

    if repeated_key_evidence:
        return "vigenere", None
    return "substitution", best_lang
