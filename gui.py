import queue
import random
import threading
import tkinter as tk
from tkinter import ttk, messagebox

from analysis.ngrams import load_clean, split, LanguageModel
from analysis.detector import analyze_hypotheses
from analysis.lexicon import load_lexicon, word_lengths_from_layout
from analysis.scoring import ioc
from ciphers import caesar, substitution, vigenere
from ciphers.utils import normalize, ALPHA
from attacks.crib_attack import CRIBS

BOOKS = {"FR": "data/corpus/calibration/notre_dame_fr.txt",
         "EN": "data/corpus/test/moby_dick.txt"}
NOMS = {"caesar": "César", "substitution": "Substitution monoalphabétique",
        "vigenere": "Vigenère",
        "plaintext": "Texte clair — aucun chiffrement détecté"}
LANGUES = {"FR": "Français", "EN": "Anglais"}
GREEN, BLUE, GRAY, ORANGE = "#1F6B3A", "#2B3A8C", "#555555", "#B35A00"
Q = queue.Queue()


def reformat(original, plain):
    """Remet espaces, ponctuation et majuscules de la phrase d'origine."""
    out, i = [], 0
    for ch in original:
        d = normalize(ch)
        if len(d) == 1 and i < len(plain):
            out.append(plain[i].lower() if ch.islower() else plain[i])
            i += 1
        else:
            out.append(ch)
    return "".join(out) if i == len(plain) else plain


