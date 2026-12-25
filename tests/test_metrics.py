from pol.metrics import confusion_markdown, evaluate


def test_scores_on_a_known_example():
    golds = ["Q1:1", "Q1:2", "Q1:6", "Not in library"]
    ranks = [
        [("Q1:1", 0.9), ("Q1:3", 0.1)],  # right
        [("Q1:4", 0.6), ("Q1:2", 0.4)],  # wrong, but right in top 2
        [("Q1:7", 0.7), ("Q1:5", 0.3)],  # wrong
        [("Not in library", 0.8), ("Q1:1", 0.2)],  # right
    ]
    r = evaluate(golds, ranks, ["English", "Urdu", "Urdu", "English"])
    assert r["n"] == 4
    assert r["accuracy"] == 0.5
    assert r["top2"] == 0.75
    assert r["per_language"]["English"] == {"n": 2, "accuracy": 1.0}
    assert r["per_language"]["Urdu"] == {"n": 2, "accuracy": 0.0}
    labels = r["labels"]
    assert r["confusion"][labels.index("Q1:2")][labels.index("Q1:4")] == 1
    assert labels == ["Q1:1", "Q1:2", "Q1:4", "Q1:6", "Q1:7", "Not in library"]  # only seen labels
    assert "**Q1:6**" in confusion_markdown(r)
