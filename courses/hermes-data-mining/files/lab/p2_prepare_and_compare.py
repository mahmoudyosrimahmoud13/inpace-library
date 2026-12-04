"""Project 2 (Day 2): clean the data, transform it, and measure how alike two products are."""
import numpy as np
import pandas as pd

from hermes_data import clean, products

if __name__ == "__main__":
    raw = products()
    df = clean(raw)
    print(f"1. Cleaning: {len(raw)} rows -> {len(df)} (duplicates gone); "
          f"categories now {sorted(df['category'].unique())}; highest price now ${df['price'].max():.2f}")

    # Variable transformation: reviews are very skewed, the log isn't.
    for c in ["reviews", "log_reviews"]:
        x = df[c]
        print(f"2. {c:12} mean {x.mean():7.2f}  median {x.median():7.2f}  skew {x.skew():5.2f}")

    # Discretization: equal width vs equal frequency for price.
    w = pd.cut(df["price"], 4)
    f = pd.qcut(df["price"], 4)
    print("3. Price in 4 bins. Equal width:", list(w.value_counts(sort=False)), " Equal frequency:",
          list(f.value_counts(sort=False)))
    print("   winners per equal-frequency bin:", [f"{v:.1%}" for v in df.groupby(f, observed=True)["winner"].mean()])

    # Standardize, then PCA (with NumPy's SVD) on the numeric features.
    cols = ["price", "log_reviews", "rating", "review_growth", "log_sellers", "top3_share", "ads_meta_growth",
            "ads_tiktok_growth", "ads_google_growth", "margin", "return_rate"]
    Z = (df[cols] - df[cols].mean()) / df[cols].std()
    _, s, vt = np.linalg.svd(Z.to_numpy(), full_matrices=False)
    var = s ** 2 / (s ** 2).sum()
    print(f"4. PCA: the first 2 components keep {var[:2].sum():.0%} of the variance, 5 keep {var[:5].sum():.0%}.")
    top = np.argsort(-np.abs(vt[0]))[:3]
    print("   component 1 is mostly:", ", ".join(f"{cols[i]} ({vt[0][i]:+.2f})" for i in top))

    # Similarity: the products most like a given one.
    me = df[(df["sub_type"] == "headlamp") & (df["winner"] == 1)].index[0]
    a = Z.to_numpy()
    eu = np.sqrt(((a - a[me]) ** 2).sum(1))
    cos = (a @ a[me]) / (np.linalg.norm(a, axis=1) * np.linalg.norm(a[me]))
    print(f"5. Products most like {df.loc[me, 'product_id']} (a winning headlamp):")
    print("   by Euclidean distance:", ", ".join(f"{df.loc[i, 'sub_type']} ({eu[i]:.2f})" for i in np.argsort(eu)[1:4]))
    print("   by cosine similarity: ", ", ".join(f"{df.loc[i, 'sub_type']} ({cos[i]:.2f})" for i in np.argsort(-cos)[1:4]))

    # Binary data: SMC vs Jaccard on "which ad platforms grew more than 20%".
    grew = (df[["ads_meta_growth", "ads_tiktok_growth", "ads_google_growth"]] > 20).to_numpy().astype(int)
    x, y = grew[me].tolist(), grew[np.argsort(eu)[1]].tolist()
    x, y = np.array(x), np.array(y)
    f11, f00 = int(((x == 1) & (y == 1)).sum()), int(((x == 0) & (y == 0)).sum())
    smc = (f11 + f00) / len(x)
    jac = f11 / max(1, int(((x == 1) | (y == 1)).sum()))
    print(f"6. Ad platforms that grew >20%: {x.tolist()} vs {y.tolist()} -> SMC {smc:.2f}, Jaccard {jac:.2f}")

    # Correlation and mutual information with the target.
    from sklearn.feature_selection import mutual_info_classif
    mi = mutual_info_classif(df[cols], df["winner"], random_state=0)
    corr = df[cols].corrwith(df["winner"])
    print("7. Feature   correlation with winner   mutual information")
    for c, m in sorted(zip(cols, mi), key=lambda t: -t[1])[:6]:
        print(f"   {c:18} {corr[c]:+.3f}                 {m:.4f}")
    print(f"   price: correlation {corr['price']:+.3f}, but winners by price band:",
          [f"{v:.1%}" for v in df.groupby(pd.qcut(df['price'], 3), observed=True)['winner'].mean()])
