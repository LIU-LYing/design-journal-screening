#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"\nChange in stage share (1980s baseline)\n============================\nRead sheet 02_Share from Stage_Literature_Frequency.xlsx and compute, for the 34 mid-level sub-topics,\nthe rise and fall (in percentage points) of shares in the 1990s, 2000s, 2010s, and 2020s relative to the previous period.\n\nOutput 196_Stage_Share_Change_Period_on_Period.xlsx:\n    01_Chain difference      five-period shares + four columns of chain differences (relative to the previous period)\n    02_Diff from 1980s   cumulative difference of each period relative to the 1980s\n    03_Long table          within each comparison: first list “up” (differences in descending order), then “down” (decrease from largest to smallest), and finally “unchanged”\n    03a_Increase rank      only “up” entries, grouped by comparison and sorted from high to low within each group\n    03b_Decrease rank      only “down” entries, grouped by comparison and sorted by decrease from largest to smallest (most negative first)\n    04_Notes\n\nRuntime environment: Python 3.8+, openpyxl.\n"
import os

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.formatting.rule import ColorScaleRule

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "Stage_Literature_Frequency.xlsx")
OUT = os.path.join(HERE, "196_Stage_Share_Change_Period_on_Period.xlsx")

PERIODS = ["1980-1989", "1990-1999", "2000-2009", "2010-2019", "2020-2025"]
LABELS = ["1980s", "1990s", "2000s", "2010s", "2020s"]
EPS = 0.005          # Differences of less than 0.005 percentage points are treated as “unchanged”


def load_shares():
    ws = load_workbook(SRC, read_only=True)["02_Share"]
    rows = list(ws.iter_rows(values_only=True))
    themes = list(rows[0][2:])
    shares = {}
    for r in rows[1:]:
        if r[0] in PERIODS:
            shares[r[0]] = list(r[2:])
    return themes, shares


def build_styles(wb):
    acc = "2E5C4E"
    thin = Side(style="thin", color="D9D9D9")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    def style(ws, widths, center_from=2):
        for row in range(1, ws.max_row + 1):
            for c in range(1, ws.max_column + 1):
                cell = ws.cell(row=row, column=c)
                cell.border = border
                cell.font = Font(bold=(row == 1), color="FFFFFF" if row == 1 else "000000", size=10)
                if row == 1:
                    cell.fill = PatternFill("solid", fgColor=acc)
                cell.alignment = Alignment(horizontal="center" if c >= center_from else "left",
                                           vertical="center", wrap_text=True)
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[chr(64 + i)].width = w
        ws.freeze_panes = "B2"

    return style


def add_color_scale(ws, cell_range, low=-8, high=8):
    ws.conditional_formatting.add(cell_range, ColorScaleRule(
        start_type="num", start_value=low, start_color="C0504D",
        mid_type="num", mid_value=0, mid_color="FFFFFF",
        end_type="num", end_value=high, end_color="4F81BD"))


