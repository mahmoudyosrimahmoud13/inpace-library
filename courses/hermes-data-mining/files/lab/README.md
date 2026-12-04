# Hermes lab

The running project of the inPace course "Hermes: data mining for product research". Hermes watches thousands of
products and picks a short list of 5 to 10 worth selling, told as a story. Each project adds one data mining idea,
and the last one runs the whole of Hermes.

```bash
pip install numpy pandas scikit-learn
python p1_know_your_data.py
```

The data is made by `hermes_data.py` every time you run a project (the same numbers every time, so yours match the
lessons). It's simulated, not anyone's real sales: no download needed.

| File | Day | What it adds |
|---|---|---|
| `hermes_data.py` | | 4,000 products, 15,000 store orders, and the cleaning steps |
| `p1_know_your_data.py` | 1 | Attribute types and what's wrong with the data |
| `p2_prepare_and_compare.py` | 2 | Cleaning, transforming, PCA, similarity and correlation |
| `p3_decision_tree.py` | 3-4 | A decision tree from scratch, overfitting, cross-validation, grid search |
| `p4_bakeoff.py` | 5-7 | kNN and naive Bayes by hand, then every classifier side by side, regularization, ensembles |
| `p5_neural_net.py` | 8 | A neural network with backpropagation from scratch, then deeper ones |
| `p6_imbalance.py` | 9 | Winners are rare: better measures, resampling, thresholds |
| `p7_niches.py` | 10-11 | Market niches with k-means, hierarchical clustering and DBSCAN |
| `p8_bundles.py` | 12 | Bundles from orders with Apriori and the right measures |
| `p9_hermes_shortlist.py` | 13 | The whole of Hermes: score, filter, spread, bundle, tell the story |

Each project takes a few seconds (project 4 about 20). Tested with Python 3.11 (scikit-learn 1.3) and Python 3.13
(scikit-learn 1.9). Older scikit-learn versions can change a number or two (AdaBoost most).
