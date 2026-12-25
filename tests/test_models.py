import pickle

import numpy as np

from pol.models import EmbeddingModel, EnsembleModel, MatchModel, TfidfModel

TEXTS = [
    "guide us to the straight path", "show me the right path", "hidayat ka raasta",
    "what is mercy", "allah is merciful", "rahmat aur raham",
    "how to do wudu", "rakats in prayer", "zakat amount",
]
LABELS = ["Q1:6"] * 3 + ["Q1:3"] * 3 + ["Not in library"] * 3
KEYWORDS = ["path", "raasta", "hidayat", "mercy", "merciful", "raham", "wudu", "rakat", "zakat"]


def fake_encoder(texts):
    """Stands in for MiniLM/BGE-M3 in tests: one number per keyword."""
    v = np.array([[float(k in t.lower()) for k in KEYWORDS] for t in texts]) + 1e-3
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def _check_ranking(r):
    scores = [s for _, s in r]
    assert scores == sorted(scores, reverse=True)
    assert len({lab for lab, _ in r}) == len(r)


def test_tfidf_learns_and_ranks():
    m = TfidfModel().fit(TEXTS, LABELS)
    ranks = m.rank(["the straight path please", "is allah merciful"])
    assert ranks[0][0][0] == "Q1:6" and ranks[1][0][0] == "Q1:3"
    for r in ranks:
        _check_ranking(r)
        assert abs(sum(s for _, s in r) - 1) < 1e-6  # probabilities


def test_embedding_model_with_fake_encoder():
    m = EmbeddingModel("fake", encoder=fake_encoder, name="fake").fit(TEXTS, LABELS)
    assert m.rank(["which path"])[0][0][0] == "Q1:6"
    assert m.rank(["zakat on gold"])[0][0][0] == "Not in library"


def test_embedding_model_pickles_without_encoder():
    m = EmbeddingModel("fake", encoder=fake_encoder).fit(TEXTS, LABELS)
    copy = pickle.loads(pickle.dumps(m))
    assert copy._encoder is None and copy.encoder_name == "fake"


def test_match_model_needs_no_training_except_threshold():
    desc = {"Q1:3": "the most merciful raham", "Q1:6": "guide us to the straight path hidayat"}
    m = MatchModel(desc).fit(TEXTS, LABELS)
    assert m.rank(["straight path"])[0][0][0] == "Q1:6"
    assert m.rank(["merciful"])[0][0][0] == "Q1:3"
    assert m.threshold > 0  # learned from the "Not in library" examples
    assert m.rank(["xyz qqq"])[0][0][0] == "Not in library"  # shares nothing with any ayah
    _check_ranking(m.rank(["anything"])[0])


def test_ensemble_averages_probabilities():
    emb = EmbeddingModel("fake", encoder=fake_encoder, name="fake")
    m = EnsembleModel([emb, TfidfModel()]).fit(TEXTS, LABELS)
    r = m.rank(["the right path"])[0]
    assert r[0][0] == "Q1:6"
    _check_ranking(r)
    assert abs(sum(s for _, s in r) - 1) < 1e-6  # still probabilities after averaging
    one = emb.rank(["the right path"])[0]
    two = m.models[1].rank(["the right path"])[0]
    expected = (dict(one)["Q1:6"] + dict(two)["Q1:6"]) / 2
    assert abs(dict(r)["Q1:6"] - expected) < 1e-9


def test_not_sure_line_is_chosen_by_cross_validation():
    from pol.models import choose_min_confidence
    texts = TEXTS * 4
    labels = LABELS * 4
    t = choose_min_confidence(TfidfModel, texts, labels)
    assert 0.0 <= t <= 0.6
    assert choose_min_confidence(TfidfModel, ["a", "b"], ["Q1:1", "Q1:2"]) == 0.40  # too few
