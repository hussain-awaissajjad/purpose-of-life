# Question -> ayah: results

- **Train:** 936 synthetic questions (written by Claude), including extras: data\questions\al-fatihah-synthetic-roman-extra.csv
- **Test:** 98 questions: Set-100
- **Best model:** D: BGE-M3 + TF-IDF

| Model | Accuracy | Top-2 | Macro-F1 | Urdu | Roman Urdu | English |
| --- | --- | --- | --- | --- | --- | --- |
| A: TF-IDF characters | 91.8% | 96.9% | 73.7% | 93.9% (n=33) | 93.9% (n=33) | 87.5% (n=32) |
| C: BGE-M3 embeddings | 89.8% | 95.9% | 71.9% | 87.9% (n=33) | 87.9% (n=33) | 93.8% (n=32) |
| D: BGE-M3 + TF-IDF | 93.9% | 98.0% | 75.5% | 93.9% (n=33) | 93.9% (n=33) | 93.8% (n=32) |

## Where the best model gets confused (D: BGE-M3 + TF-IDF)

| correct \ guess | Q1:1 | Q1:2 | Q1:3 | Q1:4 | Q1:5 | Q1:6 | Q1:7 | Q112:2 | Q114:4 | None |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Q1:1** | 11 | · | 2 | · | · | · | · | · | · | · |
| **Q1:2** | · | 17 | · | · | · | · | · | · | 1 | · |
| **Q1:3** | · | · | 16 | · | · | · | · | · | · | · |
| **Q1:4** | · | · | · | 12 | · | · | · | · | · | 1 |
| **Q1:5** | · | · | · | · | 16 | · | · | 1 | · | · |
| **Q1:6** | · | · | · | · | · | 9 | · | · | · | · |
| **Q1:7** | · | · | 1 | · | · | · | 4 | · | · | · |
| **Q112:2** | · | · | · | · | · | · | · | · | · | · |
| **Q114:4** | · | · | · | · | · | · | · | · | · | · |
| **None** | · | · | · | · | · | · | · | · | · | 7 |

![confusion](confusion_best.png)
