import sys
import pathlib
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

src = sys.argv[1] if len(sys.argv) > 1 else "results/benchmark.csv"
out = pathlib.Path("report/figures")
out.mkdir(parents=True, exist_ok=True)
df = pd.read_csv(src)

METRICS = {"success": "Taux de réussite", "accuracy": "Lettres correctes",
           "time": "Temps (s)"}

for cipher in df["cipher"].unique():
    for metric, label in METRICS.items():
        fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
        for ax, lang in zip(axes, ["FR", "EN"]):
            sub = df[(df.cipher == cipher) & (df.lang == lang)]
            for attack, g in sub.groupby("attack"):
                m = g.groupby("size")[metric].mean()
                ax.plot(m.index, m.values, marker="o", label=attack)
            ax.set_title(f"{cipher} - {lang}")
            ax.set_xlabel("Taille du message (lettres)")
            ax.set_xscale("log")
            ax.grid(alpha=0.3)
            if metric == "time":
                ax.set_yscale("log")
        axes[0].set_ylabel(label)
        axes[1].legend()
        fig.tight_layout()
        fig.savefig(out / f"{cipher}_{metric}.png", dpi=150)
        plt.close(fig)
print("Figures écrites dans", out)
