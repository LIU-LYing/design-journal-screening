#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"\nTop-N keywords per stage ranked by mean TF-IDF.\n\nProtocol (same as the reference file \"Top 50 keywords per stage by mean TF-IDF.docx\"):\n  1) For each stage, count how many articles contain each keyword.\n  2) Keep the top POOL_SIZE keywords by (number of articles containing, total TF-IDF).\n  3) Among those, rank by mean TF-IDF = total TF-IDF / number of articles with a numeric value.\n  4) Output the first TOP_N rows for each of the five stages.\n\nInput : 34_Article_Keywords_Full_Translation_Title.xlsx  -> sheet \"02_Article keywords\"\nOutput: Top 50 keywords per stage by mean TF-IDF.docx\n\nUsage:\n    python 181_top50_stage_tfidf.py\n    python 181_top50_stage_tfidf.py --top 50 --pool 50 --out \"Top 50 keywords per stage by mean TF-IDF.docx\"\n"
import argparse
from collections import defaultdict

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

PERIODS = ["1980s", "1990s", "2000s", "2010s", "2020s"]
HEADERS = ["Rank", "Keyword", "Articles containing the word", "Share", "Total TF-IDF", "Mean TF-IDF"]
COL_WIDTHS_CM = [1.4, 5.2, 3.2, 2.0, 2.6, 2.6]
INK = RGBColor(0x1F, 0x2A, 0x33)
GREY = RGBColor(0x5A, 0x6A, 0x62)
ACCENT = RGBColor(0x2E, 0x5C, 0x4E)
LATIN = "Times New Roman"
EAST_ASIA = "Songti SC"


def stage_of(year):
    y = int(year)
    return PERIODS[0] if y < 1990 else PERIODS[1] if y < 2000 else PERIODS[2] if y < 2010 else PERIODS[3] if y < 2020 else PERIODS[4]


def set_font(run, size=9, bold=False, color=INK):
    run.font.name = LATIN
    run.font.size = Pt(size)
    run.bold = bold
    run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.append(rf)
    rf.set(qn("w:eastAsia"), EAST_ASIA)
    rf.set(qn("w:ascii"), LATIN)
    rf.set(qn("w:hAnsi"), LATIN)


def shade(cell, fill):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcpr.append(shd)


def compute(path):
    """Return (docs_per_stage, stats) where stats[stage][keyword] = [n, total_tfidf, n_numeric]."""
    stat = defaultdict(lambda: defaultdict(lambda: [0, 0.0, 0]))
    docs = defaultdict(int)
    ws = load_workbook(path, read_only=True)["02_Article keywords"]
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or not row[1]:            # 01 No., 02 Journal
            continue
        stage = row[2] or stage_of(row[3])   # 03 Stage / 04 Year
        docs[stage] += 1
        keywords = [k.strip() for k in str(row[6] or "").split(";") if k.strip()]
        values = []
        for v in str(row[8] or "").split(";"):
            try:
                values.append(float(v))
            except ValueError:
                values.append(0.0)
        seen = set()
        for kw, val in zip(keywords, values):
            if kw in seen:                  # count each keyword once per article
                continue
            seen.add(kw)
            stat[stage][kw][0] += 1
            if val > 0:
                stat[stage][kw][1] += val
                stat[stage][kw][2] += 1
    return docs, stat


def top_keywords(stat, stage, top_n, pool_size):
    items = list(stat[stage].items())
    # Step 1: high-frequency pool (same rule as the reference file)
    pool = sorted(items, key=lambda kv: (-kv[1][0], -kv[1][1]))[:pool_size]
    # Step 2: sort the pool by mean TF-IDF
    pool = sorted(pool, key=lambda kv: (-(kv[1][1] / kv[1][2]) if kv[1][2] else float("inf"),
                                        -kv[1][0], kv[0]))
    return pool[:top_n]


def build_docx(docs, rows_by_stage, top_n, pool_size, out_path):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.2)
    sec.top_margin = sec.bottom_margin = Cm(2.0)
    normal = doc.styles["Normal"]
    normal.font.name = LATIN
    normal.font.size = Pt(9)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), EAST_ASIA)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(p.add_run(f"Top {top_n} high-frequency keywords by stage and their TF-IDF values"), size=16, bold=True)

    p = doc.add_paragraph()
    set_font(p.add_run(
        "Note: articles containing the word = number of articles in the stage that contain the word; "
        "total TF-IDF = sum of the TF-IDF values of all articles in the stage that contain the word; "
        "mean = total / number of articles with a numeric value (a missing value is shown as \u2014). "
        f"Rows are sorted by mean TF-IDF in descending order (the word list is still the top {pool_size} "
        "by number of articles containing the word; the table shows the first "
        f"{top_n})."), size=8.5, color=GREY)

    for idx, stage in enumerate(PERIODS, start=1):
        cap = doc.add_paragraph()
        cap.paragraph_format.space_before = Pt(6)
        cap.paragraph_format.space_after = Pt(3)
        set_font(cap.add_run(f"Table {idx}. Top {top_n} keywords in the {stage} ({docs[stage]} articles)"),
                 size=10.5, bold=True, color=ACCENT)

        table = doc.add_table(rows=1, cols=len(HEADERS))
        table.style = "Table Grid"
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        for i, w in enumerate(COL_WIDTHS_CM):
            table.columns[i].width = Cm(w)
            for row in table.rows:
                row.cells[i].width = Cm(w)

        for i, text in enumerate(HEADERS):
            cell = table.rows[0].cells[i]
            shade(cell, "EDF1EE")
            par = cell.paragraphs[0]
            par.alignment = WD_ALIGN_PARAGRAPH.CENTER
            set_font(par.add_run(text), size=8.5, bold=True)

        for rank, (kw, (n, total, n_num)) in enumerate(rows_by_stage[stage], start=1):
            cells = table.add_row().cells
            mean = total / n_num if n_num else None
            vals = [str(rank), kw, str(n), f"{n / docs[stage] * 100:.1f}%",
                    f"{total:.3f}", f"{mean:.3f}" if mean is not None else "\u2014"]
            for i, val in enumerate(vals):
                par = cells[i].paragraphs[0]
                par.alignment = WD_ALIGN_PARAGRAPH.LEFT if i == 1 else WD_ALIGN_PARAGRAPH.CENTER
                set_font(par.add_run(val), size=8.5)

    doc.save(out_path)


