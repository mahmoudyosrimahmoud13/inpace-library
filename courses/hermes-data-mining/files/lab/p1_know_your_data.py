"""Project 1 (Day 1): know your data before you mine it. What kinds of attributes Hermes collects, and what's wrong
with them."""
import numpy as np

from hermes_data import NUMERIC, products

KINDS = {   # the four attribute types from the slides
    "nominal": ["product_id", "category", "sub_type", "claims_ok", "winner"],
    "ordinal": ["size_tier", "listing_score"],
    "interval": ["rating"],
    "ratio": ["price", "weight_kg", "age_months", "reviews", "sellers", "top3_share", "margin", "return_rate"],
    "ratio (%)": ["review_growth", "ads_meta_growth",
                                                                       "ads_tiktok_growth", "ads_google_growth"],
}

if __name__ == "__main__":
    df = products()
    print(f"1. {len(df)} rows x {df.shape[1]} columns. Attribute types:")
    for k, cols in KINDS.items():
        print(f"   {k:10} {', '.join(cols)}")

    print("2. Missing values:")
    for c, n in df.isna().sum().items():
        if n:
            print(f"   {c:18} {n:4} ({n / len(df):.1%})")
    no_reviews = (df["reviews"] == 0).sum()
    print(f"   ...and all {df['rating'].isna().sum()} missing ratings belong to the {no_reviews} products with 0 reviews:"
          " missing for a reason, not at random")

    same = [c for c in df.columns if c != "product_id"]
    print(f"3. Duplicate listings (everything equal but the id): {df.duplicated(subset=same).sum()}")

    print("4. Category labels as typed:", ", ".join(f"{k!r}: {v}" for k, v in df["category"].value_counts().items()))

    med = df.groupby("sub_type")["price"].transform("median")
    odd = df[df["price"] > 20 * med]
    print(f"5. Prices over 20x their type's median: {len(odd)}. Three of them:")
    for _, r in odd.head(3).iterrows():
        print(f"   {r['sub_type']:20} ${r['price']:>8,.2f}  (median ${med[r.name]:.2f}): cents typed as dollars")

    print("6. Spread of the numbers (median, then the 1% and 99% points):")
    for c in ["price", "reviews", "sellers", "review_growth", "ads_tiktok_growth", "margin"]:
        lo, mid, hi = np.nanpercentile(df[c], [1, 50, 99])
        print(f"   {c:18} {mid:9.2f}   [{lo:8.2f} .. {hi:8.2f}]")
    print(f"7. Winners: {df['winner'].sum()} of {len(df)} ({df['winner'].mean():.1%}). "
          f"A model that always says 'not a winner' is {1 - df['winner'].mean():.1%} accurate and useless.")
