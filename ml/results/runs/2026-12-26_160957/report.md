# Question -> ayah: results

- **Train:** 1989 synthetic questions (written by Claude)
- **Test:** 98 questions: Set-100
- **Best model:** A: TF-IDF characters

In the app = what a person sees: below the model's 'not sure' line (chosen by cross-validation on the training questions) the app answers Not in library.

| Model | Accuracy | Top-2 | Macro-F1 | In the app | Urdu | Roman Urdu | English |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A: TF-IDF characters | 96.9% | 100.0% | 95.7% | 96.9% (below 0.16) | 97.0% (n=33) | 97.0% (n=33) | 96.9% (n=32) |
| D: BGE-M3 + TF-IDF | 94.9% | 98.0% | 94.1% | 93.9% (below 0.18) | 100.0% (n=33) | 87.9% (n=33) | 96.9% (n=32) |

## Where the best model gets confused (A: TF-IDF characters)

| correct \ guess | Q1:1 | Q1:2 | Q1:3 | Q1:4 | Q1:5 | Q1:6 | Q1:7 | S1 | None |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Q1:1** | 12 | · | 1 | · | · | · | · | · | · |
| **Q1:2** | · | 18 | · | · | · | · | · | · | · |
| **Q1:3** | · | · | 15 | · | · | · | · | 1 | · |
| **Q1:4** | · | · | · | 13 | · | · | · | · | · |
| **Q1:5** | · | · | · | · | 17 | · | · | · | · |
| **Q1:6** | · | 1 | · | · | · | 8 | · | · | · |
| **Q1:7** | · | · | · | · | · | · | 5 | · | · |
| **S1** | · | · | · | · | · | · | · | 2 | · |
| **None** | · | · | · | · | · | · | · | · | 5 |

![confusion](confusion_best.png)
