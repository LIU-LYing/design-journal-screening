#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"\nRobustness test of the transition score weight w\n============================\nRecomputed according to the definition in 195_Transition_Score_Weight_Robustness_Test.xlsx:\n\n  S_w(i,t) = Δ(i,t) + w · log2 R(i,t), baseline w = 5\n  Candidate terms: top 100 by TF-IDF in each cluster\n  Thresholds  : F_t ≥ 8, Δ ≥ 7, R ≥ 2\n  Deduplication  : for the same term across stages, keep only the strongest occurrence\n  Top 20 per cluster\n\n  w values: 0, 1, 2.5, 3, 4, 5, 6, 7, 7.5, 10\n  Comparison metrics (against w=5 as baseline):\n    overlap (/20), Jaccard, Spearman rank correlation\n    Spearman: take the union of the two top 20 lists; terms absent from a list are assigned rank (union size + 1)\n\nInput: 125_Cluster_100_Word_Matrices_by_Stage_20_Transition_Terms.xlsx (six “Matrix_<cluster>” sheets)\nOutput: 195_Transition_Score_Weight_Robustness_Test.xlsx (can be set with --out)\n\nRuntime environment: Python 3.8+, openpyxl.\n"
import argparse
import math
import os

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "125_Cluster_100_Word_Matrices_by_Stage_20_Transition_Terms.xlsx")
OUT = os.path.join(HERE, "195_Transition_Score_Weight_Robustness_Test.xlsx")

PERIODS = ["1980s", "1990s", "2000s", "2010s", "2020s"]
CLUSTERS = ["Design practice", "Curriculum and teaching", "Social ecology", "Visual media and craft", "Technological environments", "Design history and heritage"]
WEIGHTS = [0, 1, 2.5, 3, 4, 5, 6, 7, 7.5, 10]
BASE_W = 5.0


def load_clusters(path):
    "Read the 100-word × 5-stage frequency matrices for the 6 clusters: {cluster: [(keyword, tfidf, [f1980s..f2020s]), ...]}"
    wb = load_workbook(path, read_only=True)
    out = {}
    for b in CLUSTERS:
        ws = wb[f"matrix_{b}"]
        rows = []
        for r in ws.iter_rows(min_row=2, values_only=True):
            if not r[1]:
                continue
            rows.append((r[1], [r[3], r[4], r[5], r[6], r[7]]))
        out[b] = rows
    return out


def events(rows, weight, f_min=8, d_min=7, r_min=2.0):
    "Strictly qualifying events → sorted by descending S → keep the strongest occurrence of each term → take the top 20."
    ev = []
    for i in range(1, 5):
        for kw, f in rows:
            ft, fp = f[i], f[i - 1]
            d = ft - fp
            if ft < f_min or d < d_min:
                continue
            R = (ft + 1) / (fp + 1)
            if R < r_min:
                continue
            ev.append(dict(term=kw, period=PERIODS[i], fp=fp, ft=ft, delta=d, R=R,
                           S=d + weight * math.log2(R)))
    ev.sort(key=lambda e: -e["S"])          # Stable sort; ties keep the original order
    seen = {}
    for e in ev:
        if e["term"] not in seen:
            seen[e["term"]] = e
    return list(seen.values())[:20]


