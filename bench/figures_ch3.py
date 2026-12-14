from pathlib import Path
import random
import numpy as np
import matplotlib.pyplot as plt


def index_of_coincidence(text: str) -> float:
    n = len(text)
    if n < 2:
        return 0.0
    counts = np.zeros(26, dtype=int)
    for ch in text:
        if "A" <= ch <= "Z":
            counts[ord(ch) - ord("A")] += 1
    return int(np.sum(counts * (counts - 1))) / (n * (n - 1))


def chi_squared_score(text: str, expected_probs: np.ndarray) -> float:
    n = len(text)
    if n == 0:
        return 0.0
    counts = np.zeros(26, dtype=float)
    for ch in text:
        if "A" <= ch <= "Z":
            counts[ord(ch) - ord("A")] += 1.0
    expected = n * expected_probs
    return float(np.sum(((counts - expected) ** 2) / expected))


def log_unigram_score(text: str, log_probs: np.ndarray) -> float:
    if not text:
        return 0.0
    total = 0.0
    for ch in text:
        if "A" <= ch <= "Z":
            total += float(log_probs[ord(ch) - ord("A")])
    return total / len(text)


def vigenere_encrypt(plaintext: str, key: str) -> str:
    shifts = [ord(c) - ord("A") for c in key]
    k_len = len(shifts)
    return "".join(
        chr(ord("A") + ((ord(ch) - ord("A") + shifts[i % k_len]) % 26))
        for i, ch in enumerate(plaintext)
    )


def main() -> None:
    rng = random.Random(42)
    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    weights = [
        7.64, 0.90, 3.26, 3.67, 14.72, 1.07, 0.87, 0.74, 7.53, 0.61,
        0.05, 5.46, 2.97, 7.09, 5.40, 2.52, 1.36, 6.55, 7.95, 7.24,
        6.31, 1.84, 0.05, 0.43, 0.13, 0.20,
    ]
    probs = np.array(weights, dtype=float) / np.sum(weights)
    log_probs = np.log10(np.maximum(probs, 1e-6))

    out_dir = Path("report/figures")
    out_dir.mkdir(parents=True, exist_ok=True)

    length_fixed = 500
    trials = 100
    categories = {
        "Clair / Monoalph.": [],
        "Vigenère (clé 4)": [],
        "Vigenère (clé 12)": [],
        "Aléatoire (K=26)": [],
    }
    chi2_scores = {k: [] for k in categories}
    log_scores = {k: [] for k in categories}

    for _ in range(trials):
        plain = "".join(rng.choices(alphabet, weights=weights, k=length_fixed))
        rand_txt = "".join(rng.choices(alphabet, k=length_fixed))
        key4 = "".join(rng.choices(alphabet, k=4))
        key12 = "".join(rng.choices(alphabet, k=12))

        samples = {
            "Clair / Monoalph.": plain,
            "Vigenère (clé 4)": vigenere_encrypt(plain, key4),
            "Vigenère (clé 12)": vigenere_encrypt(plain, key12),
            "Aléatoire (K=26)": rand_txt,
        }
        for label, txt in samples.items():
            categories[label].append(index_of_coincidence(txt))
            chi2_scores[label].append(chi_squared_score(txt, probs))
            log_scores[label].append(log_unigram_score(txt, log_probs))

    # 1. ch3-ioc.png
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=300)
    ax.boxplot([categories[k] for k in categories], tick_labels=list(categories.keys()), patch_artist=True)
    ax.axhline(1 / 26, linestyle="--", linewidth=1, label="Aléatoire théorique (~0,0385)")
    ax.set_ylabel("Indice de coïncidence (IoC)")
    ax.set_title(f"Indice de coïncidence selon le type de texte ({length_fixed} lettres, {trials} essais)")
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    ax.legend(loc="upper right")
    fig.tight_layout()
    fig.savefig(out_dir / "ch3-ioc.png")
    plt.close(fig)

    # 2. ch3-ioc-longueur.png
    lengths = [50, 100, 200, 350, 500, 800, 1200]
    mean_plain, mean_vig4, mean_vig12, mean_rand = [], [], [], []
    for n in lengths:
        vals_p, vals_v4, vals_v12, vals_r = [], [], [], []
        for _ in range(trials):
            p_txt = "".join(rng.choices(alphabet, weights=weights, k=n))
            r_txt = "".join(rng.choices(alphabet, k=n))
            k4 = "".join(rng.choices(alphabet, k=4))
            k12 = "".join(rng.choices(alphabet, k=12))
            vals_p.append(index_of_coincidence(p_txt))
            vals_v4.append(index_of_coincidence(vigenere_encrypt(p_txt, k4)))
            vals_v12.append(index_of_coincidence(vigenere_encrypt(p_txt, k12)))
            vals_r.append(index_of_coincidence(r_txt))
        mean_plain.append(float(np.mean(vals_p)))
        mean_vig4.append(float(np.mean(vals_v4)))
        mean_vig12.append(float(np.mean(vals_v12)))
        mean_rand.append(float(np.mean(vals_r)))

    fig2, ax2 = plt.subplots(figsize=(8, 4.5), dpi=300)
    ax2.plot(lengths, mean_plain, marker="o", label="Clair / Monoalph.")
    ax2.plot(lengths, mean_vig4, marker="s", label="Vigenère (clé 4)")
    ax2.plot(lengths, mean_vig12, marker="^", label="Vigenère (clé 12)")
    ax2.plot(lengths, mean_rand, marker="d", label="Aléatoire (K=26)")
    ax2.axhline(1 / 26, linestyle="--", linewidth=1, label="Aléatoire théorique (~0,0385)")
    ax2.set_xlabel("Longueur du texte (nombre de lettres)")
    ax2.set_ylabel("IoC moyen")
    ax2.set_title(f"Évolution de l'IoC selon la longueur ({trials} essais par taille)")
    ax2.grid(True, linestyle=":", alpha=0.6)
    ax2.legend(loc="best")
    fig2.tight_layout()
    fig2.savefig(out_dir / "ch3-ioc-longueur.png")
    plt.close(fig2)

    # 3. ch3-scores.png
    fig3, (ax_chi, ax_log) = plt.subplots(1, 2, figsize=(10, 4.5), dpi=300)
    labels = list(categories.keys())
    ax_chi.boxplot([chi2_scores[k] for k in labels], tick_labels=labels, patch_artist=True)
    ax_chi.set_title("Score du $\\chi^2$ (plus faible = plus proche)")
    ax_chi.set_ylabel("Statistique $\\chi^2$")
    ax_chi.tick_params(axis="x", rotation=20)
    ax_chi.grid(axis="y", linestyle=":", alpha=0.6)

    ax_log.boxplot([log_scores[k] for k in labels], tick_labels=labels, patch_artist=True)
    ax_log.set_title("Score log-fréquences moyen")
    ax_log.set_ylabel("Log-score moyen / lettre")
    ax_log.tick_params(axis="x", rotation=20)
    ax_log.grid(axis="y", linestyle=":", alpha=0.6)

    fig3.tight_layout()
    fig3.savefig(out_dir / "ch3-scores.png")
    plt.close(fig3)


if __name__ == "__main__":
    main()
