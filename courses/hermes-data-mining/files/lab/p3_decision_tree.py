"""Project 3 (Days 3-4): a decision tree from scratch (Hunt's algorithm with Gini), then overfitting, cross-validation
and a grid search with scikit-learn. The question: which products will be winners?"""
import numpy as np

from hermes_data import clean, split, xy


def gini(y):
    if len(y) == 0:
        return 0.0
    p = y.mean()
    return 1 - p ** 2 - (1 - p) ** 2


def best_split(X, y, min_leaf):
    """Try every feature and every threshold (midpoints of sorted values); keep the lowest weighted Gini."""
    best = (gini(y), None, None)
    n = len(y)
    for j in range(X.shape[1]):
        order = np.argsort(X[:, j])
        xs, ys = X[order, j], y[order]
        left_pos = np.cumsum(ys)                  # winners on the left of each cut, in one pass
        for i in range(min_leaf, n - min_leaf):
            if xs[i] == xs[i - 1]:
                continue
            nl, nr = i, n - i
            pl, pr = left_pos[i - 1] / nl, (left_pos[-1] - left_pos[i - 1]) / nr
            g = nl / n * (1 - pl ** 2 - (1 - pl) ** 2) + nr / n * (1 - pr ** 2 - (1 - pr) ** 2)
            if g < best[0] - 1e-12:
                best = (g, j, (xs[i] + xs[i - 1]) / 2)
    return best


def grow(X, y, depth, max_depth, min_leaf=20):
    """Hunt's algorithm: stop when the node is pure or small or deep enough; otherwise split and repeat."""
    node = {"n": len(y), "p": float(y.mean())}
    if depth == max_depth or y.min() == y.max() or len(y) < 2 * min_leaf:
        return node
    g, j, t = best_split(X, y, min_leaf)
    if j is None:
        return node
    m = X[:, j] <= t
    node.update(j=j, t=t, gain=gini(y) - g, left=grow(X[m], y[m], depth + 1, max_depth, min_leaf),
                right=grow(X[~m], y[~m], depth + 1, max_depth, min_leaf))
    return node


def predict_p(node, x):
    while "j" in node:
        node = node["left"] if x[node["j"]] <= node["t"] else node["right"]
    return node["p"]


def show(node, names, pad="", label=""):
    if "j" not in node:
        print(f"{pad}{label}{node['p']:.0%} winners ({node['n']} products)")
        return
    print(f"{pad}{label}{names[node['j']]} <= {node['t']:.2f}?  (Gini drops by {node['gain']:.4f})")
    show(node["left"], names, pad + "    ", "yes -> ")
    show(node["right"], names, pad + "    ", "no  -> ")


if __name__ == "__main__":
    tr, te = split(clean())
    Xtr, ytr = xy(tr)
    Xte, yte = xy(te)
    names = list(Xtr.columns)
    tree = grow(Xtr.to_numpy(), ytr, 0, max_depth=3)
    print("1. A depth-3 tree from scratch (read it as rules):")
    show(tree, names, "   ")

    p = np.array([predict_p(tree, x) for x in Xte.to_numpy()])
    top = np.argsort(-p)[:50]
    print(f"2. Its 50 highest-scored test products hold {yte[top].sum()} winners "
          f"({yte[top].mean():.0%}, against {yte.mean():.1%} if you picked at random)")

    from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_val_score
    from sklearn.tree import DecisionTreeClassifier, export_text
    print("3. Overfitting: error on the training set and the test set as the tree grows")
    for d in [1, 2, 3, 4, 6, 8, 12, 20, None]:
        m = DecisionTreeClassifier(max_depth=d, random_state=0).fit(Xtr, ytr)
        print(f"   depth {str(d):>4}: {m.get_n_leaves():4} leaves  train error {1 - m.score(Xtr, ytr):6.2%}"
              f"  test error {1 - m.score(Xte, yte):6.2%}")

    cv = StratifiedKFold(5, shuffle=True, random_state=0)
    grid = GridSearchCV(DecisionTreeClassifier(random_state=0),
                        {"max_depth": [2, 3, 4, 5, 6, 8], "min_samples_leaf": [5, 20, 50],
                         "criterion": ["gini", "entropy"]},
                        scoring="roc_auc", cv=cv).fit(Xtr, ytr)
    print(f"4. Grid search with 5-fold stratified cross-validation (scored by ROC AUC): best {grid.best_params_}, "
          f"AUC {grid.best_score_:.3f}")
    from sklearn.metrics import roc_auc_score
    best = grid.best_estimator_
    print(f"   on the untouched test set: AUC {roc_auc_score(yte, best.predict_proba(Xte)[:, 1]):.3f}")
    scores = cross_val_score(DecisionTreeClassifier(random_state=0), Xtr, ytr, cv=cv, scoring="roc_auc")
    print(f"   a fully grown tree for comparison: AUC {scores.mean():.3f} (+/- {scores.std():.3f})")
    imp = sorted(zip(names, best.feature_importances_), key=lambda t: -t[1])[:5]
    print("5. What the best tree leans on:", ", ".join(f"{n} {v:.2f}" for n, v in imp))
