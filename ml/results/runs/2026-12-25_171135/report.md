# Question -> ayah: results

- **Train:** 1424 synthetic questions (written by Claude), including extras: data/questions/al-fatihah-synthetic-roman-extra.csv
- **Test:** 149 questions: Tafsir test
- **Best model:** D: BGE-M3 + TF-IDF

In the app = what a person sees: below the model's 'not sure' line (chosen by cross-validation on the training questions) the app answers Not in library.

| Model | Accuracy | Top-2 | Macro-F1 | In the app | Urdu | Roman Urdu | English | Arabic |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0: Match translations (no training) | 49.0% | 58.4% | 46.9% | 49.0% | 63.9% (n=36) | 21.9% (n=32) | 47.8% (n=46) | 60.0% (n=35) |
| A: TF-IDF characters | 90.6% | 96.6% | 90.6% | 89.9% (below 0.20) | 91.7% (n=36) | 87.5% (n=32) | 89.1% (n=46) | 94.3% (n=35) |
| C: BGE-M3 embeddings | 89.3% | 98.7% | 88.3% | 88.6% (below 0.24) | 86.1% (n=36) | 81.2% (n=32) | 93.5% (n=46) | 94.3% (n=35) |
| D: BGE-M3 + TF-IDF | 91.9% | 99.3% | 91.5% | 91.9% (below 0.20) | 91.7% (n=36) | 87.5% (n=32) | 93.5% (n=46) | 94.3% (n=35) |

## Where the best model gets confused (D: BGE-M3 + TF-IDF)

| correct \ guess | Q1:1 | Q1:2 | Q1:3 | Q1:4 | Q1:5 | Q1:6 | Q1:7 | S1 | None |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Q1:1** | 19 | · | · | · | · | · | · | 1 | 1 |
| **Q1:2** | 1 | 12 | · | 1 | · | · | · | 1 | · |
| **Q1:3** | · | · | 11 | · | · | · | 1 | · | · |
| **Q1:4** | · | · | 1 | 12 | · | · | 1 | · | · |
| **Q1:5** | · | · | · | · | 15 | · | · | 2 | 1 |
| **Q1:6** | · | · | · | · | · | 15 | · | · | · |
| **Q1:7** | · | · | · | · | · | · | 19 | · | · |
| **S1** | · | · | · | · | · | · | · | 26 | 1 |
| **None** | · | · | · | · | · | · | · | · | 8 |

![confusion](confusion_best.png)
