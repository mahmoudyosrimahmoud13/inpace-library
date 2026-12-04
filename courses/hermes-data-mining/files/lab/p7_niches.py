"""Project 7 (Days 10-11): find market niches with clustering. K-means from scratch with k-means++, choosing k with
SSE and the silhouette, then hierarchical clustering and DBSCAN, and how to judge any clustering."""
import warnings

import numpy as np
import pandas as pd

from hermes_data import clean

warnings.filterwarnings("ignore")
COLS = ["price", "log_reviews", "review_growth", "log_sellers", "top3_share", "margin", "ads_tiktok_growth"]


def kmeans(X, k, seed=0, plus=True, steps=100):
    rng = np.random.default_rng(seed)
    if plus:   # k-means++: each new centre is picked far from the ones already chosen
        C = [X[rng.integers(len(X))]]
        for _ in range(k - 1):
            d = np.min(((X[:, None, :] - np.array(C)[None]) ** 2).sum(-1), axis=1)
            C.append(X[rng.choice(len(X), p=d / d.sum())])
        C = np.array(C)
    else:      # plain random starting points
        C = X[rng.choice(len(X), k, replace=False)]
    for _ in range(steps):
        lab = np.argmin(((X[:, None, :] - C[None]) ** 2).sum(-1), axis=1)
        newC = np.array([X[lab == j].mean(0) if (lab == j).any() else C[j] for j in range(k)])
        if np.allclose(newC, C):
            break
        C = newC
    sse = float(((X - C[lab]) ** 2).sum())
    return lab, C, sse


if __name__ == "__main__":
    from sklearn.cluster import DBSCAN, AgglomerativeClustering
    from sklearn.metrics import adjusted_rand_score, silhouette_score
    df = clean()
    X = ((df[COLS] - df[COLS].mean()) / df[COLS].std()).to_numpy()

    print("1. Random starts vs k-means++ (k = 5, ten different seeds, SSE: lower is tighter):")
    for plus in [False, True]:
        s = [kmeans(X, 5, seed, plus)[2] for seed in range(10)]
        print(f"   {'k-means++' if plus else 'random':9}: best {min(s):8.0f}  worst {max(s):8.0f}")

    print("2. Choosing k: SSE always falls; the silhouette peaks")
    for k in range(2, 9):
        lab, _, sse = kmeans(X, k)
        print(f"   k={k}: SSE {sse:7.0f}   silhouette {silhouette_score(X, lab, sample_size=2000, random_state=0):.3f}")

    k = 4
    lab, C, _ = kmeans(X, k)
    df["niche"] = lab
    print(f"3. The {k} niches (centres back in real units) and their share of winners:")
    prof = df.groupby("niche").agg(products=("product_id", "size"), price=("price", "median"),
                                   reviews=("reviews", "median"), growth=("review_growth", "median"),
                                   sellers=("sellers", "median"), top3=("top3_share", "median"),
                                   margin=("margin", "median"), tiktok=("ads_tiktok_growth", "median"),
                                   winners=("winner", "mean"))
    print(prof.round(2).to_string().replace("\n", "\n   ").join(["   ", ""]))

    print("4. Hierarchical clustering on a sample of 1,500 (it needs all pairwise distances), cut into 4 clusters:")
    idx = np.random.default_rng(0).choice(len(X), 1500, replace=False)
    for link in ["single", "complete", "average", "ward"]:
        h = AgglomerativeClustering(4, linkage=link).fit_predict(X[idx])
        sizes = sorted(np.bincount(h).tolist(), reverse=True)
        print(f"   {link:8}: cluster sizes {sizes}; agreement with k-means (adjusted Rand) "
              f"{adjusted_rand_score(lab[idx], h):.2f}")

    print("5. DBSCAN: dense regions are clusters, the rest is noise. Choosing eps from the 10th-neighbour distance:")
    d = np.sqrt(((X[idx][:, None] - X[idx][None]) ** 2).sum(-1))
    kd = np.sort(np.sort(d, 1)[:, 10])
    print(f"   10th-neighbour distance: median {np.median(kd):.2f}, 90th percentile {kd[int(.9 * len(kd))]:.2f}")
    for eps in [1.2, 1.5, 1.8]:
        db = DBSCAN(eps=eps, min_samples=10).fit_predict(X)
        noise = db == -1
        nc = db.max() + 1
        print(f"   eps {eps}: {nc} cluster{'' if nc == 1 else 's'}, {noise.sum()} noise points; winners among noise "
              f"{df['winner'][noise].mean():.0%} vs {df['winner'][~noise].mean():.0%} elsewhere")

    print("6. Supervised check (we do have labels here): purity of the k-means niches against category")
    ct = pd.crosstab(df["niche"], df["category"])
    print(f"   purity {ct.max(1).sum() / len(df):.2f} (1.0 = each niche is one category). Niches are about the market,"
          " not the shelf.")