def build_xlsx(docs, rows_by_stage, top_n, pool_size, out_path):
    wb = Workbook()
    ACC = "2E5C4E"
    thin = Side(style="thin", color="D9D9D9")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    headers = ["Rank", "Keyword", "Articles containing the word", "Share", "Total TF-IDF", "Mean TF-IDF"]

    def style(ws, widths, ratios=None, left_col=2):
        for row in range(1, ws.max_row + 1):
            for c in range(1, ws.max_column + 1):
                cell = ws.cell(row=row, column=c)
                cell.border = border
                cell.font = Font(bold=(row == 1), color="FFFFFF" if row == 1 else "000000", size=10)
                if row == 1:
                    cell.fill = PatternFill("solid", fgColor=ACC)
                cell.alignment = Alignment(horizontal="center" if c != left_col else "left", vertical="center")
        if ratios:
            for row in range(2, ws.max_row + 1):
                for col, fmt in ratios:
                    ws.cell(row=row, column=col).number_format = fmt
        for i, w in enumerate(widths, start=1):
            ws.column_dimensions[get_column_letter(i)].width = w
        ws.freeze_panes = "A2"

    def write_rows(ws, stage):
        for rank, (kw, (n, total, n_num)) in enumerate(rows_by_stage[stage], start=1):
            mean = total / n_num if n_num else None
            ws.append([rank, kw, n, n / docs[stage], total, mean])

    # 1) long table across stages
    ws_all = wb.active
    ws_all.title = "All stages"
    ws_all.append(["Stage"] + headers)
    for stage in PERIODS:
        for rank, (kw, (n, total, n_num)) in enumerate(rows_by_stage[stage], start=1):
            mean = total / n_num if n_num else None
            ws_all.append([stage, rank, kw, n, n / docs[stage], total, mean])
    style(ws_all, [12, 7, 24, 28, 9, 12, 12], ratios=[(5, "0.0%"), (6, "0.000"), (7, "0.000")], left_col=3)

    # 2) one sheet per stage
    for idx, stage in enumerate(PERIODS, start=1):
        ws = wb.create_sheet(f"{idx}. {stage}")
        ws.append(headers)
        write_rows(ws, stage)
        style(ws, [7, 24, 28, 9, 12, 12], ratios=[(4, "0.0%"), (5, "0.000"), (6, "0.000")], left_col=2)

    # 3) note sheet at the front
    ws_note = wb.create_sheet("Note", 0)
    ws_note["A1"] = f"Top {top_n} high-frequency keywords by stage and their TF-IDF values"
    ws_note["A1"].font = Font(bold=True, size=13)
    ws_note["A3"] = ("Selection: for each stage, the top %d keywords by number of articles containing the word "
                     "(high-frequency pool), then ranked by mean TF-IDF in descending order; the table shows the first %d."
                     % (pool_size, top_n))
    ws_note["A4"] = ("Articles containing the word = number of articles in the stage that contain the word; "
                     "total TF-IDF = sum of the TF-IDF values of all articles in the stage that contain the word; "
                     "mean = total / number of articles with a numeric value (a missing value is shown as \u2014).")
    ws_note["A6"] = "Stage article counts: " + "; ".join(f"{s} = {docs[s]}" for s in PERIODS)
    ws_note.column_dimensions["A"].width = 130
    for r in (3, 4):
        ws_note.cell(row=r, column=1).alignment = Alignment(wrap_text=True)
    wb.save(out_path)


def main():
    ap = argparse.ArgumentParser(description="Top-N keywords per stage ranked by mean TF-IDF")
    here = __file__.rsplit("/", 1)[0]
    ap.add_argument("--input", default=f"{here}/34_Article_Keywords_Full_Translation_Title.xlsx")
    ap.add_argument("--out", default=f"{here}/Top 50 keywords per stage by mean TF-IDF.docx")
    ap.add_argument("--top", type=int, default=50, help="rows kept per stage (default 50)")
    ap.add_argument("--pool", type=int, default=50,
                    help="high-frequency pool size before ranking by mean (default 50, same as the reference file)")
    ap.add_argument("--xlsx-out", default=f"{here}/Top 50 keywords per stage by mean TF-IDF.xlsx")
    args = ap.parse_args()

    docs, stat = compute(args.input)
    rows = {s: top_keywords(stat, s, args.top, args.pool) for s in PERIODS}
    build_docx(docs, rows, args.top, args.pool, args.out)
    build_xlsx(docs, rows, args.top, args.pool, args.xlsx_out)

    print("Stage article counts:", dict(docs))
    for s in PERIODS:
        print(f"\n{s}:")
        for i, (kw, (n, total, n_num)) in enumerate(rows[s], 1):
            print(f"{i:2d}. {kw:<22s} n={n:3d} total={total:7.3f} mean={(total / n_num if n_num else float('nan')):.3f}")
    print("\nSaved:", args.out)
    print("Saved:", args.xlsx_out)


if __name__ == "__main__":
    main()
