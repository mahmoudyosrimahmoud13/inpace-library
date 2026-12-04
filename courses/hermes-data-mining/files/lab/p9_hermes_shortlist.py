"""Project 9 (Day 13): the whole of Hermes in one run. Score this month's candidates, keep the ones a human would
accept, spread the picks across niches, attach a bundle, and tell each pick as a short story. At the end, look at
what really happened to them (we have the labels; a real Hermes would wait six months)."""
import warnings

import numpy as np

from hermes_data import baskets, clean, split, xy
from p7_niches import COLS, kmeans
from p8_bundles import apriori, rules

warnings.filterwarnings("ignore")
SHORTLIST = 7
MIN_SCORE = 0.3     # better a shorter list than a weak pick

if __name__ == "__main__":
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    df = clean()
    Z = ((df[COLS] - df[COLS].mean()) / df[COLS].std()).to_numpy()
    df["niche"] = kmeans(Z, 4)[0]
    tr, cand = split(df)                                    # cand: "this month's" 1,000 candidates
    Xtr, ytr = xy(tr)
    Xc, yc = xy(cand)
    model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)).fit(Xtr, ytr)
    cand["score"] = model.predict_proba(Xc)[:, 1]
    raw = cand.nlargest(SHORTLIST, "score")
    print(f"1. {len(cand)} candidates scored. The model's top {SHORTLIST} with no other rules: "
          f"{int(raw['winner'].sum())} real winners, but look what they are:")
    print("   " + ", ".join(f"{r['sub_type']} (niche {r['niche']})" for _, r in raw.iterrows()))

    # 2. A human's rules: the product must do what it claims, earn money, and not come back.
    ok = (cand["claims_ok"] == 1) & (cand["margin"] >= 0.35) & (cand["return_rate"] <= 0.15)
    flagged = cand[~ok & (cand["score"] >= 0.5)]
    print(f"2. Rules out {(~ok).sum()} candidates, {len(flagged)} of them scored 0.5 or more. Why the high scorers went:")
    for _, r in flagged.nlargest(3, "score").iterrows():
        why = [w for w, bad in [("failed the claims check", r["claims_ok"] == 0), (f"margin {r['margin']:.0%}", r["margin"] < .35),
                                (f"returns {r['return_rate']:.0%}", r["return_rate"] > .15)] if bad]
        print(f"   {r['product_id']} {r['sub_type']:16} score {r['score']:.2f}: {', '.join(why)}")

    # 3. Spread the picks: at most 2 per niche and 1 per kind of product.
    picks, per_niche, kinds = [], {}, set()
    for i, r in cand[ok & (cand["score"] >= MIN_SCORE)].sort_values("score", ascending=False).iterrows():
        if per_niche.get(r["niche"], 0) < 2 and r["sub_type"] not in kinds:
            picks.append(i); per_niche[r["niche"]] = per_niche.get(r["niche"], 0) + 1; kinds.add(r["sub_type"])
        if len(picks) == SHORTLIST:
            break
    short = cand.loc[picks]
    print(f"3. Shortlist spread over niches {dict(sorted(per_niche.items()))}")

    # 4. A bundle for each pick, from the store's orders.
    freq, _ = apriori(baskets(), 0.01)
    add = {}
    for a, b, sup, conf, lift in rules(freq, 0.3):
        if len(a) == 1 and len(b) == 1 and lift > 2:
            item = next(iter(a))
            if item not in add or lift > add[item][1]:
                add[item] = (next(iter(b)), lift)

    print("4. The Hermes shortlist:\n")
    names = {0: "busy mainstream", 1: "thin-margin", 2: "young and open", 3: "premium"}
    for n, (_, r) in enumerate(short.iterrows(), 1):
        b = add.get(r["sub_type"])
        bundle = f"Bundle it with {b[0]} (bought together {b[1]:.0f}x more than chance)." if b else "No strong bundle in the orders."
        sellers = "1 seller" if r["sellers"] == 1 else f"{r['sellers']} sellers"
        print(f"   {n}. {r['sub_type'].capitalize()} at ${r['price']:.0f} ({r['product_id']}, {names.get(r['niche'], r['niche'])} niche). "
              f"Reviews grew {r['review_growth']:.0f}% in 90 days with TikTok ads {round(r['ads_tiktok_growth']):+d}%; "
              f"{sellers}, the top 3 hold {r['top3_share']:.0%}. Margin {r['margin']:.0%}, returns "
              f"{r['return_rate']:.0%}, rated {r['rating']:.1f}. Score {r['score']:.2f}. {bundle}\n")
    print(f"5. Six months later: {int(short['winner'].sum())} of {len(short)} picks were winners "
          f"({short['winner'].mean():.0%}, against {cand['winner'].mean():.0%} for a random pick).")
