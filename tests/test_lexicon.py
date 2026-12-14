from analysis.lexicon import LexicalModel, word_lengths_from_layout


def test_known_words_are_scored_from_dictionary_and_layout():
    lexicon = LexicalModel(["BONJOUR", "JE", "SUIS", "EN"])

    known = lexicon.score("BONJOURJESUISEN", (7, 2, 4, 2))
    unknown = lexicon.score("QZXWVTRPLMNKJH", (7, 2, 4, 1))

    assert known > unknown


def test_layout_ignores_artificial_five_letter_grouping():
    assert word_lengths_from_layout("BONJO URJES UISEN EM") == ()
