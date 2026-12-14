import pytest

from gui import App, result_titles


class FakeWidget:
    def __init__(self, value=""):
        self.value = value
        self.options = {}
        self.index = -1

    def get(self, *args):
        return self.value

    def config(self, **options):
        self.options.update(options)

    def delete(self, *args):
        self.value = ""

    def insert(self, index, value):
        self.value = value

    def set(self, value):
        self.value = value

    def current(self, index=None):
        if index is not None:
            self.index = index
        return self.index

    def __setitem__(self, key, value):
        self.options[key] = value


def test_unconfirmed_results_are_labeled_explicitly():
    assert result_titles(True, "vigenere") == (
        "Clé candidate non confirmée :",
        "Texte candidat non confirmé :",
    )
    assert result_titles(False, "plaintext") == (
        "Clé :",
        "Texte clair (transformation identitaire) :",
    )


@pytest.mark.parametrize("text", ["ABC", "123 !"])
def test_invalid_input_clears_previous_results(monkeypatch, text):
    monkeypatch.setattr("gui.messagebox.showwarning", lambda *args: None)
    app = App.__new__(App)
    app.inp = FakeWidget(text)
    app.crib = FakeWidget()
    app.status = FakeWidget()
    app.vals = {"résultat": FakeWidget("ancien")}
    app.hyp = FakeWidget("ancienne hypothèse")
    app.hyp_choice = FakeWidget("ancienne sélection")
    app.indices = FakeWidget("anciens indices")
    app.cle = FakeWidget("ancienne clé")
    app.out = FakeWidget("ancien texte")
    app.cle_title = FakeWidget()
    app.out_title = FakeWidget()

    app.analyser()

    assert app.vals["résultat"].options["text"] == "-"
    assert app.hyp.value == ""
    assert app.hyp_choice.value == ""
    assert app.hyp_choice.options["values"] == ()
    assert app.indices.options["text"] == "-"
    assert app.cle.value == ""
    assert app.out.value == ""
    assert app.status.options["text"] == "Texte trop court"


def test_selecting_a_hypothesis_shows_its_key_and_plaintext():
    app = App.__new__(App)
    app.hyp_choice = FakeWidget()
    app.hyp_choice.current(1)
    app.current_hypotheses = [
        {
            "algo": "caesar",
            "lang": "FR",
            "key": "A",
            "plain": "XXXXXXXX",
            "score": -4.0,
        },
        {
            "algo": "vigenere",
            "lang": "FR",
            "key": "CLE",
            "plain": "BONJOURJESUISENEMSI",
            "score": -3.0,
        },
        {
            "algo": "substitution",
            "lang": "EN",
            "key": "QWERTYUIOPASDFGHJKLZXCVBNM",
            "plain": "THIRDHYPOTHESISABCD",
            "score": -5.0,
        },
    ]
    app.current_raw = "Dzrlzyt, ui ufmu pr GXWK"
    app.current_indeterminate = True
    app.current_margin = 0.5
    app.vals = {
        key: FakeWidget() for key in ("Type de chiffrement", "Langue", "Fiabilité")
    }
    app.cle_title = FakeWidget()
    app.out_title = FakeWidget()
    app.cle = FakeWidget()
    app.out = FakeWidget()

    app.select_hypothesis()

    assert app.cle_title.options["text"] == "Clé candidate non confirmée :"
    assert app.out_title.options["text"] == "Texte candidat non confirmé :"
    assert app.cle.value == "mot-clé : CLE  (longueur 3)"
    assert app.out.value == "Bonjour, je suis en EMSI"

    app.hyp_choice.current(2)
    app.select_hypothesis()

    assert app.cle.value == (
        "clair   : ABCDEFGHIJKLMNOPQRSTUVWXYZ\n"
        "chiffré : QWERTYUIOPASDFGHJKLZXCVBNM"
    )
    assert app.out.value == "Thirdhy, po thes is ABCD"
