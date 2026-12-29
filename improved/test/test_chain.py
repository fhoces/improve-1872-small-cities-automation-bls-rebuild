"""Tests on made-up files shaped like the BLS OES area files (same columns, text cells, '**' marks, divisions and
whole areas). Usage: python3 test/test_chain.py [PLANT_NAME]   (a plant switch of settings.json set to true)."""
import copy
import json
import math
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "code"))
import chain  # noqa: E402

COLS = ["PRIM_STATE", "AREA", "AREA_NAME", "OCC_CODE", "OCC_TITLE", "OCC_GROUP", "TOT_EMP"]
FO = pd.DataFrame({"soc": ["11-1011", "41-2011", "43-9021"], "p": [0.015, 0.92, 0.99]})


def ptab(fo, codes, S):
    return chain.probability_table(fo, codes, S["choices"]["crosswalk"]["value"], S["plant"]["P5_crosswalk_five_digits"])


def area_rows(code, name, st, cells):
    """cells: list of (occ_code, employment or '**'); adds the major and total rows."""
    rows, tot = [], 0
    for occ, e in cells:
        rows.append([st, code, name, occ, "t", "detailed", str(e)])
        tot += 0 if e == "**" else e
    rows.append([st, code, name, "00-0000", "All Occupations", "total", str(tot)])
    return rows


def toy(S, n_plain=369):
    div = {k: v for k, v in S["divisions"].items() if not k.startswith("_")}
    msa, amsa = [], []
    # plain areas: sizes 1,000 to about 1,000,000, shares that fall with size by a known law
    for i in range(n_plain):
        size = int(round(10 ** (3 + 3 * i / (n_plain - 1)), -1))
        lo = 0.6 + 0.03 * math.log10(size / 1000)       # share in the low-risk occupation
        a = int(round(size * lo, -1)); b = size - a
        st = "PR" if i < 8 else "TX"
        msa += area_rows(f"9{i:04d}", f"Plain {i}, {st}", st, [("11-1011", a), ("41-2011", b), ("29-1141", "**")])
    for k, v in div.items():
        for c in v:
            msa += area_rows(c, f"Div {c} Metropolitan Division", "NY", [("11-1011", 500), ("41-2011", 500)])
        amsa += area_rows(k, f"Whole {k}", "NY", [("11-1011", 500 * len(v)), ("41-2011", 500 * len(v))])
    return pd.DataFrame(msa, columns=COLS), pd.DataFrame(amsa, columns=COLS)


def run_tests(S):
    fails = []
    msa, amsa = toy(S)
    det, tot = chain.cells(msa, amsa, S)
    prob = ptab(FO, sorted(det.OCC_CODE.unique()), S)
    c = chain.city_scores(det, tot, prob, S).set_index("AREA")
    # T1 weighted mean: area with 300 low-risk and 100 high-risk workers
    m2 = pd.DataFrame(area_rows("80000", "W, TX", "TX", [("11-1011", 300), ("41-2011", 100)]), columns=COLS)
    d2, t2 = chain.cells(pd.concat([msa, m2]), amsa, S)
    c2 = chain.city_scores(d2, t2, prob, S).set_index("AREA")
    want = 100 * (300 * 0.015 + 100 * 0.92) / 400
    if abs(c2.loc["80000", "impact"] - want) > 1e-9:
        fails.append(f"T1 weighted mean: {c2.loc['80000', 'impact']:.4f} != {want:.4f}")
    # T2 log base: two areas of 1,000 and 10,000 workers fit a slope per tenfold
    two = c.reindex(["90000", f"9{368:04d}"])
    if two.log_size.isna().any() or abs(two.log_size.iloc[1] - two.log_size.iloc[0] - 3.0) > 1e-9:
        fails.append("T2 city size is not log10 (1,000 to 1,000,000 must span 3 units)")
    # T3 an occupation without a probability does not move the score (shares over matched occupations)
    m3 = pd.DataFrame(area_rows("80001", "U, TX", "TX", [("11-1011", 300), ("41-2011", 100), ("51-0000", 400)]), columns=COLS)
    d3, t3 = chain.cells(pd.concat([msa, m2.replace("80000", "80002"), m3]), amsa, S)
    pr3 = ptab(FO, sorted(d3.OCC_CODE.unique()), S)
    c3 = chain.city_scores(d3, t3, pr3, S).set_index("AREA")
    if abs(c3.loc["80001", "impact"] - c3.loc["80002", "impact"]) > 1e-9:
        fails.append("T3 an unmatched occupation changed the score")
    # T4 every whole area equals the sum of its divisions
    bad = [k for k, w, s, ok in chain.division_check(msa, amsa, S) if not ok]
    if bad:
        fails.append(f"T4 divisions do not add up to the whole area: {bad}")
    # T5 the city set has 380 areas and no division
    if len(c) != 380 or c.area_name.str.contains("Division").any():
        fails.append(f"T5 city count {len(c)} != 380 or a division kept")
    # T7 the crosswalk is the full 7-character code: 43-9022 shares six characters with a scored code and must get none
    m7 = pd.DataFrame(area_rows("80003", "X, TX", "TX", [("11-1011", 300), ("41-2011", 100), ("43-9022", 400)]), columns=COLS)
    d7, t7 = chain.cells(pd.concat([msa, m2.replace("80000", "80004"), m7]), amsa, S)
    pr7 = ptab(FO, sorted(d7.OCC_CODE.unique()), S)
    c7 = chain.city_scores(d7, t7, pr7, S).set_index("AREA")
    if "43-9022" in pr7.index or abs(c7.loc["80003", "impact"] - c7.loc["80004", "impact"]) > 1e-9:
        fails.append("T7 an occupation matched on part of its code")
    # T8 no area holds more shown detailed employment than its all-occupations total (a whole area counted with its
    # divisions would)
    over = chain.detail_over_total(c.reset_index())
    if over:
        fails.append(f"T8 detailed employment above the area total: {over[:3]}")
    # T6 the fitted slope on toy areas: share law gives impact = const - 0.03*(0.92-0.015)*100 per tenfold
    plain = c[c.index.str.startswith("9")]
    slope = chain.fit(plain)["slope"]
    if abs(slope - (-3 * (0.92 - 0.015))) > 0.05:
        fails.append(f"T6 toy slope {slope:.3f} != {-3 * 0.905:.3f}")
    return fails


def main():
    S = chain.load_settings(os.path.join(HERE, "..", "code", "settings.json"))
    S = copy.deepcopy(S)
    if len(sys.argv) > 1:
        S["plant"][sys.argv[1]] = True
    fails = run_tests(S)
    print("\n".join(fails) if fails else "all tests passed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
