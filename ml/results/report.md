# Al-Fatihah question -> ayah: results

- **Train:** 252 synthetic questions (written by Claude)
- **Test:** DEV ONLY: 63 held-out synthetic questions (optimistic)
- **Best model:** C: BGE-M3 embeddings

| Model | Accuracy | Top-2 | Macro-F1 | Urdu | Roman Urdu | English | Arabic |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0: Match translations (no training) | 50.8% | 65.1% | 50.2% | 62.5% (n=24) | 26.3% (n=19) | 50.0% (n=14) | 83.3% (n=6) |
| A: TF-IDF characters | 63.5% | 77.8% | 63.3% | 66.7% (n=24) | 47.4% (n=19) | 71.4% (n=14) | 83.3% (n=6) |
| B: MiniLM embeddings | 69.8% | 76.2% | 69.8% | 79.2% (n=24) | 31.6% (n=19) | 92.9% (n=14) | 100.0% (n=6) |
| C: BGE-M3 embeddings | 82.5% | 92.1% | 82.9% | 100.0% (n=24) | 47.4% (n=19) | 92.9% (n=14) | 100.0% (n=6) |

## Where the best model gets confused (C: BGE-M3 embeddings)

| correct \ guess | Q1:1 | Q1:2 | Q1:3 | Q1:4 | Q1:5 | Q1:6 | Q1:7 | None |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Q1:1** | 6 | · | · | · | · | · | · | 1 |
| **Q1:2** | · | 6 | · | · | 1 | · | 1 | · |
| **Q1:3** | · | 2 | 6 | · | · | · | · | · |
| **Q1:4** | · | · | 1 | 7 | · | · | · | · |
| **Q1:5** | · | · | 1 | · | 6 | 1 | · | · |
| **Q1:6** | · | · | 1 | · | · | 6 | · | 1 |
| **Q1:7** | · | · | · | · | · | · | 7 | 1 |
| **None** | · | · | · | · | · | · | · | 8 |

![confusion](confusion_best.png)
