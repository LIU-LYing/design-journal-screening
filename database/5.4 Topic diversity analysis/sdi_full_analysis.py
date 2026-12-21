#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"\nFive-stage topic diversity (Simpson SDI) full test script\n================================================\nInput : 165_677_Unified_by_164_List.xlsx -> 05_Article-level (677 articles, new 677 edition, including replacement articles 678-684)\n       107_Full_Mid_Level_Sub_Topic_Distribution_and_SDI_by_Stage.xlsx -> 01_Count (used only to obtain the fixed ordering of the 34 mid-level sub-topics,\n       so that the results are exactly consistent with the bootstrap results of workbook 154)\nOutput : 189_SDI_Full_Process_Results.xlsx (five-stage SDI, CI, shares, dilution correction, two-stage comparison)\n\nMethods\n----\n1. Each article belongs uniquely to one of the 34 mid-level sub-topics and is assigned by publication year to one of five stages:\n   1980-1989, 1990-1999, 2000-2009, 2010-2019, 2020-2025.\n2. SDI = 1 - sum(p_i^2); the effective number of topics = 1 / (1 - SDI) (Hill q = 2).\n3. 95% CI: within each stage, individual articles are bootstrapped with replacement (equivalent to multinomial sampling from the 34-topic distribution),\n   and SDI is recomputed; B = 10,000, random seed: seed = 42 (numpy.random.default_rng, PCG64),\n   using the 2.5% and 97.5% percentiles (percentile method, no bias correction); the five stages use the same generator in sequence.\n4. Dilution correction: with the topic shares q of all 677 articles as the pool, the expected SDI of a random sample of n articles = 1 - [1/n + (1-1/n) * sum(q_i^2)].\n5. Two-stage comparison: using the same set of 10,000 bootstrap samples, compute the SDI difference between 2020-2025 and 2000-2009;\n   observed difference = difference in point estimates; the interval uses the 2.5% and 97.5% percentiles of the difference distribution, and the one-sided proportion = the proportion of differences <= 0.\n\nRuntime environment: Python 3.8+, NumPy 1.17+ (1.24.4 is fine), openpyxl.\n"
import os
from collections import Counter

import numpy as np
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "165_677_Unified_by_164_List.xlsx")
ORDER_SRC = os.path.join(HERE, "107_Full_Mid_Level_Sub_Topic_Distribution_and_SDI_by_Stage.xlsx")
OUT = os.path.join(HERE, "189_SDI_Full_Process_Results.xlsx")

B = 10000
SEED = 42
STAGES = [("1980s", "1980-1989"), ("1990s", "1990-1999"), ("2000s", "2000-2009"),
          ("2010s", "2010-2019"), ("2020s", "2020-2025")]


def load_articles():
    "Read the period and mid-level sub-topic of the 677 articles."
    ws = load_workbook(SRC, read_only=True)["05_Article-level"]
    rows = []
    for r in ws.iter_rows(min_row=2, values_only=True):
        if r[2] in dict(STAGES).values():
            rows.append((r[2], r[3]))
    return rows


def load_theme_order():
    "Fixed ordering of the 34 mid-level sub-topics (consistent with 107/154)."
    ws = load_workbook(ORDER_SRC, read_only=True)["01_Count"]
    return [r[1] for r in ws.iter_rows(min_row=2, values_only=True) if r[1]]


def sdi_from_counts(counts):
    n = counts.sum()
    p = counts / n
    return 1.0 - float((p ** 2).sum())


