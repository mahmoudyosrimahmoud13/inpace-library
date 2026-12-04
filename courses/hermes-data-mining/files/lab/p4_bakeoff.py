"""Project 4 (Days 5-7): the other classifiers. Nearest neighbours and naive Bayes by hand, then a bake-off of every
classifier in the slides with 5-fold cross-validation, plus regularization and ensembles."""
import warnings

import numpy as np
import pandas as pd

from hermes_data import clean, split, xy


def knn_scores(Xtr, ytr, Xte, k):
    """Share of winners among the k nearest training products (Euclidean distance)."""
    d = ((Xte[:, None, :] - Xtr[None, :, :]) ** 2).sum(-1)
    near = np.argpartition(d, k, axis=1)[:, :k]
    return ytr[near].mean(1)


def top50(y, s):
    return int(y[np.argsort(-s)[:50]].sum())


if __name__ == "__main__":
    from sklearn.metrics import roc_auc_score
    tr, te = split(clean())
    Xtr, ytr = xy(tr)
    Xte, yte = xy(te)

    # 1. kNN needs scaled features: otherwise price and growth (big numbers) drown out margin and ratings.
    mu, sd = Xtr.mean(), Xtr.std().replace(0, 1)
    Ztr, Zte = ((Xtr - mu) / sd).to_numpy(), ((Xte - mu) / sd).to_numpy()
    print("1. kNN from scratch (AUC on the test set; winners in the top 50):")
    for k in [1, 5, 15, 45]:
        s_raw = knn_scores(Xtr.to_numpy(), ytr, Xte.to_numpy(), k)
        s = knn_scores(Ztr, ytr, Zte, k)
        print(f"   k={k:2}: unscaled AUC {roc_auc_score(yte, s_raw):.3f}   scaled AUC {roc_auc_score(yte, s):.3f}"
              f"   top 50: {top50(yte, s)}")

    # 2. Naive Bayes by hand on three binned features, with the Laplace estimate.
    b = lambda d: pd.DataFrame({"growth": pd.cut(d["review_growth"], [-99, 10, 30, 999], labels=["low", "mid", "high"]),
                                "crowd": pd.cut(d["top3_share"], [0, .4, .6, 1], labels=["open", "mixed", "crowded"]),
                                "claims": d["claims_ok"].map({1: "true", 0: "false"})})
    Btr = b(tr)
    prior = {c: (ytr == c).mean() for c in (0, 1)}
    print(f"2. Naive Bayes by hand. Prior P(winner) = {prior[1]:.3f}")
    probe = {"growth": "high", "crowd": "open", "claims": "true"}
    post = {}
    for c in (0, 1):
        rows = Btr[ytr == c]
        like = 1.0
        for col, v in probe.items():
            k = Btr[col].nunique()
            p = ((rows[col] == v).sum() + 1) / (len(rows) + k)      # Laplace: never exactly 0
            like *= p
            print(f"   P({col}={v} | winner={c}) = {p:.3f}")
        post[c] = prior[c] * like
    print(f"   -> P(winner | high growth, open market, claims true) = {post[1] / (post[0] + post[1]):.2f}")
    real = tr[(Btr["growth"] == "high") & (Btr["crowd"] == "open") & (Btr["claims"] == "true")]["winner"]
    print(f"   (the real share in the training data: {real.mean():.2f} of {len(real)} products)")

    # 3. The bake-off.
    from sklearn.ensemble import AdaBoostClassifier, BaggingClassifier, RandomForestClassifier
    from sklearn.linear_model import LogisticRegression, Perceptron
    from sklearn.model_selection import StratifiedKFold, cross_validate
    from sklearn.naive_bayes import GaussianNB
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.svm import SVC
    from sklearn.tree import DecisionTreeClassifier
    models = {
        "kNN (k=25)": make_pipeline(StandardScaler(), KNeighborsClassifier(25)),
        "naive Bayes": GaussianNB(),
        "perceptron": make_pipeline(StandardScaler(), Perceptron(random_state=0)),
        "logistic regression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)),
        "linear SVM": make_pipeline(StandardScaler(), SVC(kernel="linear", C=0.1)),
        "RBF SVM": make_pipeline(StandardScaler(), SVC(kernel="rbf", C=1, gamma="scale")),
        "decision tree (depth 6)": DecisionTreeClassifier(max_depth=6, min_samples_leaf=20, random_state=0),
        "bagging (50 trees)": BaggingClassifier(DecisionTreeClassifier(), n_estimators=50, random_state=0),
        "random forest": RandomForestClassifier(300, min_samples_leaf=3, random_state=0, n_jobs=-1),
        "AdaBoost": AdaBoostClassifier(n_estimators=200, random_state=0),
    }
    cv = StratifiedKFold(5, shuffle=True, random_state=0)
    print("3. The bake-off: 5-fold cross-validation on the training set")
    print("   model                     accuracy   AUC (train)  AUC (cv)")
    for name, m in models.items():
        r = cross_validate(m, Xtr, ytr, cv=cv, scoring={"acc": "accuracy", "auc": "roc_auc"}, return_train_score=True)
        print(f"   {name:24} {r['test_acc'].mean():7.1%}    {r['train_auc'].mean():.3f}        {r['test_auc'].mean():.3f}")

    # 4. Regularization: L1 sets weights to exactly 0, L2 shrinks them all.
    print("4. Logistic regression, strong regularization (C = 0.02):")
    warnings.filterwarnings("ignore", module="sklearn")   # newer scikit-learn renames 'penalty'; this works on both
    for pen in ["l1", "l2"]:
        m = make_pipeline(StandardScaler(), LogisticRegression(penalty=pen, C=0.02, solver="liblinear")).fit(Xtr, ytr)
        w = m[-1].coef_[0]
        print(f"   {pen}: {int((np.abs(w) < 1e-6).sum())} of {len(w)} weights are exactly 0; test AUC "
              f"{roc_auc_score(yte, m.predict_proba(Xte)[:, 1]):.3f}; biggest: "
              + ", ".join(f"{Xtr.columns[i]} {w[i]:+.2f}" for i in np.argsort(-np.abs(w))[:3]))
