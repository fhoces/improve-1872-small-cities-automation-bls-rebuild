"""Expected job impact of automation in US metropolitan areas, from the raw BLS OES May 2014 file and the
Frey and Osborne (2013) probabilities, and its slope on log10 of city size (Frank et al., Figure 1B).
Every choice is a switch in settings.json; nothing of the authors is typed here."""
import io
import json
import math
import os
import re
import sys
import zipfile

import numpy as np
import pandas as pd


def need(path):
    if not os.path.exists(path):
        sys.exit(f"STOP: input missing: {os.path.basename(path)} (see README, 'How to get the data')")
    return path


def frey_osborne(path):
    """The appendix table of the working paper: rank, probability, SOC code, for 702 occupations."""
    import fitz
    t = "\n".join(p.get_text() for p in fitz.open(need(path)))
    t = t[t.index("Computerisable"):]
    fo = pd.DataFrame(re.findall(r"(?m)^\s*(\d{1,3})\.\s+(0?\.?\d*\.?\d*)\s+(?:[01]\s+)?(\d\d-\d{4})", t),
                      columns=["rank", "p", "soc"])
    fo["p"] = fo.p.astype(float)
    fo["rank"] = fo["rank"].astype(int)
    if list(fo["rank"]) != list(range(1, 703)) or fo.soc.duplicated().any() or not fo.p.is_monotonic_increasing:
        sys.exit("STOP: the printed list of 702 probabilities was not read completely")
    return fo[["soc", "p"]]


def read_oes(zip_path):
    """Returns (msa, amsa) as text frames, read straight from the zip."""
    z = zipfile.ZipFile(need(zip_path))
    names = {os.path.basename(n): n for n in z.namelist()}
    out = []
    for f in ("MSA_M2014_dl.xlsx", "aMSA_M2014_dl.xlsx"):
        if f not in names:
            sys.exit(f"STOP: {f} not in the BLS zip")
        out.append(pd.read_excel(io.BytesIO(z.read(names[f])), dtype=str))
    cols = ["PRIM_STATE", "AREA", "AREA_NAME", "OCC_CODE", "OCC_TITLE", "OCC_GROUP", "TOT_EMP"]
    return [d[cols].copy() for d in out]


def probability_table(fo, codes, rule, plant_five=False):
    """Probability for each OES detailed code. C0: same code only. C1: same code, else the mean over the
    Frey-Osborne codes of the same broad group (6 characters), else of the same minor group (5 characters).
    plant_five (a planted error for the tests only): match on the first five characters."""
    p = dict(zip(fo.soc, fo.p))
    out = {}
    for c in codes:
        if plant_five:
            five = [k for k in p if k[:5] == c[:5]]
            if five:
                out[c] = p[five[0]]
            continue
        if c in p:
            out[c] = p[c]
        elif rule == "C1":
            for k in (6, 5):
                m = fo.p[fo.soc.str[:k] == c[:k]]
                if len(m):
                    out[c] = float(m.mean())
                    break
    return pd.Series(out, name="p")


def cells(msa, amsa, S):
    """Detailed cells (area, code, employment) and area totals for the city set."""
    plant = S["plant"]
    div = {k: v for k, v in S["divisions"].items() if not k.startswith("_")}
    division_codes = [c for v in div.values() for c in v]
    msa = msa.reset_index(drop=True)
    is_div = msa.AREA_NAME.str.contains("Division")
    if sorted(msa.AREA[is_div].unique()) != sorted(division_codes):
        sys.exit("STOP: the divisions of the BLS file differ from the division table in settings.json")
    base = msa[~is_div]
    if plant["P3_drop_one_division"]:
        msa = msa[msa.AREA != div["35620"][0]]
    whole_from = "sum_divisions" if plant["P3_drop_one_division"] else S["choices"]["whole_areas"]["value"]
    if whole_from == "amsa":
        if sorted(amsa.AREA.unique()) != sorted(div):
            sys.exit("STOP: the whole areas of the aMSA file differ from the division table")
        whole = amsa
        if plant["P6_divisions_counted_twice"]:
            parent = {c: k for k, v in div.items() for c in v}
            dd = msa[msa.AREA.isin(parent) & (msa.OCC_GROUP == "detailed")].copy()
            dd["AREA"] = dd.AREA.map(parent)
            whole = pd.concat([amsa, dd], ignore_index=True)
    else:
        parent = {c: k for k, v in div.items() for c in v}
        d = msa[msa.AREA.isin(parent)].copy()
        names = amsa.drop_duplicates("AREA").set_index("AREA").AREA_NAME
        d["AREA"] = d.AREA.map(parent)
        d["AREA_NAME"] = d.AREA.map(names)
        d["TOT_EMP"] = pd.to_numeric(d.TOT_EMP, errors="coerce")
        d = d.groupby(["AREA", "AREA_NAME", "OCC_CODE", "OCC_GROUP"], as_index=False).TOT_EMP.sum(min_count=1)
        d["TOT_EMP"] = d.TOT_EMP.map(lambda v: "**" if pd.isna(v) else str(int(v)))
        d["PRIM_STATE"] = ""
        whole = d
    allc = pd.concat([base, whole], ignore_index=True)
    if S["choices"]["puerto_rico"]["value"] == "drop":
        allc = allc[allc.PRIM_STATE != "PR"]
    allc["emp"] = pd.to_numeric(allc.TOT_EMP, errors="coerce")
    tot = allc[allc.OCC_GROUP == "total"].set_index("AREA")
    det = allc[allc.OCC_GROUP == "detailed"].copy()
    if S["choices"]["suppression"]["value"] == "S1":
        det = impute_suppressed(det, allc[allc.OCC_GROUP == "major"])
    return det, tot


