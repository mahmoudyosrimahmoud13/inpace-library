"""Project 6 (Day 9): winners are rare. Accuracy lies, so measure with precision, recall, F1, ROC and PR curves;
then fix the imbalance with class weights, oversampling, undersampling and a better threshold."""
import warnings

import numpy as np

from hermes_data import clean, split, xy

warnings.filterwarnings("ignore")


def counts(y, yhat):
    tp = int(((yhat == 1) & (y == 1)).sum()); fp = int(((yhat == 1) & (y == 0)).sum())
    fn = int(((yhat == 0) & (y == 1)).sum()); tn = int(((yhat == 0) & (y == 0)).sum())
    return tp, fp, fn, tn


def report(name, y, yhat):
    tp, fp, fn, tn = counts(y, yhat)
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn)
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    print(f"   {name:38} TP {tp:3} FP {fp:3} FN {fn:3} TN {tn:4} | accuracy {(tp + tn) / len(y):.1%} "
          f"precision {prec:.2f} recall {rec:.2f} F1 {f1:.2f}")
    return f1


if __name__ == "__main__":
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import average_precision_score, roc_auc_score, roc_curve
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    tr, te = split(clean())
    Xtr, ytr = xy(tr)
    Xte, yte = xy(te)
    print(f"1. {ytr.sum()} winners among {len(ytr)} training products ({ytr.mean():.1%}).")
    report("always 'no'", yte, np.zeros_like(yte))

    lr = lambda **kw: make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, **kw))
    base = lr().fit(Xtr, ytr)
    p = base.predict_proba(Xte)[:, 1]
    report("logistic regression, threshold 0.5", yte, (p >= 0.5).astype(int))

    print("2. Fixes for the imbalance (same model, threshold 0.5):")
    report("class_weight='balanced'", yte, lr(class_weight="balanced").fit(Xtr, ytr).predict(Xte))
    rng = np.random.default_rng(0)
    pos, neg = np.flatnonzero(ytr == 1), np.flatnonzero(ytr == 0)
    over = np.concatenate([neg, rng.choice(pos, len(neg), replace=True)])     # copy winners until 50/50
    report("oversampling the winners", yte, lr().fit(Xtr.iloc[over], ytr[over]).predict(Xte))
    under = np.concatenate([pos, rng.choice(neg, len(pos), replace=False)])   # drop non-winners until 50/50
    report(f"undersampling ({len(under)} rows left)", yte, lr().fit(Xtr.iloc[under], ytr[under]).predict(Xte))

    print("3. Or keep the model and move the threshold (chosen on cross-validated training scores, never the test set):")
    from sklearn.model_selection import StratifiedKFold, cross_val_predict
    oof = cross_val_predict(lr(), Xtr, ytr, cv=StratifiedKFold(5, shuffle=True, random_state=0), method="predict_proba")[:, 1]
    best_t, best_f1 = 0.5, 0
    for t in np.arange(0.05, 0.8, 0.01):
        yh = (oof >= t).astype(int)
        tp, fp, fn, _ = counts(ytr, yh)
        f1 = 2 * tp / (2 * tp + fp + fn)
        if f1 > best_f1:
            best_t, best_f1 = t, f1
    report(f"threshold {best_t:.2f} (best F1 in training)", yte, (p >= best_t).astype(int))

    print(f"4. Curves on the test set: ROC AUC {roc_auc_score(yte, p):.3f}, PR AUC (average precision) "
          f"{average_precision_score(yte, p):.3f}. A random model: ROC AUC 0.5, PR AUC {yte.mean():.3f}.")
    fpr, tpr, thr = roc_curve(yte, p)
    for want in [0.5, 0.8, 0.95]:
        i = np.argmax(tpr >= want)
        print(f"   to find {want:.0%} of winners: false positive rate {fpr[i]:.1%} (threshold {thr[i]:.2f})")

    print("5. What Hermes really needs: a short list. Precision in the top k:")
    order = np.argsort(-p)
    for k in [10, 25, 50, 100]:
        print(f"   top {k:3}: {yte[order[:k]].mean():.0%} winners")
