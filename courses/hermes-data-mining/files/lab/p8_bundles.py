"""Project 8 (Day 12): bundles from store orders. Apriori from scratch (frequent itemsets, then rules), the measures
that tell a real rule from a coincidence, and the compact forms (closed and maximal itemsets)."""
from itertools import combinations

from hermes_data import baskets


def apriori(T, minsup):
    """Frequent itemsets level by level. Apriori principle: a set can only be frequent if all its subsets are."""
    n = len(T)
    count = {}
    for t in T:
        for i in t:
            count[frozenset([i])] = count.get(frozenset([i]), 0) + 1
    freq = {s: c / n for s, c in count.items() if c / n >= minsup}
    level, k, stats = list(freq), 2, []
    while level:
        prev = set(level)
        cands = {a | b for a in level for b in level if len(a | b) == k}
        before = len(cands)
        cands = {c for c in cands if all(frozenset(s) in prev for s in combinations(c, k - 1))}   # prune
        stats.append((k, before, len(cands)))
        count = {c: 0 for c in cands}
        for t in T:
            for c in cands:
                if c <= t:
                    count[c] += 1
        level = [c for c, v in count.items() if v / n >= minsup]
        freq.update({c: count[c] / n for c in level})
        k += 1
    return freq, stats


def rules(freq, minconf):
    out = []
    for s, sup in freq.items():
        if len(s) < 2:
            continue
        for r in range(1, len(s)):
            for a in map(frozenset, combinations(s, r)):
                conf = sup / freq[a]
                if conf >= minconf:
                    b = s - a
                    out.append((a, b, sup, conf, conf / freq[b]))
    return sorted(out, key=lambda r: (sorted(r[0]), sorted(r[1])))   # the same order on every run


def fmt(s):
    return "{" + ", ".join(sorted(s)) + "}"


if __name__ == "__main__":
    T = baskets()
    print(f"1. {len(T)} orders, {sum(map(len, T)) / len(T):.2f} items each on average")
    freq, stats = apriori(T, minsup=0.01)
    for k, before, after in stats:
        print(f"   size {k}: {before} candidates, {after} left after Apriori pruning")
    print(f"   {len(freq)} frequent itemsets with support >= 1%")

    R = rules(freq, minconf=0.3)
    print(f"2. {len(R)} rules with confidence >= 30%. For a bundle the question is 'what do I add to this cart?', so:"
          " one item on the right, redundant rules left out (a shorter left side is as confident). Top 8 by lift:")
    one = [r for r in R if len(r[1]) == 1]
    keep = [r for r in one if not any(o[1] == r[1] and o[0] < r[0] and o[3] >= r[3] - 0.03 for o in one)]
    for a, b, sup, conf, lift in sorted(keep, key=lambda r: (-r[4], -r[3]))[:8]:
        print(f"   {fmt(a):30} -> {fmt(b):18} support {sup:.3f}  confidence {conf:.2f}  lift {lift:5.2f}")

    print("3. The trap: high confidence, no information")
    for a, b, sup, conf, lift in R:
        if b == {"water bottle"} and len(a) == 1 and a <= {"trekking poles", "yoga mat", "kettlebell"}:
            print(f"   {fmt(a):18} -> {fmt(b)}: confidence {conf:.2f}, but {freq[b]:.0%} of all orders have one "
                  f"anyway: lift {lift:.2f}")

    print("4. Other measures for {camping stove} -> {fuel canister}:")
    a, b = frozenset(["camping stove"]), frozenset(["fuel canister"])
    sab, sa, sb = freq[a | b], freq[a], freq[b]
    ps = sab - sa * sb
    phi = ps / ((sa * (1 - sa) * sb * (1 - sb)) ** 0.5)
    is_ = sab / (sa * sb) ** 0.5
    print(f"   lift {sab / (sa * sb):.2f}   Piatetsky-Shapiro {ps:.4f}   correlation (phi) {phi:.2f}   IS (cosine) {is_:.2f}")

    closed = [s for s, v in freq.items() if not any(s < t and abs(freq[t] - v) < 1e-12 for t in freq)]
    maximal = [s for s in freq if not any(s < t for t in freq)]
    print(f"5. Compact forms: {len(freq)} frequent itemsets, {len(closed)} closed, {len(maximal)} maximal. Largest maximal ones:")
    for s in sorted(maximal, key=lambda s: (-len(s), -freq[s]))[:4]:
        print(f"   {fmt(s)} ({freq[s]:.1%} of orders)")
