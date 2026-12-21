#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"\nStage Transition Analysis script\n================================================\nFollowing the method in Stage_Transition_Analysis_Revised.docx:\n  Stages: 1980s, 1990s, 2000s, 2010s, 2020s\n  Term frequency: f(i,t) = total occurrences of term i across all articles of stage t (token count in the full text)\n  Delta = f(i,t) - f(i,t-1)\n  R     = (f(i,t)+1) / (f(i,t-1)+1)\n  S     = Delta + 5 * log2(R)\n  Candidate pool: top 100 TF-IDF terms of each cluster\n  Thresholds  : f(i,t) >= 8, Delta >= 7, R >= 2\n  For each cluster and stage, take the top 20 by descending S; each term retains only its first inclusion stage (can be switched to “strongest occurrence”)\n\nInput: 125_Cluster_100_Word_Matrices_by_Stage_20_Transition_Terms.xlsx\n      — six “Matrix_<cluster>” worksheets: Rank, Keyword, Total TF-IDF, 1980s…2020s, Total\nOutput: 190_Stage_Transition_Results.xlsx\n\nRuntime environment: Python 3.8+, openpyxl.\n"
import argparse
import math
import os
from collections import defaultdict

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "125_Cluster_100_Word_Matrices_by_Stage_20_Transition_Terms.xlsx")
OUT = os.path.join(HERE, "190_Stage_Transition_Results.xlsx")
STAGES = ["1980s", "1990s", "2000s", "2010s", "2020s"]
CLUSTERS = ["Design practice", "Curriculum and teaching", "Social ecology", "Visual media and craft", "Technological environments", "Design history and heritage"]
HEADERS = ["Cluster", "Stage", "Rank", "Keyword", "Previous-period frequency", "Current-period frequency", "Increment ΔF", "Smoothed ratio R", "Transition score S"]


def load_matrix():
    "Return {cluster: [{keyword, tfidf, f:[5 stages]}, ...]}"
    wb = load_workbook(SRC, read_only=True)
    data = {}
    for b in CLUSTERS:
        ws = wb[f"matrix_{b}"]
        rows = []
        for r in ws.iter_rows(min_row=2, values_only=True):
            if not r[1]:
                continue
            rows.append(dict(keyword=r[1], tfidf=r[2], f=[r[3], r[4], r[5], r[6], r[7]]))
        data[b] = rows
    return data


def events_for_cluster(rows, weight=5.0, f_min=8, d_min=7, r_min=2.0):
    "Strictly qualifying transition events (t=1..4, i.e. 1990s–2020s)."
    out = []
    for i in range(1, 5):
        for row in rows:
            ft = row["f"][i]
            fp = row["f"][i - 1]
            d = ft - fp
            if ft < f_min or d < d_min:
                continue
            R = (ft + 1) / (fp + 1)
            if R < r_min:
                continue
            out.append(dict(cluster=None, period=STAGES[i], keyword=row["keyword"],
                            fp=fp, ft=ft, delta=d, R=R,
                            S=d + weight * math.log2(R)))
    return out


def dedupe(events, rule="first", weight=5.0):
    "Each term is retained only once across stages: first = first inclusion stage; strongest = stage with the highest score."
    best = {}
    for e in events:
        k = e["keyword"]
        if k not in best:
            best[k] = e
        elif rule == "strongest" and e["S"] > best[k]["S"]:
            best[k] = e
        elif rule == "first":
            if STAGES.index(e["period"]) < STAGES.index(best[k]["period"]):
                best[k] = e
    return sorted(best.values(), key=lambda e: (-e["S"], e["keyword"]))


