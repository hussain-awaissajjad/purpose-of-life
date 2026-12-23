# Al-Fatihah question -> ayah: results

- **Train:** 312 synthetic questions (written by Claude), including extras: data/questions/al-fatihah-synthetic-roman-extra.csv
- **Test:** DEV ONLY: 63 held-out synthetic questions (optimistic)
- **Best model:** D: BGE-M3 + TF-IDF

| Model | Accuracy | Top-2 | Macro-F1 | Urdu | Roman Urdu | English | Arabic |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0: Match translations (no training) | 50.8% | 61.9% | 50.6% | 62.5% (n=24) | 26.3% (n=19) | 50.0% (n=14) | 83.3% (n=6) |
| A: TF-IDF characters | 71.4% | 87.3% | 71.8% | 66.7% (n=24) | 73.7% (n=19) | 71.4% (n=14) | 83.3% (n=6) |
| B: MiniLM embeddings | 66.7% | 82.5% | 66.7% | 79.2% (n=24) | 21.1% (n=19) | 92.9% (n=14) | 100.0% (n=6) |
| C: BGE-M3 embeddings | 88.9% | 93.7% | 89.2% | 100.0% (n=24) | 68.4% (n=19) | 92.9% (n=14) | 100.0% (n=6) |
| D: BGE-M3 + TF-IDF | 90.5% | 95.2% | 90.7% | 95.8% (n=24) | 78.9% (n=19) | 92.9% (n=14) | 100.0% (n=6) |

## Where the best model gets confused (D: BGE-M3 + TF-IDF)

| correct \ guess | Q1:1 | Q1:2 | Q1:3 | Q1:4 | Q1:5 | Q1:6 | Q1:7 | None |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Q1:1** | 6 | · | · | · | · | · | · | 1 |
| **Q1:2** | · | 7 | · | · | · | · | 1 | · |
| **Q1:3** | · | 1 | 7 | · | · | · | · | · |
| **Q1:4** | · | · | 1 | 7 | · | · | · | · |
| **Q1:5** | · | · | · | · | 8 | · | · | · |
| **Q1:6** | · | · | 1 | · | · | 7 | · | · |
| **Q1:7** | · | · | · | · | · | · | 7 | 1 |
| **None** | · | · | · | · | · | · | · | 8 |

![confusion](confusion_best.png)
