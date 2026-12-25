"""Scores for question -> ayah models: accuracy, top-2, macro-F1, per language, confusion."""

from __future__ import annotations

from collections import defaultdict

from sklearn.metrics import confusion_matrix, f1_score

from pol.questions import LABELS, NOT_IN_LIBRARY


def evaluate(golds: list[str], ranks: list[list[tuple[str, float]]], languages: list[str],
             min_confidence: float | None = None) -> dict:
    """Compare each model ranking with the correct answer.

    accuracy   the first guess is right
    top2       the right answer is in the first two guesses
    macro_f1   F1 averaged over labels, so a rare ayah counts as much as a common one
    in_app     what the app really shows: below min_confidence the answer is "Not in library"
    """
    top1 = [r[0][0] for r in ranks]
    top2 = [[label for label, _ in r[:2]] for r in ranks]
    n = len(golds)
    present = [lab for lab in LABELS if lab in set(golds) | set(top1)]

    per_lang: dict[str, list[int]] = defaultdict(lambda: [0, 0])  # language -> [right, total]
    for gold, guess, lang in zip(golds, top1, languages, strict=True):
        per_lang[lang][0] += int(gold == guess)
        per_lang[lang][1] += 1

    shown = [lab if min_confidence is None or sc >= min_confidence else NOT_IN_LIBRARY
             for lab, sc in (r[0] for r in ranks)]
    return {
        "n": n,
        "accuracy": sum(g == t for g, t in zip(golds, top1, strict=True)) / n,
        "in_app": sum(g == s for g, s in zip(golds, shown, strict=True)) / n,
        "min_confidence": min_confidence,
        "top2": sum(g in t for g, t in zip(golds, top2, strict=True)) / n,
        "macro_f1": float(f1_score(golds, top1, labels=present, average="macro", zero_division=0)),
        "per_language": {k: {"n": v[1], "accuracy": v[0] / v[1]} for k, v in per_lang.items()},
        "confusion": confusion_matrix(golds, top1, labels=present).tolist(),
        "labels": present,
    }


def confusion_markdown(result: dict) -> str:
    """Rows = correct answer, columns = model's guess."""
    labels = result["labels"]
    short = [lab.replace("Not in library", "None") for lab in labels]
    lines = ["| correct \\ guess | " + " | ".join(short) + " |",
             "| --- |" + " --- |" * len(labels)]
    for lab, row in zip(short, result["confusion"], strict=True):
        lines.append(f"| **{lab}** | " + " | ".join(str(x) if x else "·" for x in row) + " |")
    return "\n".join(lines)


def plot_confusion(result: dict, path: str, title: str) -> None:
    """Save the confusion matrix as a PNG for the slides."""
    import matplotlib

    matplotlib.use("Agg")  # draw to a file, no window
    import matplotlib.pyplot as plt

    labels = [lab.replace("Not in library", "None") for lab in result["labels"]]
    size = max(7, 0.42 * len(labels) + 2)
    fig, ax = plt.subplots(figsize=(size, size * 0.86))
    im = ax.imshow(result["confusion"], cmap="Greens")
    ax.set_xticks(range(len(labels)), labels, rotation=45, ha="right")
    ax.set_yticks(range(len(labels)), labels)
    ax.set_xlabel("Model's guess")
    ax.set_ylabel("Correct answer")
    ax.set_title(title)
    for i, row in enumerate(result["confusion"]):
        for j, v in enumerate(row):
            if v:
                ax.text(j, i, v, ha="center", va="center", color="white" if v > 5 else "black")
    fig.colorbar(im, ax=ax, shrink=0.8)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