def result_titles(indeterminate, algo):
    if indeterminate:
        return "Clé candidate non confirmée :", "Texte candidat non confirmé :"
    if algo == "plaintext":
        return "Clé :", "Texte clair (transformation identitaire) :"
    return "Clé retrouvée :", "Texte déchiffré :"


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("CryptoBench - Détection et déchiffrement")
        self.geometry("900x920")
        self.minsize(760, 800)
        self.models, self.tests = {}, {}
        self.lexicons = {}
        self.current_hypotheses = []
        self.current_raw = ""
        self.current_indeterminate = True
        self.current_margin = 0.0
        self.rng = random.Random()
        self.build()
        self.after(100, self.poll)
        threading.Thread(target=self.load, daemon=True).start()

    def build(self):
        head = tk.Frame(self, bg=GREEN)
        head.pack(fill="x")
        tk.Label(head, text="CryptoBench", bg=GREEN, fg="white",
                 font=("Segoe UI", 20, "bold")).pack(pady=(10, 0))
        tk.Label(head, text="Détection du chiffrement et déchiffrement automatique",
                 bg=GREEN, fg="white", font=("Segoe UI", 11)).pack(pady=(0, 10))

        body = tk.Frame(self, padx=16, pady=10)
        body.pack(fill="both", expand=True)

        tk.Label(body, text="1. Phrase chiffrée (espaces et ponctuation conservés à l'affichage)",
                 font=("Segoe UI", 11, "bold"), fg=BLUE).pack(anchor="w")
        self.inp = tk.Text(body, height=5, wrap="word", font=("Consolas", 11))
        self.inp.pack(fill="x", pady=(4, 6))

        row = tk.Frame(body)
        row.pack(fill="x", pady=(0, 6))
        tk.Label(row, text="Mot probable (optionnel, utile pour les phrases courtes) :",
                 fg=GRAY).pack(side="left")
        self.crib = tk.Entry(row, width=20, font=("Consolas", 11))
        self.crib.pack(side="left", padx=6)

        bar = tk.Frame(body)
        bar.pack(fill="x")
        self.btn = ttk.Button(bar, text="Analyser", command=self.analyser, state="disabled")
        self.btn.pack(side="left")
        ttk.Button(bar, text="Générer un exemple", command=self.exemple).pack(side="left", padx=8)
        ttk.Button(bar, text="Effacer", command=self.effacer).pack(side="left")
        self.status = tk.Label(bar, text="Chargement des modèles de langue...", fg=GRAY)
        self.status.pack(side="right")

        tk.Label(body, text="2. Résultat", font=("Segoe UI", 11, "bold"),
                 fg=BLUE).pack(anchor="w", pady=(12, 4))
        grid = tk.Frame(body)
        grid.pack(fill="x")
        self.vals = {}
        for i, nom in enumerate(["Type de chiffrement", "Langue", "Fiabilité",
                                 "Longueur / IoC"]):
            tk.Label(grid, text=nom + " :", font=("Segoe UI", 10, "bold"),
                     anchor="w", width=20).grid(row=i, column=0, sticky="nw", pady=2)
            v = tk.Label(grid, text="-", font=("Segoe UI", 11), anchor="w",
                         justify="left", fg=GREEN, wraplength=640)
            v.grid(row=i, column=1, sticky="w")
            self.vals[nom] = v

        tk.Label(body, text="Trois meilleures hypothèses :",
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(8, 0))
        self.hyp = tk.Text(body, height=4, wrap="word", font=("Consolas", 9),
                           bg="#f4f4f4", state="disabled")
        self.hyp.pack(fill="x", pady=(2, 4))

        select_row = tk.Frame(body)
        select_row.pack(fill="x", pady=(0, 4))
        tk.Label(select_row, text="Consulter l'hypothèse :",
                 font=("Segoe UI", 9, "bold")).pack(side="left")
        self.hyp_choice = ttk.Combobox(select_row, state="readonly", width=64)
        self.hyp_choice.pack(side="left", padx=6)
        self.hyp_choice.bind("<<ComboboxSelected>>", self.select_hypothesis)

        tk.Label(body, text="Indices statistiques :", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.indices = tk.Label(body, text="-", justify="left", anchor="w",
                                wraplength=850, fg=GRAY)
        self.indices.pack(fill="x", pady=(2, 6))

        self.cle_title = tk.Label(body, text="Clé retrouvée :",
                                  font=("Segoe UI", 10, "bold"))
        self.cle_title.pack(anchor="w", pady=(8, 0))
        self.cle = tk.Text(body, height=3, wrap="none", font=("Consolas", 10),
                           bg="#f4f4f4", state="disabled")
        self.cle.pack(fill="x", pady=(2, 8))

        self.out_title = tk.Label(body, text="Texte déchiffré :",
                                  font=("Segoe UI", 10, "bold"))
        self.out_title.pack(anchor="w")
        self.out = tk.Text(body, height=7, wrap="word", font=("Consolas", 13),
                           bg="#eef6ef", state="disabled")
        self.out.pack(fill="both", expand=True, pady=(2, 6))
        ttk.Button(body, text="Copier le texte", command=self.copier).pack(anchor="e")

    def poll(self):
        while not Q.empty():
            Q.get()()
        self.after(100, self.poll)

    def load(self):
        try:
            for lang, path in BOOKS.items():
                train, test = split(load_clean(path))
                self.models[lang] = LanguageModel(train)
                self.tests[lang] = test
                self.lexicons[lang] = load_lexicon(path)
            Q.put(self.ready)
        except Exception as e:
            Q.put(lambda e=e: self.status.config(text="Erreur : " + str(e), fg="red"))

    def ready(self):
        self.btn.config(state="normal")
        self.status.config(text="Prêt", fg=GREEN)

    def exemple(self):
        if not self.tests:
            return
        lang = self.rng.choice(["FR", "EN"])
        t = self.tests[lang]
        s = self.rng.randrange(len(t) - 300)
        plain = t[s:s + 300]
        algo = self.rng.choice(["caesar", "substitution", "vigenere"])
        if algo == "caesar":
            c = caesar.encrypt(plain, caesar.random_key(self.rng))
        elif algo == "substitution":
            c = substitution.encrypt(plain, substitution.random_key(self.rng))
        else:
            c = vigenere.encrypt(plain, vigenere.random_key(self.rng.randint(4, 8), self.rng))
        self.inp.delete("1.0", "end")
        self.inp.insert("1.0", " ".join(c[i:i + 5] for i in range(0, len(c), 5)))

    def effacer(self):
        self.inp.delete("1.0", "end")
        self.crib.delete(0, "end")
        self.clear_results()

    def clear_results(self):
        for v in self.vals.values():
            v.config(text="-")
        self.fill(self.hyp, "")
        self.hyp_choice["values"] = ()
        self.hyp_choice.set("")
        self.current_hypotheses = []
        self.current_raw = ""
        self.current_indeterminate = True
        self.current_margin = 0.0
        self.indices.config(text="-")
        self.fill(self.cle, "")
        self.fill(self.out, "")
        self.cle_title.config(text="Clé retrouvée :")
        self.out_title.config(text="Texte déchiffré :")

    def copier(self):
        self.clipboard_clear()
        self.clipboard_append(self.out.get("1.0", "end").strip())

    @staticmethod
    def fill(widget, text):
        widget.config(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", text)
        widget.config(state="disabled")

    def analyser(self):
        raw = self.inp.get("1.0", "end").strip()
        cipher = normalize(raw)
        if len(cipher) < 8:
            self.clear_results()
            self.status.config(text="Texte trop court", fg=ORANGE)
            messagebox.showwarning("Texte trop court",
                                   "Saisis au moins 8 lettres (idéalement 100 ou plus).")
            return
        extra = self.crib.get().strip()
        self.btn.config(state="disabled")
        self.status.config(text="Analyse en cours...", fg=BLUE)

        def work():
            try:
                cribs = ([extra] if extra else []) + CRIBS
                if not extra and len(cipher) >= 150:
                    cribs = ()
                res = analyze_hypotheses(
                    cipher,
                    self.models,
                    self.rng,
                    cribs,
                    lexicons=self.lexicons,
                    word_lengths=word_lengths_from_layout(raw),
                )
                Q.put(lambda: self.show(raw, cipher, res))
            except Exception as e:
                Q.put(lambda e=e: self.erreur(e))
        threading.Thread(target=work, daemon=True).start()

    def erreur(self, e):
        self.btn.config(state="normal")
        self.status.config(text="Erreur", fg="red")
        messagebox.showerror("Erreur", str(e))

    def show(self, raw, cipher, res):
        n = len(cipher)
        hypotheses = res["hypotheses"]
        self.vals["Longueur / IoC"].config(text=f"{n} lettres  /  IoC = {ioc(cipher):.4f}")

        lines = []
        for rank, hypothesis in enumerate(hypotheses, 1):
            profile = hypothesis["profile"]
            detail = (
                f"{rank}. {NOMS[hypothesis['algo']]} / "
                f"{LANGUES[hypothesis['lang']]} — score {hypothesis['score']:.2f} "
                f"(bi {profile[2]:.2f}, tri {profile[3]:.2f}, "
                f"quad {profile[4]:.2f}, lex {hypothesis['lexical_score']:.2f})"
            )
            if hypothesis["algo"] == "plaintext":
                detail += "; transformation identitaire"
            elif hypothesis["algo"] == "caesar":
                detail += f"; décalage {ALPHA.index(hypothesis['key'])}"
            else:
                detail += f"; clé {hypothesis['key']}"
            if hypothesis["note"]:
                detail += f"; {hypothesis['note']}"
            equivalents = [
                NOMS[algo] for algo in hypothesis["equivalent_algorithms"]
                if algo != hypothesis["algo"]
            ]
            if equivalents:
                detail += "; équivalent à " + ", ".join(equivalents)
            lines.append(detail)
        self.fill(self.hyp, "\n".join(lines))
        self.indices.config(text=self.format_metrics(res["metrics"]))
        self.current_hypotheses = hypotheses
        self.current_raw = raw
        self.current_indeterminate = res["indeterminate"]
        self.current_margin = res["margin"]
        choices = [
            f"{rank}. {NOMS[hypothesis['algo']]} / {LANGUES[hypothesis['lang']]} "
            f"(score {hypothesis['score']:.2f})"
            for rank, hypothesis in enumerate(hypotheses, 1)
        ]
        self.hyp_choice["values"] = choices
        if choices:
            self.hyp_choice.current(0)
            self.display_hypothesis(0)
        self.btn.config(state="normal")
        self.status.config(text="Terminé", fg=GREEN)

    def select_hypothesis(self, event=None):
        index = self.hyp_choice.current()
        if 0 <= index < len(self.current_hypotheses):
            self.display_hypothesis(index)

    def display_hypothesis(self, index):
        hypothesis = self.current_hypotheses[index]
        algo = hypothesis["algo"]
        if self.current_indeterminate:
            self.vals["Type de chiffrement"].config(text="Chiffrement indéterminé")
            reliability = f"Hypothèse {index + 1} non confirmée"
            reliable = False
        else:
            self.vals["Type de chiffrement"].config(text=NOMS[algo])
            reliability = (
                "Texte clair confirmé"
                if algo == "plaintext"
                else f"Hypothèse classée {index + 1}"
            )
            reliable = True
        self.vals["Langue"].config(
            text=LANGUES[hypothesis["lang"]]
            + (" (estimée)" if len(normalize(self.current_raw)) < 100 else "")
        )
        self.vals["Fiabilité"].config(
            text=(
                f"{reliability} (score {hypothesis['score']:.2f}, "
                f"marge {self.current_margin:.2f})"
            ),
            fg=GREEN if reliable else ORANGE,
        )
        key_title, plain_title = result_titles(self.current_indeterminate, algo)
        self.cle_title.config(text=key_title)
        self.out_title.config(text=plain_title)
        if algo == "plaintext":
            key = "Aucune clé — texte inchangé"
        elif algo == "caesar":
            key = (
                f"décalage de {ALPHA.index(hypothesis['key'])} positions "
                f"(lettre clé : {hypothesis['key']})"
            )
        elif algo == "substitution":
            key = "clair   : " + ALPHA + "\nchiffré : " + hypothesis["key"]
        else:
            key = (
                f"mot-clé : {hypothesis['key']}  "
                f"(longueur {len(hypothesis['key'])})"
            )
        self.fill(self.cle, key)
        self.fill(self.out, reformat(self.current_raw, hypothesis["plain"]))

    @staticmethod
    def format_metrics(metrics):
        kasiski = ", ".join(
            f"{length}({votes})" for length, votes in metrics["kasiski"]
        ) or "aucun répétat"
        friedman = ", ".join(
            f"{LANGUES[lang]} {estimate:.1f}"
            for lang, estimate in metrics["friedman"].items()
            if estimate is not None
        ) or "indisponible (texte court)"
        columns = []
        for lang, values in metrics["columns"].items():
            if values:
                best = values[0]
                columns.append(
                    f"{LANGUES[lang]} m={best['length']} "
                    f"(IoC col. {best['ioc']:.3f}, χ²/lettre {best['chi2']:.2f})"
                )
        column_text = "; ".join(columns) or "analyse par colonnes indisponible"
        return (
            f"Kasiski (m:votes) : {kasiski} | Friedman (longueur estimée) : "
            f"{friedman}\nMeilleures colonnes : {column_text}"
        )


if __name__ == "__main__":
    App().mainloop()