def impute_suppressed(det, major):
    """S1: in each area and major group, suppressed detailed cells share equally the major total minus shown cells."""
    det = det.copy()
    det["maj"] = det.OCC_CODE.str[:2]
    mj = major.assign(maj=major.OCC_CODE.str[:2]).set_index(["AREA", "maj"]).emp
    shown = det.groupby(["AREA", "maj"]).emp.sum()
    nsup = det.emp.isna().groupby([det.AREA, det.maj]).sum()
    rest = (mj.reindex(shown.index) - shown).clip(lower=0) / nsup.replace(0, np.nan)
    fill = rest.reindex(pd.MultiIndex.from_arrays([det.AREA, det.maj])).to_numpy()
    det["emp"] = det.emp.fillna(pd.Series(fill, index=det.index))
    return det.drop(columns="maj")


def city_scores(det, tot, prob, S):
    plant = S["plant"]
    d = det.dropna(subset=["emp"]).copy()
    d["p"] = d.OCC_CODE.map(prob)
    if plant["P4_unmatched_as_zero"]:
        d["p"] = d.p.fillna(0.0)
    d = d.dropna(subset=["p"])
    if plant["P1_unweighted"]:
        d["emp"] = 1.0
    g = d.groupby("AREA")
    out = pd.DataFrame({"impact": 100 * g.apply(lambda x: np.average(x.p, weights=x.emp), include_groups=False),
                        "n_occ": g.size(), "emp_matched": g.emp.sum()})
    out["area_name"] = tot.AREA_NAME.reindex(out.index)
    out["total_emp"] = tot.emp.reindex(out.index)
    out["sum_detailed"] = det.groupby("AREA").emp.sum().reindex(out.index)
    out["n_shown"] = det.dropna(subset=["emp"]).groupby("AREA").size().reindex(out.index)
    size = {"total": out.total_emp, "sum_detailed": out.sum_detailed,
            "matched": out.emp_matched}[S["choices"]["size"]["value"]]
    out["log_size"] = np.log(size) if plant["P2_natural_log"] else np.log10(size)
    return out.reset_index().rename(columns={"index": "AREA"})


def fit(c):
    x, y = c.log_size.to_numpy(float), c.impact.to_numpy(float)
    n = len(x)
    X = np.column_stack([np.ones(n), x])
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    e = y - X @ b
    s2 = e @ e / (n - 2)
    se = math.sqrt(s2 * np.linalg.inv(X.T @ X)[1, 1])
    r = float(np.corrcoef(x, y)[0, 1])
    return dict(slope=float(b[1]), slope_se=se, intercept=float(b[0]), pearson_r=r, r2=r * r, n_cities=n,
                impact_min=float(y.min()), impact_max=float(y.max()))


def division_check(msa, amsa, S):
    """Sum of division totals against the whole area's total; BLS rounds each to 10."""
    div = {k: v for k, v in S["divisions"].items() if not k.startswith("_")}
    m = msa
    if S["plant"]["P3_drop_one_division"]:
        m = msa[msa.AREA != div["35620"][0]]
    t = m[m.OCC_GROUP == "total"].set_index("AREA").TOT_EMP.astype(float)
    w = amsa[amsa.OCC_GROUP == "total"].set_index("AREA").TOT_EMP.astype(float)
    rows = []
    for k, v in div.items():
        s = t.reindex(v).sum()
        rows.append((k, w[k], s, abs(w[k] - s) <= 10 * len(v)))
    return rows


def run(inp, S, fo=None, oes=None):
    f = {k: os.path.join(inp, v) for k, v in S["files"].items()}
    fo = frey_osborne(f["frey_osborne_pdf"]) if fo is None else fo
    msa, amsa = read_oes(f["bls_zip"]) if oes is None else oes
    det, tot = cells(msa, amsa, S)
    prob = probability_table(fo, sorted(det.OCC_CODE.unique()), S["choices"]["crosswalk"]["value"],
                             S["plant"]["P5_crosswalk_five_digits"])
    c = city_scores(det, tot, prob, S)
    return c, fit(c), division_check(msa, amsa, S)


def detail_over_total(c):
    """Areas whose shown detailed employment exceeds the all-occupations total by more than BLS rounding
    (5 per shown detailed cell). A whole area counted together with its divisions shows up here."""
    return list(c.AREA[c.sum_detailed > c.total_emp + 5 * c.n_shown])


def load_settings(path):
    with open(need(path)) as fh:
        return json.load(fh)
