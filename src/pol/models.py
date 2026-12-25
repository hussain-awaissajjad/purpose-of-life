"""Question -> ayah models for the Al-Fatihah demo.

Every model has the same two methods:
    fit(texts, labels)  learns from labelled questions
    rank(texts)         returns, for each question, [(label, score), ...] best first

Model 0  MatchModel      no training: compares the question with each ayah's translation
Model A  TfidfModel      character n-grams + logistic regression (fast, no download)
Model B  EmbeddingModel  multilingual MiniLM sentence embeddings + logistic regression
Model C  EmbeddingModel  BGE-M3 sentence embeddings + logistic regression
Model D  EnsembleModel   C and A together: their probabilities are averaged

The models only ever output a label such as "Q1:6". The app then pastes that ayah's exact
text from the library, so no model can write or change Qur'an text.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import cache

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from pol.questions import NOT_IN_LIBRARY
from pol.textnorm import normalize

Ranking = list[tuple[str, float]]
Encoder = Callable[[list[str]], np.ndarray]

MINILM = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
BGE_M3 = "BAAI/bge-m3"


def _sorted(classes: Sequence[str], scores: Sequence[float]) -> Ranking:
    pairs = [(str(c), float(s)) for c, s in zip(classes, scores, strict=True)]
    return sorted(pairs, key=lambda p: p[1], reverse=True)


def _char_tfidf() -> TfidfVectorizer:
    # char_wb = character pieces inside word boundaries, 2 to 5 letters long.
    # Pieces like "hida", "ہدای" and "rahm" survive spelling differences and work for all
    # four languages, including Roman Urdu, where spelling is never fixed.
    return TfidfVectorizer(
        analyzer="char_wb", ngram_range=(2, 5), preprocessor=normalize, sublinear_tf=True
    )


@cache  # load each model once per run, even if several models use it
def sentence_transformer_encoder(model_name: str) -> Encoder:
    """Load a sentence-transformers model (downloads once, then cached) as an encoder."""
    from sentence_transformers import (
        SentenceTransformer,  # optional dependency: pip install -e ".[ml]"
    )

    model = SentenceTransformer(model_name)

    def encode(texts: list[str]) -> np.ndarray:
        return model.encode(
            texts, batch_size=32, normalize_embeddings=True, show_progress_bar=False
        )

    return _remembering(encode)


def _remembering(encode: Encoder) -> Encoder:
    """Encode each distinct text once per run (cross-validation asks for the same texts again)."""
    memo: dict[str, np.ndarray] = {}

    def wrapped(texts: list[str]) -> np.ndarray:
        todo = list(dict.fromkeys(t for t in texts if t not in memo))
        if todo:
            memo.update(zip(todo, encode(todo), strict=True))
        return np.stack([memo[t] for t in texts])

    return wrapped


def choose_min_confidence(make_model: Callable[[], object], texts: list[str],
                          labels: list[str], folds: int = 5, seed: int = 0) -> float:
    """Pick the confidence below which the app says "Not in library", from TRAINING data only.

    Cross-validation: train on 4/5 of the questions, answer the other 1/5, and see which
    threshold would have given the most right answers (a wrong ayah and a wrongly refused
    question both count as wrong). With 27 labels the probabilities are spread out, so a fixed
    0.40 refused many questions the model had right. The test set is never used here.
    """
    import warnings

    from sklearn.model_selection import StratifiedKFold

    x = np.array(texts, dtype=object)
    y = np.array(labels)
    if np.unique(y, return_counts=True)[1].max() < folds:
        return 0.40  # far too few questions to cross-validate: keep the old fixed line
    grid = np.round(np.arange(0.0, 0.61, 0.02), 2)
    right = np.zeros(len(grid))
    with warnings.catch_warnings():  # a label with fewer questions than folds is fine here
        warnings.simplefilter("ignore", UserWarning)
        splits = list(StratifiedKFold(folds, shuffle=True, random_state=seed).split(x, y))
    for a, b in splits:
        model = make_model()
        model.fit(list(x[a]), list(y[a]))
        for ranking, gold in zip(model.rank(list(x[b])), y[b], strict=True):
            label, score = ranking[0]
            right += [(label if score >= t else NOT_IN_LIBRARY) == gold for t in grid]
    best = right.max()
    return float(max(t for t, r in zip(grid, right, strict=True) if r == best))  # cautious tie


class TfidfModel:
    """Model A: character TF-IDF + logistic regression."""

    name = "A: TF-IDF characters"

    def __init__(self) -> None:
        self.pipe = Pipeline([
            ("tfidf", _char_tfidf()),
            # class_weight="balanced" stops the bigger "Not in library" class from dominating.
            ("clf", LogisticRegression(max_iter=3000, C=10, class_weight="balanced")),
        ])

    def fit(self, texts: list[str], labels: list[str]) -> TfidfModel:
        self.pipe.fit(texts, labels)
        return self

    def rank(self, texts: list[str]) -> list[Ranking]:
        probs = self.pipe.predict_proba(texts)
        return [_sorted(self.pipe.classes_, p) for p in probs]


class EmbeddingModel:
    """Models B and C: a pretrained multilingual encoder + logistic regression.

    The encoder turns each question into a vector of numbers that captures its meaning, in any
    language. Only the small classifier on top is trained on our questions.
    """

    def __init__(self, encoder_name: str, encoder: Encoder | None = None, name: str = "") -> None:
        self.encoder_name = encoder_name
        self._encoder = encoder
        self.name = name or f"embeddings: {encoder_name}"
        self.clf = LogisticRegression(max_iter=3000, C=10, class_weight="balanced")

    @property
    def encoder(self) -> Encoder:
        if self._encoder is None:  # loaded only when first needed, and again after load_model
            self._encoder = sentence_transformer_encoder(self.encoder_name)
        return self._encoder

    def fit(self, texts: list[str], labels: list[str]) -> EmbeddingModel:
        self.clf.fit(self.encoder(list(texts)), labels)
        return self

    def rank(self, texts: list[str]) -> list[Ranking]:
        probs = self.clf.predict_proba(self.encoder(list(texts)))
        return [_sorted(self.clf.classes_, p) for p in probs]

    def __getstate__(self) -> dict:  # save the classifier, not the big encoder
        state = self.__dict__.copy()
        state["_encoder"] = None
        return state


class EnsembleModel:
    """Model D: averages the probabilities of several trained models.

    BGE-M3 understands meaning across languages; TF-IDF catches spelling patterns, which
    matters for Roman Urdu where nobody spells the same way. Averaging lets each cover the
    other's weak spot. Weights are equal on purpose: tuning them on the test set would
    make the score dishonest.
    """

    def __init__(self, models: list, name: str = "D: ensemble") -> None:
        self.models = models
        self.name = name

    def fit(self, texts: list[str], labels: list[str]) -> EnsembleModel:
        for m in self.models:
            m.fit(texts, labels)
        return self

    def rank(self, texts: list[str]) -> list[Ranking]:
        totals: list[dict[str, float]] = [{} for _ in texts]
        for m in self.models:
            for i, ranking in enumerate(m.rank(texts)):
                for label, score in ranking:
                    totals[i][label] = totals[i].get(label, 0.0) + score / len(self.models)
        return [_sorted(list(t), list(t.values())) for t in totals]


class MatchModel:
    """Model 0: no training. Scores each ayah by how similar its translation is to the question.

    `descriptions` maps each ayah label to the text that describes it (English + Urdu
    translation, and the Arabic if available). The only thing fit() chooses is the threshold:
    when even the best ayah scores below it, the answer is "Not in library".
    """

    name = "0: Match translations (no training)"

    def __init__(self, descriptions: dict[str, str], encoder: Encoder | None = None) -> None:
        self.labels = list(descriptions)
        self.encoder = encoder
        texts = [descriptions[k] for k in self.labels]
        if encoder is None:
            self.vectorizer = _char_tfidf().fit(texts)
            self.desc = self.vectorizer.transform(texts)
        else:
            self.vectorizer = None
            self.desc = np.asarray(encoder(texts))
        self.threshold = 0.0

    def _similarity(self, texts: list[str]) -> np.ndarray:
        if self.encoder is None:
            q = self.vectorizer.transform(texts)
            return (q @ self.desc.T).toarray()  # TF-IDF rows are unit length: dot = cosine
        q = np.asarray(self.encoder(list(texts)))
        return q @ self.desc.T

    def fit(self, texts: list[str], labels: list[str]) -> MatchModel:
        sims = self._similarity(texts)
        best = sims.max(axis=1)
        top = [self.labels[i] for i in sims.argmax(axis=1)]
        gold = np.array(labels)

        def accuracy(t: float) -> float:
            pred = np.where(best < t, NOT_IN_LIBRARY, top)
            return float((pred == gold).mean())

        grid = np.round(np.arange(0.0, 1.0, 0.01), 2)
        self.threshold = float(max(grid, key=accuracy))
        return self

    def rank(self, texts: list[str]) -> list[Ranking]:
        sims = self._similarity(texts)
        # "Not in library" competes with the threshold as its score.
        labels = self.labels + [NOT_IN_LIBRARY]
        return [_sorted(labels, list(row) + [self.threshold]) for row in sims]


def save_model(model: object, path: str) -> None:
    joblib.dump(model, path)


def load_model(path: str) -> object:
    return joblib.load(path)
