"""Compares out/results.tsv with the printed numbers (frozen match rule) and appends to out/checks.txt."""
import os
import sys

import pandas as pd

out = sys.argv[1]
r = pd.read_csv(os.path.join(out, "results.tsv"), sep="\t").iloc[0]


def rule(v, target, printed, decimals, band=0.04):
    in_band = abs(v - target) <= band * abs(target) and (v < 0) == (target < 0)
    rounds = round(v, decimals) == printed
    return in_band and rounds, in_band, rounds


lines = []
ok, b, rd = rule(r.slope, -3.215, -3.2, 1)
lines.append(f"MAIN slope {r.slope:.4f} (se {r.slope_se:.4f}) against -3.215 (Figure 1B) and -3.2 (text): "
             f"4% band {b}, rounds to -3.2 {rd} -> {'MATCH' if ok else 'MISS'}")
ok, b, rd = rule(r.pearson_r, -0.53, -0.53, 2)
lines.append(f"side Pearson r {r.pearson_r:.4f} against -0.53 -> {'match' if ok else 'miss'} (band {b}, rounds {rd})")
ok, b, rd = rule(r.r2, 0.28, 0.28, 2)
lines.append(f"side R2 {r.r2:.4f} against 0.28 -> {'match' if ok else 'miss'} (band {b}, rounds {rd})")
lines.append(f"side cities {int(r.n_cities)} against 380 -> {'passed' if r.n_cities == 380 else 'failed'}")
inside = r.impact_min >= 50 and r.impact_max <= 75
lines.append(f"side impact range {r.impact_min:.2f} to {r.impact_max:.2f} percent against one half to three quarters "
             f"-> {'passed' if inside else 'failed'}")
# The form chosen after the miss (city size = employment of the occupations scored), against the same targets.
dpath = os.path.join(out, "diagnostics.tsv")
if os.path.exists(dpath):
    dg = pd.read_csv(dpath, sep="\t")
    d1 = dg[dg.diagnostic.str.startswith("D1")].iloc[0]
    parts = []
    for lab, v, t, pr, dec in [("slope", d1.slope, -3.215, -3.2, 1), ("Pearson r", d1.pearson_r, -0.53, -0.53, 2),
                               ("R2", d1.r2, 0.28, 0.28, 2)]:
        ok, b, rd = rule(v, t, pr, dec)
        parts.append(f"{lab} {v:.4f} {'match' if ok else 'miss'}")
    allok = all(p.endswith("match") for p in parts) and d1.n_cities == 380
    lines.append(f"AFTER THE MISS (form chosen after the miss, D1): " + "; ".join(parts) +
                 f"; cities {int(d1.n_cities)} -> {'every printed main number met' if allok else 'not every printed number met'}")
with open(os.path.join(out, "checks.txt"), "a") as fh:
    fh.write("\n".join(lines) + "\n")
print("\n".join(lines))
