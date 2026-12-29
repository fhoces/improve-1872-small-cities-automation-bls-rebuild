"""One command: python3 code/run_all.py <inputs folder> [<out folder>]
Writes out/results.tsv, out/cities.tsv, out/variants.tsv, out/checks.txt, out/choices.tsv."""
import copy
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chain  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))

def posted_compare(path, cities):
    """Summary numbers only: no posted value is written out."""
    if not os.path.exists(path):
        return ["posted file: not present, side check skipped (see README)"]
    txt = open(path).read()
    data = json.loads(txt[txt.index("["):txt.rindex("]") + 1])
    p = pd.DataFrame(data)
    m = cities.merge(p, left_on="area_name", right_on="Location", how="inner")
    gap = 100 * m.ai - m.impact
    same_emp = int((m.e.astype(float) == m.total_emp.astype(float)).sum())
    return [f"posted file: {len(p)} cities; matched to ours by exact name: {len(m)}",
            f"correlation of our impact with the posted one: {np.corrcoef(m.impact, 100 * m.ai)[0, 1]:.4f}",
            f"mean gap (posted minus ours), percentage points: {gap.mean():.4f}",
            f"mean absolute gap: {gap.abs().mean():.4f}; largest absolute gap: {gap.abs().max():.4f}",
            f"cities whose posted employment equals our all-occupations total: {same_emp} of {len(m)}"]


def main():
    if len(sys.argv) < 2:
        sys.exit("usage: python3 code/run_all.py <inputs folder> [<out folder>]")
    inp = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "..", "out")
    os.makedirs(out, exist_ok=True)
    S = chain.load_settings(os.path.join(HERE, "settings.json"))
    f = {k: os.path.join(inp, v) for k, v in S["files"].items()}
    fo = chain.frey_osborne(f["frey_osborne_pdf"])
    oes = chain.read_oes(f["bls_zip"])

    cities, res, divs = chain.run(inp, S, fo, oes)
    pd.DataFrame([res]).to_csv(os.path.join(out, "results.tsv"), sep="\t", index=False,
                                                 float_format="%.6g")
    cities[["AREA", "area_name", "impact", "total_emp", "log_size", "n_occ", "emp_matched"]].sort_values(
        "AREA").to_csv(os.path.join(out, "cities.tsv"), sep="\t", index=False, float_format="%.6g")

    variants = [("V1 crosswalk C1", "crosswalk", "C1"), ("V2 suppression S1", "suppression", "S1"),
                ("V3 size = sum of detailed", "size", "sum_detailed"),
                ("V4 whole areas from divisions", "whole_areas", "sum_divisions"),
                ("V5 Puerto Rico left out", "puerto_rico", "drop")]
    rows = [dict(variant="primary", **res)]
    for name, k, v in variants:
        T = copy.deepcopy(S)
        T["choices"][k]["value"] = v
        rows.append(dict(variant=name, **chain.run(inp, T, fo, oes)[1]))
    pd.DataFrame(rows).to_csv(os.path.join(out, "variants.tsv"), sep="\t", index=False, float_format="%.6g")

    # Diagnostics found AFTER the miss of the primary (not in the frozen note): city size = employment of the
    # occupations scored, alone and with the whole areas built from their divisions.
    diag = []
    for name, extra in [("D1 size = employment scored (form chosen after the miss)", {}),
                        ("D2 D1 + whole areas from divisions (after the miss)", {"whole_areas": "sum_divisions"})]:
        T = copy.deepcopy(S)
        T["choices"]["size"]["value"] = "matched"
        for k, v in extra.items():
            T["choices"][k]["value"] = v
        diag.append(dict(diagnostic=name, **chain.run(inp, T, fo, oes)[1]))
    pd.DataFrame(diag).to_csv(os.path.join(out, "diagnostics.tsv"), sep="\t", index=False, float_format="%.6g")

    lines = [f"ours: slope {res['slope']:.4f} (se {res['slope_se']:.4f}), Pearson r {res['pearson_r']:.4f}, "
             f"R2 {res['r2']:.4f}, cities {res['n_cities']}, impact {res['impact_min']:.2f} to {res['impact_max']:.2f}"]
    for k, w, s, good in divs:
        lines.append(f"divisions of {k}: whole-area total {w:.0f}, sum of divisions {s:.0f} -> {'passed' if good else 'failed'}")
    over = chain.detail_over_total(cities)
    lines.append(f"areas whose shown detailed employment exceeds the all-occupations total beyond rounding: {len(over)} of "
                 f"{len(cities)} -> {'passed' if not over else 'failed ' + ','.join(over)}")
    lines += posted_compare(f["posted"], cities)
    open(os.path.join(out, "checks.txt"), "w").write("\n".join(lines) + "\n")

    ch = [dict(choice=k, value=v["value"], meaning=v["options"][v["value"]], where=v["where"])
          for k, v in S["choices"].items()]
    pd.DataFrame(ch).to_csv(os.path.join(out, "choices.tsv"), sep="\t", index=False)
    # The printed targets live in test/ only; that script appends the comparisons to out/checks.txt.
    import subprocess
    subprocess.run([sys.executable, "-I", os.path.join(HERE, "..", "test", "check_targets.py"), out], check=True)


if __name__ == "__main__":
    main()
