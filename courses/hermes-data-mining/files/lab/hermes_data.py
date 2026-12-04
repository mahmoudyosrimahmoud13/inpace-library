"""Shared data for the Hermes lab.

Hermes is a product research tool: it watches products for a few months and picks a short list of 5 to 10 worth
selling. This file makes the data the lab works on, the same every time (seed 7), so your numbers match the lessons:

- products(): 4,000 hiking, workout and home products as a research tool would see them, including the mess real
  data has (missing values, duplicate listings, typos, inconsistent labels). The target, `winner`, says whether the
  product was selling well six months later. About 8% are winners: the rare class you care about.
- clean(): the same table after the fixes from Day 2.
- baskets(): 15,000 orders from a store selling these kinds of products, for association rules (Day 12).

The data is made up (simulated from rules that behave like the real market), so nothing here is anyone's real
sales. Run this file to see a sample.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

SEED = 7

# (category, sub type, typical price in $, typical weight in kg, how crowded the market is)
TYPES = [
    ("hiking", "trekking poles", 38, 0.6, 1.1), ("hiking", "headlamp", 24, 0.15, 1.5),
    ("hiking", "water filter", 32, 0.2, 0.8), ("hiking", "hydration bladder", 22, 0.3, 0.9),
    ("hiking", "camping stove", 45, 0.5, 0.7), ("hiking", "daypack", 55, 0.9, 1.3),
    ("hiking", "gaiters", 26, 0.3, 0.5), ("hiking", "first aid kit", 28, 0.4, 1.0),
    ("workout", "resistance bands", 19, 0.4, 1.6), ("workout", "kettlebell", 48, 8.0, 0.9),
    ("workout", "jump rope", 14, 0.25, 1.4), ("workout", "yoga mat", 29, 1.2, 1.7),
    ("workout", "foam roller", 25, 0.7, 1.0), ("workout", "ab roller", 18, 0.8, 0.8),
    ("workout", "pull-up bar", 35, 2.2, 0.9), ("workout", "massage gun", 79, 1.0, 1.4),
    ("home", "under-sink organizer", 27, 1.5, 0.7), ("home", "vacuum sealer", 65, 2.0, 0.8),
    ("home", "cable organizer", 13, 0.2, 1.2), ("home", "shoe rack", 39, 3.5, 0.9),
]
TYPE_SHARE = np.array([0.4 / 8] * 8 + [0.4 / 8] * 8 + [0.2 / 4] * 4)

NUMERIC = ["price", "weight_kg", "age_months", "reviews", "rating", "review_growth", "sellers", "top3_share",
           "ads_meta_growth", "ads_tiktok_growth", "ads_google_growth", "margin", "return_rate", "listing_score"]


def products(n: int = 4000) -> pd.DataFrame:
    rng = np.random.default_rng(SEED)
    t = rng.choice(len(TYPES), size=n, p=TYPE_SHARE)
    cat = np.array([TYPES[i][0] for i in t])
    sub = np.array([TYPES[i][1] for i in t])
    base_price = np.array([TYPES[i][2] for i in t], float)
    base_w = np.array([TYPES[i][3] for i in t], float)
    crowd = np.array([TYPES[i][4] for i in t], float)

    price = np.round(base_price * rng.lognormal(0, 0.35, n), 2)
    weight = np.round(base_w * rng.lognormal(0, 0.2, n), 2)
    age = rng.integers(1, 61, n)                                   # months since the first listing
    quality = rng.normal(0, 1, n)                                  # hidden: how good the product really is
    claims_ok = (rng.random(n) < 0.8).astype(int)                  # passed the "does it do what it claims" check
    quality = quality - 0.8 * (1 - claims_ok)

    reviews = rng.negative_binomial(2, 2 / (2 + 6 * age * crowd), n)
    rating = np.clip(np.round(4.1 + 0.35 * quality + rng.normal(0, 0.2, n), 1), 1.0, 5.0)
    review_growth = np.round(np.clip(rng.normal(8 + 6 * quality, 14, n) + 30 / np.sqrt(age), -40, 160), 1)
    sellers = rng.poisson(6 * crowd * (1 + age / 40))
    top3 = np.round(np.clip(rng.beta(3, 3, n) + 0.15 * (crowd - 1), 0.1, 0.97), 2)
    trend = rng.normal(0, 1, n)                                    # hidden: is the product getting popular?
    ads_meta = np.round(rng.normal(5 + 12 * trend, 15, n), 1)
    ads_tiktok = np.round(rng.normal(8 + 22 * trend, 25, n), 1)
    ads_google = np.round(rng.normal(3 + 6 * trend, 12, n), 1)
    landed = base_price * 0.32 * rng.lognormal(0, 0.25, n) + 2.5 * weight     # factory price + shipping
    margin = np.round(np.clip((price - landed) / price, -0.5, 0.85), 3)
    return_rate = np.round(np.clip(rng.beta(2, 25, n) + 0.05 * (1 - claims_ok) + 0.01 * (weight > 3), 0, 0.6), 3)
    listing = np.clip(np.round(rng.normal(6.5, 1.6, n)), 1, 10).astype(int)

    # Whether it became a winner: growth that isn't only ads, room in the market, a real margin, a product that does
    # what it says. TikTok ads matter mostly for cheap impulse buys (a non-linear effect trees can find).
    cheap = price < 40
    z = lambda a: (a - a.mean()) / a.std()
    score = (1.3 * z(review_growth) + 0.9 * z(ads_tiktok) * np.where(cheap, 1.0, 0.25) + 0.5 * z(ads_meta)
             - 0.9 * z(np.log1p(sellers)) - 1.0 * z(top3) + 1.1 * z(margin) + 0.9 * quality
             - 1.2 * (1 - claims_ok) - 0.6 * z(return_rate) + 0.3 * z(listing) + rng.normal(0, 0.8, n))
    winner = (score > np.quantile(score, 0.93)).astype(int)
    flip = rng.random(n) < 0.015                                   # some luck: a few labels go the other way
    winner = np.where(flip, 1 - winner, winner)

    df = pd.DataFrame({
        "product_id": [f"P{i:05d}" for i in range(n)], "category": cat, "sub_type": sub,
        "size_tier": pd.cut(weight, [0, 0.5, 2, 5, 1e9], labels=["small", "medium", "large", "bulky"]).astype(str),
        "price": price, "weight_kg": weight, "age_months": age, "reviews": reviews, "rating": rating,
        "review_growth": review_growth, "sellers": sellers, "top3_share": top3, "ads_meta_growth": ads_meta,
        "ads_tiktok_growth": ads_tiktok, "ads_google_growth": ads_google, "margin": margin,
        "return_rate": return_rate, "listing_score": listing, "claims_ok": claims_ok, "winner": winner,
    })

    # The mess real data has.
    df.loc[df["reviews"] == 0, "rating"] = np.nan                  # no reviews, no rating
    gap = rng.random(n) < 0.05
    df.loc[gap, "ads_google_growth"] = np.nan                      # the ads API missed some products
    typo = rng.choice(n, 40, replace=False)
    df.loc[typo, "price"] = df.loc[typo, "price"] * 100            # cents typed as dollars
    odd = rng.choice(n, 50, replace=False)
    df.loc[odd, "category"] = df.loc[odd, "category"].str.capitalize() + " "   # "Hiking " vs "hiking"
    dup = df.sample(60, random_state=SEED).copy()                  # the same product listed twice
    dup["product_id"] = [f"P{n + i:05d}" for i in range(len(dup))]
    df = pd.concat([df, dup], ignore_index=True)
    return df.sample(frac=1, random_state=SEED).reset_index(drop=True)


def clean(df: pd.DataFrame | None = None) -> pd.DataFrame:
    """The fixes from Day 2, in one place, so later projects start from clean data."""
    df = (products() if df is None else df).copy()
    df["category"] = df["category"].str.strip().str.lower()
    same = [c for c in df.columns if c != "product_id"]
    df = df.drop_duplicates(subset=same).copy()
    med = df.groupby("sub_type")["price"].transform("median")
    typo = df["price"] > 20 * med
    df.loc[typo, "price"] = (df.loc[typo, "price"] / 100).round(2)
    df["has_rating"] = df["rating"].notna().astype(int)
    df["rating"] = df["rating"].fillna(df["rating"].median())
    df["ads_google_growth"] = df["ads_google_growth"].fillna(df.groupby("sub_type")["ads_google_growth"].transform("median"))
    df["log_reviews"] = np.log1p(df["reviews"])
    df["log_sellers"] = np.log1p(df["sellers"])
    return df.reset_index(drop=True)


FEATURES = ["price", "weight_kg", "age_months", "log_reviews", "rating", "has_rating", "review_growth", "log_sellers",
            "top3_share", "ads_meta_growth", "ads_tiktok_growth", "ads_google_growth", "margin", "return_rate",
            "listing_score", "claims_ok"]


def xy(df: pd.DataFrame):
    """Features (with the category one-hot encoded) and the target."""
    X = pd.concat([df[FEATURES], pd.get_dummies(df["category"], prefix="cat", dtype=float)], axis=1)
    return X.astype(float), df["winner"].to_numpy()


def split(df: pd.DataFrame, frac: float = 0.75):
    """A stratified split: the test set keeps the same share of winners as the training set."""
    rng = np.random.default_rng(SEED)
    test = np.zeros(len(df), bool)
    for v in (0, 1):
        idx = np.flatnonzero(df["winner"].to_numpy() == v)
        test[rng.choice(idx, int(round(len(idx) * (1 - frac))), replace=False)] = True
    return df[~test].reset_index(drop=True), df[test].reset_index(drop=True)


ITEMS = ["water bottle", "trekking poles", "headlamp", "batteries", "water filter", "camping stove", "fuel canister",
         "cook pot", "daypack", "rain cover", "gaiters", "first aid kit", "blister plasters", "resistance bands",
         "door anchor", "kettlebell", "jump rope", "yoga mat", "yoga blocks", "yoga strap", "foam roller",
         "massage gun", "pull-up bar", "chalk", "lifting gloves"]


def baskets(n: int = 15000) -> list[set[str]]:
    """Store orders. Each order starts from a reason to shop (a hike, a home gym, yoga...) and adds items around it."""
    rng = np.random.default_rng(SEED + 1)
    missions = {
        "hike": (0.30, {"trekking poles": .45, "headlamp": .40, "water filter": .30, "daypack": .25, "gaiters": .12,
                        "first aid kit": .25, "rain cover": .10}),
        "camp kitchen": (0.10, {"camping stove": .85, "cook pot": .45, "headlamp": .20}),
        "home gym": (0.25, {"resistance bands": .50, "kettlebell": .30, "jump rope": .30, "pull-up bar": .20,
                            "lifting gloves": .15, "foam roller": .15}),
        "yoga": (0.20, {"yoga mat": .80, "yoga blocks": .40, "foam roller": .20}),
        "recovery": (0.15, {"massage gun": .50, "foam roller": .60}),
    }
    names, weights = list(missions), np.array([m[0] for m in missions.values()])
    out = []
    for _ in range(n):
        m = names[rng.choice(len(names), p=weights / weights.sum())]
        b = {item for item, p in missions[m][1].items() if rng.random() < p}
        # Planted habits the rules should find:
        if "camping stove" in b and rng.random() < 0.80:
            b.add("fuel canister")
        if "headlamp" in b and rng.random() < 0.55:
            b.add("batteries")
        if "resistance bands" in b and rng.random() < 0.60:
            b.add("door anchor")
        if {"yoga mat", "yoga blocks"} <= b and rng.random() < 0.65:
            b.add("yoga strap")
        if "pull-up bar" in b and rng.random() < 0.35:
            b.add("chalk")
        if "daypack" in b and rng.random() < 0.40:
            b.add("rain cover")
        if "first aid kit" in b and rng.random() < 0.45:
            b.add("blister plasters")
        if rng.random() < 0.38:
            b.add("water bottle")             # everyone buys one, whatever else is in the order
        if not b:
            b.add("water bottle")
        out.append(b)
    return out


if __name__ == "__main__":
    df = products()
    print(df.head(5).T.to_string())
    print(f"\n{len(df)} rows, {df['winner'].mean():.1%} winners")
