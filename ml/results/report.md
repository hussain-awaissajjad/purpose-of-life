# Al-Fatihah question -> ayah: results

- **Train:** 372 synthetic questions (written by Claude), including extras: data/questions/al-fatihah-synthetic-roman-extra.csv
- **Test:** 98 questions: Set-100, written separately from training
- **Best model:** D: BGE-M3 + TF-IDF

| Model | Accuracy | Top-2 | Macro-F1 | Urdu | Roman Urdu | English |
| --- | --- | --- | --- | --- | --- | --- |
| 0: Match translations (no training) | 41.8% | 62.2% | 40.9% | 63.6% (n=33) | 12.1% (n=33) | 50.0% (n=32) |
| A: TF-IDF characters | 94.9% | 96.9% | 93.7% | 93.9% (n=33) | 93.9% (n=33) | 96.9% (n=32) |
| B: MiniLM embeddings | 72.4% | 84.7% | 66.7% | 78.8% (n=33) | 54.5% (n=33) | 84.4% (n=32) |
| C: BGE-M3 embeddings | 92.9% | 98.0% | 91.6% | 90.9% (n=33) | 90.9% (n=33) | 96.9% (n=32) |
| D: BGE-M3 + TF-IDF | 95.9% | 99.0% | 95.4% | 97.0% (n=33) | 93.9% (n=33) | 96.9% (n=32) |

## Where the best model gets confused (D: BGE-M3 + TF-IDF)

| correct \ guess | Q1:1 | Q1:2 | Q1:3 | Q1:4 | Q1:5 | Q1:6 | Q1:7 | None |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Q1:1** | 11 | · | 2 | · | · | · | · | · |
| **Q1:2** | · | 17 | · | · | · | · | 1 | · |
| **Q1:3** | · | · | 16 | · | · | · | · | · |
| **Q1:4** | · | · | · | 12 | · | · | · | 1 |
| **Q1:5** | · | · | · | · | 17 | · | · | · |
| **Q1:6** | · | · | · | · | · | 9 | · | · |
| **Q1:7** | · | · | · | · | · | · | 5 | · |
| **None** | · | · | · | · | · | · | · | 7 |

![confusion](confusion_best.png)
