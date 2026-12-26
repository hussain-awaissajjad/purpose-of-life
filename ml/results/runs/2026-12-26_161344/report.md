# Question -> ayah: results

- **Train:** 1991 synthetic questions (written by Claude)
- **Test:** 63 questions: Bayan test
- **Best model:** A: TF-IDF characters

In the app = what a person sees: below the model's 'not sure' line (chosen by cross-validation on the training questions) the app answers Not in library.

| Model | Accuracy | Top-2 | Macro-F1 | In the app | Urdu | Roman Urdu | English | Arabic |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A: TF-IDF characters | 87.3% | 96.8% | 88.3% | 87.3% (below 0.16) | 80.0% (n=15) | 100.0% (n=17) | 81.0% (n=21) | 90.0% (n=10) |
| D: BGE-M3 + TF-IDF | 85.7% | 92.1% | 84.3% | 85.7% (below 0.18) | 73.3% (n=15) | 94.1% (n=17) | 85.7% (n=21) | 90.0% (n=10) |

## Where the best model gets confused (A: TF-IDF characters)

| correct \ guess | Q1:1 | Q1:2 | Q1:3 | Q1:4 | Q1:5 | Q1:6 | Q1:7 | S1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Q1:1** | 10 | · | 1 | · | · | · | · | · |
| **Q1:2** | · | 3 | · | · | · | · | · | · |
| **Q1:3** | · | · | 3 | · | · | · | · | · |
| **Q1:4** | · | · | · | 2 | · | · | · | · |
| **Q1:5** | · | · | · | · | 5 | · | · | 1 |
| **Q1:6** | · | · | · | · | · | 5 | · | · |
| **Q1:7** | · | · | · | · | · | · | 6 | · |
| **S1** | 1 | 1 | 1 | · | 2 | · | 1 | 21 |

![confusion](confusion_best.png)