def main():
    rows = load_articles()
    order = load_theme_order()
    by = {label: [] for _, label in STAGES}
    for label, theme in rows:
        by[label].append(theme)

    rng = np.random.default_rng(SEED)
    draws = {}
    res = {}
    for name, label in STAGES:
        themes = by[label]
        n = len(themes)
        counts = np.array([themes.count(t) for t in order], float)
        p = counts / n
        d_exact = 1.0 - float((p ** 2).sum())
        sim = rng.multinomial(n, p, size=B)
        sim_sdi = 1.0 - ((sim / n) ** 2).sum(axis=1)
        draws[name] = sim_sdi
        lo, hi = np.percentile(sim_sdi, [2.5, 97.5])
        res[name] = dict(n=n, sdi=round(d_exact, 4), sdi_exact=d_exact, eff=1.0 / (1.0 - d_exact), lo=lo, hi=hi,
                         counts={t: int(c) for t, c in zip(order, counts)})

    mean = sum(res[n]["sdi"] for n, _ in STAGES) / len(STAGES)
    for n, _ in STAGES:
        res[n]["dev"] = res[n]["sdi"] - mean

    # Dilution correction
    pool = [t for _, label in STAGES for t in by[label]]
    N = len(pool)
    c = Counter(pool)
    q2 = sum((v / N) ** 2 for v in c.values())
    rare = {}
    for name, _ in STAGES:
        n = res[name]["n"]
        rare[name] = dict(exp=1.0 - ((1.0 / n) + (1.0 - 1.0 / n) * q2),
                          diff=res[name]["sdi_exact"] - (1.0 - ((1.0 / n) + (1.0 - 1.0 / n) * q2)))

    # Two-stage comparison (same set of bootstrap samples)
    diff_draw = draws["2020s"] - draws["2000s"]
    d_obs = res["2020s"]["sdi"] - res["2000s"]["sdi"]
    d_lo, d_hi = np.percentile(diff_draw, [2.5, 97.5])
    p_le0 = float((diff_draw <= 0).mean())

    # ---------- Output ----------
    wb = Workbook()
    ACC = "2E5C4E"
    thin = Side(style="thin", color="D9D9D9")
    bd = Border(left=thin, right=thin, top=thin, bottom=thin)

    def style(ws, ncol, widths, center=()):
        for row in range(1, ws.max_row + 1):
            for cc in range(1, ncol + 1):
                cell = ws.cell(row=row, column=cc)
                cell.border = bd
                cell.font = Font(bold=(row == 1), color="FFFFFF" if row == 1 else "000000", size=10)
                if row == 1:
                    cell.fill = PatternFill("solid", fgColor=ACC)
                cell.alignment = Alignment(horizontal="center" if cc in center else "left",
                                           vertical="center", wrap_text=True)
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[chr(64 + i)].width = w
        ws.freeze_panes = "A2"

    # Notes
    ws = wb.active
    ws.title = "Notes"
    ws["A1"] = "Five-stage topic diversity (Simpson SDI) and bootstrap test"
    ws["A1"].font = Font(bold=True, size=13)
    notes = [
        "Data: new 677 edition (workbook 165, 05_Article-level), 677 research articles; the original 7 non-article items were replaced by no. 678-684 with the same journal, period, and mid-level sub-topic.",
        "Each article belongs uniquely to one of the 34 mid-level sub-topics and is assigned by publication year to one of the five stages: 1980-1989, 1990-1999, 2000-2009, 2010-2019, 2020-2025.",
        "SDI is reported to 4 decimal places; means and ΔSDI are computed from SDI values at 4 decimal places (hence ΔSDI for the 2020s is +0.0101, consistent with Table 9).",
        "SDI = 1 - Σp_i²; effective number of topics = 1/Σp_i² (Hill q = 2).",
        "Bootstrap: B = 10,000; seed = 42 (numpy.random.default_rng, PCG64); individual articles resampled with replacement within the stage (equivalent to multinomial sampling); 2.5%-97.5% percentile method, no bias correction; the five stages use the same generator in sequence.",
        "Dilution correction: with the topic shares of the 677 articles as the pool, expected SDI = 1 - [1/n + (1-1/n)Σq_i²].",
        "Two-stage comparison: the difference in SDI between the 2020s and the 2000s is computed using the same set of 10,000 samples; the interval is the 2.5%-97.5% percentile of the difference distribution, and the one-sided proportion is the proportion of differences ≤ 0.",
    ]
    for i, t in enumerate(notes, 3):
        ws.cell(row=i, column=1, value=t)
    ws.column_dimensions["A"].width = 130

    # 01
    ws1 = wb.create_sheet("01_Five-stage SDI")
    ws1.append(["Stage", "Year range", "Number of articles n", "SDI", "Effective number of topics", "Deviation from the mean ΔSDI", "95% CI lower bound", "95% CI upper bound"])
    for name, label in STAGES:
        v = res[name]
        ws1.append([name, label, v["n"], round(v["sdi"], 4), round(v["eff"], 2),
                    round(v["dev"], 4), round(v["lo"], 4), round(v["hi"], 4)])
    style(ws1, 8, [9, 12, 8, 9, 11, 16, 11, 11], center=tuple(range(1, 9)))

    # 02 Topic distribution
    ws2 = wb.create_sheet("02_Topic distribution")
    ws2.append(["Mid-level sub-topic"] + [name for name, _ in STAGES] + ["Total"])
    for t in order:
        row = [t] + [res[name]["counts"][t] for name, _ in STAGES]
        row.append(sum(row[1:]))
        ws2.append(row)
    ws2.append(["Total"] + [res[name]["n"] for name, _ in STAGES] + [N])
    style(ws2, 7, [20, 8, 8, 8, 8, 8, 8])

    # 03 Dilution correction
    ws3 = wb.create_sheet("03_Dilution correction")
    ws3.append(["Stage", "Number of articles n", "Observed SDI", "Expected SDI", "Observed - Expected"])
    for name, _ in STAGES:
        ws3.append([name, res[name]["n"], round(res[name]["sdi"], 4),
                    round(rare[name]["exp"], 4), round(rare[name]["diff"], 4)])
    ws3.append(["Pooled q²", None, None, round(q2, 6), None])
    style(ws3, 5, [10, 8, 10, 10, 12])

    # 04 Two-stage comparison
    ws4 = wb.create_sheet("04_Two-stage comparison")
    ws4.append(["Item", "Value"])
    ws4.append(["Comparison", "2020-2025 vs 2000-2009"])
    ws4.append(["Observed SDI difference", round(d_obs, 4)])
    ws4.append(["95% CI lower bound", round(float(d_lo), 4)])
    ws4.append(["95% CI upper bound", round(float(d_hi), 4)])
    ws4.append(["One-sided proportion (difference ≤ 0)", round(p_le0, 4)])
    ws4.append(["Bootstrap replicates / seed", f"{B} / {SEED}"])
    style(ws4, 2, [24, 30])

    wb.save(OUT)

    print("Saved:", OUT)
    print("n:", {n: res[n]["n"] for n, _ in STAGES})
    print("mean SDI:", round(mean, 4))
    for name, _ in STAGES:
        v = res[name]
        print(f"{name}: n={v['n']} SDI={v['sdi']:.4f} eff={v['eff']:.2f} dev={v['dev']:+.4f} "
              f"CI=[{v['lo']:.4f}, {v['hi']:.4f}]")
    print("rarefaction:", {n: (round(rare[n]["exp"], 4), round(rare[n]["diff"], 4)) for n, _ in STAGES})
    print(f"2020s-2000s: obs={d_obs:+.4f} CI=[{d_lo:.4f}, {d_hi:.4f}] p<=0={p_le0:.4f}")


if __name__ == "__main__":
    main()