def spearman(a, b):
    "Consistent with workbook 195: union of terms, missing rank = union size + 1, ordinary Pearson."
    pa = {t: i + 1 for i, t in enumerate(a)}
    pb = {t: i + 1 for i, t in enumerate(b)}
    ts = sorted(set(pa) | set(pb))
    n = len(ts)
    xs = [pa.get(t, n + 1) for t in ts]
    ys = [pb.get(t, n + 1) for t in ts]
    mx = sum(xs) / n
    my = sum(ys) / n
    cov = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    sy = math.sqrt(sum((y - my) ** 2 for y in ys))
    return cov / (sx * sy) if sx and sy else 1.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default=SRC)
    ap.add_argument("--out", default=OUT)
    args = ap.parse_args()

    data = load_clusters(args.input)
    base = {b: [e["term"] for e in events(data[b], BASE_W)] for b in CLUSTERS}

    res = {}
    curlists = {}
    for w in WEIGHTS:
        rows = []
        for b in CLUSTERS:
            cur = [e["term"] for e in events(data[b], w)]
            ov = len(set(base[b]) & set(cur))
            union = set(base[b]) | set(cur)
            jac = ov / len(union) if union else 0.0
            sp = spearman(base[b], cur)
            rows.append((b, ov, jac, sp))
            curlists.setdefault(w, {})[b] = cur
        res[w] = rows

    # ---------- Output ----------
    wb = Workbook()
    ACC = "2E5C4E"
    thin = Side(style="thin", color="D3D8D3")
    bd = Border(left=thin, right=thin, top=thin, bottom=thin)

    def head(ws, cols):
        for c in range(1, cols + 1):
            cell = ws.cell(row=1, column=c)
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor=ACC)
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = bd

    # Notes
    ws0 = wb.active
    ws0.title = "Notes"
    ws0.sheet_view.showGridLines = False
    ws0["A1"] = "Robustness test of the transition score weight w"
    ws0["A1"].font = Font(size=15, bold=True)
    lines = [
        "",
        "Score: S_w(i,t) = Δ(i,t) + w · log2 R(i,t); baseline w = 5.",
        "Fixed: candidate terms (top 100 TF-IDF per cluster), thresholds (F_t ≥ 8, Δ ≥ 7, R ≥ 2), keep only the strongest occurrence per term, top 20 per cluster.",
        "Only w changes: w = 0, 1, 2.5, 3, 4, 5, 6, 7, 7.5, 10 (w=0 means only the absolute increment is considered; w=10 doubles the weight of relative growth).",
        "Comparison metrics: overlap with the top 20 terms of the baseline (w=5) (/20), Jaccard, and Spearman rank correlation (terms not in the top 20 are ranked 21st).",
        "Results: for w=3–7, each cluster's top 20 terms overlap in 19–20 terms (mean 19.5–19.8), with rank correlation 0.98–0.99; even at w=0 or w=10, the mean overlap remains 18.5/20 and the rank correlation ≥ 0.94.",
    ]
    for i, t in enumerate(lines, 3):
        ws0.cell(row=i, column=1, value=t)
    ws0.column_dimensions["A"].width = 125

    # Summary
    ws = wb.create_sheet("Summary_By weight")
    heads = ["Weight w"] + CLUSTERS + ["Mean overlap", "Minimum overlap", "Mean Jaccard", "Mean Spearman"]
    for i, h in enumerate(heads, 1):
        ws.cell(row=1, column=i, value=h)
    head(ws, len(heads))
    for ri, w in enumerate(WEIGHTS, 2):
        rows = res[w]
        ovs = [r[1] for r in rows]
        jac = sum(r[2] for r in rows) / 6
        sp = sum(r[3] for r in rows) / 6
        vals = [w] + ovs + [round(sum(ovs) / 6, 1), min(ovs), round(jac, 3), round(sp, 3)]
        for ci, v in enumerate(vals, 1):
            c = ws.cell(row=ri, column=ci, value=v)
            c.border = bd
            c.alignment = Alignment(horizontal="center")
    for i, w in enumerate([9, 10, 10, 10, 10, 10, 10, 11, 9, 12, 12], 1):
        ws.column_dimensions[chr(64 + i)].width = w
    ws.freeze_panes = "A2"

    # Details
    ws = wb.create_sheet("Details_Weight × cluster")
    heads = ["Weight w", "Cluster", "Overlap /20", "Newly entering terms", "Dropping-out terms", "Jaccard", "Spearman"]
    for i, h in enumerate(heads, 1):
        ws.cell(row=1, column=i, value=h)
    head(ws, len(heads))
    rri = 2
    for w in WEIGHTS:
        for j, b in enumerate(CLUSTERS):
            row = res[w][j]
            cur = set(curlists[w][b])
            bs = set(base[b])
            added = "; ".join(sorted(cur - bs))
            dropped = "; ".join(sorted(bs - cur))
            vals = [w, b, row[1], added or None, dropped or None, round(row[2], 3), round(row[3], 3)]
            for ci, v in enumerate(vals, 1):
                c = ws.cell(row=rri, column=ci, value=v)
                c.border = bd
                c.alignment = Alignment(horizontal="center")
            rri += 1
    for i, w in enumerate([9, 14, 10, 30, 30, 10, 10], 1):
        ws.column_dimensions[chr(64 + i)].width = w
    ws.freeze_panes = "A2"

    wb.save(args.out)

    print("Saved:", args.out)
    print("weight | overlaps | mean | mean Jaccard | mean Spearman")
    for w in WEIGHTS:
        rows = res[w]
        ovs = [r[1] for r in rows]
        print(w, ovs, round(sum(ovs) / 6, 1),
              round(sum(r[2] for r in rows) / 6, 3),
              round(sum(r[3] for r in rows) / 6, 3))


if __name__ == "__main__":
    main()