def main():
    themes, shares = load_shares()
    n = len(themes)

    chained = {i: [(shares[PERIODS[i]][j] - shares[PERIODS[i - 1]][j]) * 100 for j in range(n)]
               for i in range(1, 5)}
    cumulative = {i: [(shares[PERIODS[i]][j] - shares[PERIODS[0]][j]) * 100 for j in range(n)]
                  for i in range(1, 5)}

    wb = Workbook()
    style = build_styles(wb)

    # 01 Chain difference
    ws = wb.active
    ws.title = "01_Chain difference"
    ws.append(["Mid-level sub-topic"] + [f"{LABELS[i]} share" for i in range(5)] +
              [f"{LABELS[i]} vs {LABELS[i-1]}" for i in range(1, 5)])
    for j, t in enumerate(themes):
        ws.append([t] + [round(shares[p][j] * 100, 4) for p in PERIODS] +
                  [round(chained[i][j], 2) for i in range(1, 5)])
    style(ws, [20, 11, 11, 11, 11, 11, 14, 14, 14, 14])
    for r in range(2, ws.max_row + 1):
        for c in range(2, 7):
            ws.cell(row=r, column=c).number_format = "0.0"
        for c in range(7, 11):
            ws.cell(row=r, column=c).number_format = "+0.0;-0.0"
    add_color_scale(ws, f"G2:J{ws.max_row}")

    # 02 Difference from 1980s baseline
    ws2 = wb.create_sheet("02_Diff from 1980s")
    ws2.append(["Mid-level sub-topic"] + [f"{LABELS[i]} vs 1980s" for i in range(1, 5)])
    for j, t in enumerate(themes):
        ws2.append([t] + [round(cumulative[i][j], 2) for i in range(1, 5)])
    style(ws2, [20, 14, 14, 14, 14])
    for r in range(2, ws2.max_row + 1):
        for c in range(2, 6):
            ws2.cell(row=r, column=c).number_format = "+0.0;-0.0"
    add_color_scale(ws2, f"B2:E{ws2.max_row}", -10, 10)

    # 03 Long table (up and down sorted separately)
    ws3 = wb.create_sheet("03_Long table")
    ws3.append(["Mid-level sub-topic", "Comparison", "Previous period share (%)", "Current period share (%)", "Difference (percentage points)", "Direction"])
    blocks = []
    for i in range(1, 5):
        items = []
        for j, t in enumerate(themes):
            d = chained[i][j]
            items.append(dict(theme=t, cmp=f"{LABELS[i]} vs {LABELS[i-1]}",
                              pre=round(shares[PERIODS[i - 1]][j] * 100, 2),
                              post=round(shares[PERIODS[i]][j] * 100, 2),
                              diff=round(d, 2),
                              dirn="Up" if d > EPS else ("Down" if d < -EPS else "Unchanged")))
        rises = sorted([x for x in items if x["dirn"] == "Up"], key=lambda x: -x["diff"])
        falls = sorted([x for x in items if x["dirn"] == "Down"], key=lambda x: x["diff"])
        flats = [x for x in items if x["dirn"] == "Unchanged"]
        for x in rises + falls + flats:
            ws3.append([x["theme"], x["cmp"], x["pre"], x["post"], x["diff"], x["dirn"]])
        blocks.append((rises, falls))

    style(ws3, [20, 18, 12, 12, 14, 8])
    for r in range(2, ws3.max_row + 1):
        for c in (3, 4):
            ws3.cell(row=r, column=c).number_format = "0.00"
        ws3.cell(row=r, column=5).number_format = "+0.00;-0.00"

    # 03a / 03b One-direction tables
    for sheet_name, key in (("03a_Increase rank", "rises"), ("03b_Decrease rank", "falls")):
        wsx = wb.create_sheet(sheet_name)
        wsx.append(["Comparison", "Mid-level sub-topic", "Previous period share (%)", "Current period share (%)", "Difference (percentage points)"])
        for rises, falls in blocks:
            for x in (rises if key == "rises" else falls):
                wsx.append([x["cmp"], x["theme"], x["pre"], x["post"], x["diff"]])
        style(wsx, [18, 20, 12, 12, 14], center_from=1)
        for r in range(2, wsx.max_row + 1):
            for c in (3, 4):
                wsx.cell(row=r, column=c).number_format = "0.00"
            wsx.cell(row=r, column=5).number_format = "+0.00;-0.00"

    # 04 Notes
    ws4 = wb.create_sheet("04_Notes")
    ws4["A1"] = "Change in stage share (1980s baseline)"
    ws4["A1"].font = Font(bold=True, size=13)
    notes = [
        "Data: Stage_Literature_Frequency.xlsx → 02_share; stage shares for the 34 mid-level sub-topics (articles in that sub-topic ÷ total articles in that stage).",
        "Stages: 1980-1989 (1980s), 1990-1999 (1990s), 2000-2009 (2000s), 2010-2019 (2010s), 2020-2025 (2020s).",
        "01 chain difference: current-period share − previous-period share, in percentage points (pp). Example: 1990s vs 1980s = 1990s share − 1980s share.",
        "02 difference from 1980s baseline: each period's share in this table − 1980s share (cumulative difference).",
        "03 long table: within each comparison, entries are listed as 'up' (difference from high to low), then 'down' (decrease from largest to smallest), and finally 'unchanged' (|difference| ≤ 0.005 pp).",
        "03a / 03b: only 'up' or only 'down' entries are retained, grouped by comparison and sorted within groups.",
        "The original shares sum to 100%, so the 34 differences in each comparison column should sum to 0 (apart from rounding error).",
    ]
    for i, t in enumerate(notes, 3):
        ws4.cell(row=i, column=1, value=t)
    ws4.column_dimensions["A"].width = 120

    wb.save(OUT)

    print("Saved:", OUT)
    for i in range(1, 5):
        print(f"{LABELS[i]} vs {LABELS[i-1]}: total difference {sum(chained[i]):+.2f} pp | "
              f"up {len([d for d in chained[i] if d > EPS])} | "
              f"down {len([d for d in chained[i] if d < -EPS])}")


if __name__ == "__main__":
    main()
