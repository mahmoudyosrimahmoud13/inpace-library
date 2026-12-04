"""Project 5 (Day 8): a neural network from scratch. One hidden layer, forward pass, backpropagation, cross-entropy
loss, ReLU against sigmoid, then dropout-style regularization in scikit-learn's MLP."""
import warnings

import numpy as np

from hermes_data import clean, split, xy


def sigmoid(z):
    return 1 / (1 + np.exp(-np.clip(z, -500, 500)))


def train(X, y, hidden=16, act="relu", lr=0.1, epochs=400, seed=0):
    rng = np.random.default_rng(seed)
    n = X.shape[1]
    W1 = rng.normal(0, np.sqrt(2 / n), (n, hidden)); b1 = np.zeros(hidden)      # He initialization
    W2 = rng.normal(0, np.sqrt(1 / hidden), (hidden, 1)); b2 = np.zeros(1)
    f = (lambda z: np.maximum(z, 0)) if act == "relu" else sigmoid
    df = (lambda z, a: (z > 0).astype(float)) if act == "relu" else (lambda z, a: a * (1 - a))
    losses, first_layer_grad = [], []
    for _ in range(epochs):
        z1 = X @ W1 + b1; a1 = f(z1)                    # forward
        p = sigmoid(a1 @ W2 + b2).ravel()
        losses.append(-np.mean(y * np.log(p + 1e-12) + (1 - y) * np.log(1 - p + 1e-12)))
        d2 = (p - y)[:, None] / len(y)                  # backward: dLoss/dz2 for sigmoid + cross-entropy
        gW2 = a1.T @ d2; gb2 = d2.sum(0)
        d1 = (d2 @ W2.T) * df(z1, a1)                   # the chain rule, one layer back
        gW1 = X.T @ d1; gb1 = d1.sum(0)
        first_layer_grad.append(np.abs(gW1).mean())
        W2 -= lr * gW2; b2 -= lr * gb2; W1 -= lr * gW1; b1 -= lr * gb1
    return (W1, b1, W2, b2, f), losses, first_layer_grad


def predict(model, X):
    W1, b1, W2, b2, f = model
    return sigmoid(f(X @ W1 + b1) @ W2 + b2).ravel()


if __name__ == "__main__":
    from sklearn.metrics import roc_auc_score
    tr, te = split(clean())
    Xtr, ytr = xy(tr)
    Xte, yte = xy(te)
    mu, sd = Xtr.mean(), Xtr.std().replace(0, 1)
    Ztr, Zte = ((Xtr - mu) / sd).to_numpy(), ((Xte - mu) / sd).to_numpy()

    print("1. One hidden layer of 16, trained from scratch with backpropagation (400 full-batch steps):")
    for act in ["sigmoid", "relu"]:
        model, loss, g = train(Ztr, ytr.astype(float), act=act)
        print(f"   {act:7}: loss {loss[0]:.3f} -> {loss[99]:.3f} (step 100) -> {loss[-1]:.3f}; "
              f"first-layer gradient size at the start {g[0]:.5f}; test AUC {roc_auc_score(yte, predict(model, Zte)):.3f}")

    print("2. Deeper and wider, from scratch is slow: scikit-learn's MLP (Adam, L2 penalty alpha)")
    from sklearn.neural_network import MLPClassifier
    warnings.filterwarnings("ignore")
    for layers, alpha in [((64, 64), 0.0), ((64, 64), 1.0), ((256, 256, 256), 0.0), ((256, 256, 256), 3.0)]:
        m = MLPClassifier(layers, alpha=alpha, max_iter=600, random_state=0).fit(Ztr, ytr)
        tr_auc = roc_auc_score(ytr, m.predict_proba(Ztr)[:, 1])
        te_auc = roc_auc_score(yte, m.predict_proba(Zte)[:, 1])
        print(f"   layers {str(layers):16} L2 alpha {alpha:3}: train AUC {tr_auc:.3f}  test AUC {te_auc:.3f}")
    m = MLPClassifier((64, 64), alpha=1.0, early_stopping=True, validation_fraction=0.15, max_iter=600,
                      random_state=0).fit(Ztr, ytr)
    print(f"3. With early stopping (15% held out to watch): stopped after {m.n_iter_} epochs, "
          f"test AUC {roc_auc_score(yte, m.predict_proba(Zte)[:, 1]):.3f}")