def new_exit(rows, f_min=8):
    "New: previous period = 0 and current period >= f_min; exiting: previous period >= f_min and current period = 0."
    out = []
    for i in range(1, 5):
        for row in rows:
            ft, fp = row["f"][i], row["f"][i - 1]
            if fp == 0 and ft >= f_min:
                out.append(dict(cluster=None, period=STAGES[i], keyword=row["keyword"],
                                type="New", fp=fp, ft=ft))
            elif fp >= f_min and ft == 0:
                out.append(dict(cluster=None, period=STAGES[i], keyword=row["keyword"],
                                type="Exiting", fp=fp, ft=ft))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default=SRC)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--weight", type=float, default=5.0)
    ap.add_argument("--f-min", type=int, default=8)
    ap.add_argument("--delta-min", type=int, default=7)
    ap.add_argument("--r-min", type=float, default=2.0)
    ap.add_argument("--top", type=int, default=20)
    args = ap.parse_args()

    data = {b: load_matrix()[b] for b in CLUSTERS}

    all_events = []
    per_stage_top = []
    for b in CLUSTERS:
        ev = events_for_cluster(data[b], args.weight, args.f_min, args.delta_min, args.r_min)
        for e in ev:
            e["cluster"] = b
        all_events += ev
        # Top N per stage
        by_stage = defaultdict(list)
        for e in ev:
            by_stage[e["period"]].append(e)
        for stage, lst in by_stage.items():
            lst.sort(key=lambda e: (-e["S"], e["keyword"]))
            for rank, e in enumerate(lst[:args.top], 1):
                per_stage_top.append(dict(e, rank=rank))

    # Per cluster: first inclusion / strongest occurrence
    first_by = {}
    strongest_by = {}
    for b in CLUSTERS:
        ev = [e for e in all_events if e["cluster"] == b]
        first_by[b] = dedupe(ev, "first")[:args.top]
        strongest_by[b] = dedupe(ev, "strongest")[:args.top]

    new_exit_rows = []
    for b in CLUSTERS:
        for e in new_exit(data[b], args.f_min):
            e["cluster"] = b
            new_exit_rows.append(e)

    # ---------- Output ----------
    wb = Workbook()
    ACC = "2E5C4E"
    thin = Side(style="thin", color="D9D9D9")
    bd = Border(left=thin, right=thin, top=thin, bottom=thin)

    def style(ws, widths):
        for row in range(1, ws.max_row + 1):
            for c in range(1, ws.max_column + 1):
                cell = ws.cell(row=row, column=c)
                cell.border = bd
                cell.font = Font(bold=(row == 1), color="FFFFFF" if row == 1 else "000000", size=10)
                if row == 1:
                    cell.fill = PatternFill("solid", fgColor=ACC)
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[chr(64 + i)].width = w
        ws.freeze_panes = "A2"

    # Notes
    ws0 = wb.active
    ws0.title = "00_Notes"
    ws0["A1"] = "Stage transition analysis (revised method)"
    ws0["A1"].font = Font(bold=True, size=13)
    notes = [
        "Candidate terms: top 100 TF-IDF terms for each cluster (from the six “Matrix_<cluster>” sheets in workbook 125).",
        "Term frequency f(i,t): total occurrences of the term in all articles of stage t (token count in the full text).",
        "Δ(i,t) = f(i,t) − f(i,t−1);R(i,t) = [f(i,t)+1]/[f(i,t−1)+1];S(i,t) = Δ + 5·log2(R).",
        "Thresholds: f(i,t) ≥ 8, Δ ≥ 7, R ≥ 2; the top 20 per cluster per stage are taken by descending S.",
        "Deduplication: each term is retained only once across stages — this script reports both “first inclusion” (revised text definition) and “strongest occurrence” (the old definition in 124, for checking).",
        "New: f(i,t−1)=0 and f(i,t)≥8; exiting: f(i,t−1)≥8 and f(i,t)=0.",
        "Stages: 1980s, 1990s, 2000s, 2010s, 2020s; the 2020s covers only 6 years and serves as a trend reference.",
    ]
    for i, t in enumerate(notes, 3):
        ws0.cell(row=i, column=1, value=t)
    ws0.column_dimensions["A"].width = 120

    def write_events(title, rows, with_rank=False):
        ws = wb.create_sheet(title)
        hdr = (["Rank"] if with_rank else []) + ["Cluster", "Stage", "Keyword", "Previous-period frequency", "Current-period frequency", "Increment ΔF", "Smoothed ratio R", "Transition score S"]
        ws.append(hdr)
        for e in rows:
            row = ([e["rank"]] if with_rank else []) + [e["cluster"], e["period"], e["keyword"],
                                                        e["fp"], e["ft"], e["delta"], round(e["R"], 2), round(e["S"], 1)]
            ws.append(row)
        style(ws, ([6] if with_rank else []) + [14, 8, 18, 10, 10, 10, 10, 12])

    write_events("01_Top20 per stage", per_stage_top, with_rank=True)

    # First inclusion
    ws2 = wb.create_sheet("02_First inclusion")
    ws2.append(HEADERS)
    for b in CLUSTERS:
        for rank, e in enumerate(first_by[b], 1):
            ws2.append([b, e["period"], rank, e["keyword"], e["fp"], e["ft"],
                        e["delta"], round(e["R"], 2), round(e["S"], 1)])
    style(ws2, [14, 8, 6, 18, 10, 10, 10, 10, 12])

    # Strongest occurrence
    ws3 = wb.create_sheet("03_Strongest occurrence")
    ws3.append(HEADERS)
    for b in CLUSTERS:
        for rank, e in enumerate(strongest_by[b], 1):
            ws3.append([b, e["period"], rank, e["keyword"], e["fp"], e["ft"],
                        e["delta"], round(e["R"], 2), round(e["S"], 1)])
    style(ws3, [14, 8, 6, 18, 10, 10, 10, 10, 12])

    # New/exiting
    ws4 = wb.create_sheet("04_New and exiting terms")
    ws4.append(["Cluster", "Stage", "Type", "Keyword", "Previous-period frequency", "Current-period frequency"])
    for e in new_exit_rows:
        ws4.append([e["cluster"], e["period"], e["type"], e["keyword"], e["fp"], e["ft"]])
    style(ws4, [14, 8, 8, 18, 10, 10])

    # All meet the threshold
    write_events("05_All meet the threshold", all_events)

    wb.save(args.out)
    print("Saved:", args.out)
    print("strict events:", len(all_events))
    for b in CLUSTERS:
        print(f"{b}: per-stage top20={sum(1 for e in per_stage_top if e['cluster']==b)}, "
              f"first={len(first_by[b])}, strongest={len(strongest_by[b])}")
    for b in CLUSTERS:
        print("\n[" + b + "] Top 20 per stage:")
        for stage in STAGES[1:]:
            lst = [e for e in per_stage_top if e["cluster"] == b and e["period"] == stage]
            if lst:
                print("  " + stage + ": " + ", ".join(f"{e['keyword']}({e['fp']}→{e['ft']})" for e in lst))


if __name__ == "__main__":
    main()
