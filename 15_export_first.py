import os, json, re, math, collections
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from paths import BASE, OUT_DIR
OUT = os.path.join(OUT_DIR, "设计学四刊_关键词文献筛选表.xlsx")

rows = json.load(open(f"{BASE}/final_rows_all2.json"))
KW = ['education', 'training', 'teaching', 'learning', 'drilling']

JOURNALS = [
    dict(name="Design History", sheet="Design History", texts=1706, cands=393, color="8EA9DB", screen="教育五词"),
    dict(name="Design Issues", sheet="Design Issues", texts=1238, cands=353, color="A9D08E", screen="教育五词"),
    dict(name="Design Studies", sheet="Design Studies", texts=1314, cands=470, color="F4B183", screen="教育五词"),
    dict(name="Int. J. Art & Design Education", sheet="IJA&DE", texts=1437, cands=1040, color="FFD966", screen="design"),
]
ORDER = [j['name'] for j in JOURNALS]
by_j = collections.Counter(r['journal'] for r in rows)

NAVY = "1F3864"; BLUE = "2E75B6"; LIGHT = "D9E2F3"; BAND = "F2F6FC"; GREY = "7F7F7F"
thin = Side(style="thin", color="D0D7E5")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
HFONT = Font(name="Arial", size=10, bold=True, color="FFFFFF")
BFONT = Font(name="Arial", size=10)
HFILL = PatternFill("solid", fgColor=NAVY)
BANDFILL = PatternFill("solid", fgColor=BAND)

COLS = [("序号", 6), ("期刊", 30), ("出版时间", 11), ("作者", 34), ("标题", 78),
        ("刊号（卷/期）", 18), ("页码", 12), ("匹配关键词", 24), ("全文出现次数", 11), ("DOI", 38)]

def write_table(ws, data, start_row=1):
    for c, (name, width) in enumerate(COLS, 1):
        cell = ws.cell(row=start_row, column=c, value=name)
        cell.font = HFONT; cell.fill = HFILL; cell.border = BORDER
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(c)].width = width
    ws.row_dimensions[start_row].height = 34
    for i, r in enumerate(data, 1):
        rw = start_row + i
        vals = [i, r['journal'], r['date'], r['authors'], r['title'], r['issue_str'],
                r['pages'], r['kw_str'], r['full_hits'], r['doi']]
        for c, v in enumerate(vals, 1):
            cell = ws.cell(row=rw, column=c, value=v)
            cell.font = BFONT
            cell.border = BORDER
            cell.alignment = Alignment(
                horizontal="center" if c in (1, 3, 7, 9) else "left",
                vertical="top", wrap_text=c in (2, 4, 5, 6, 8))
            if i % 2 == 0:
                cell.fill = BANDFILL
        if r['doi']:
            dc = ws.cell(row=rw, column=10)
            dc.hyperlink = "https://doi.org/" + r['doi']
            dc.font = Font(name="Arial", size=10, color=BLUE, underline="single")
        lines = max(math.ceil(len(r['title']) / 88), math.ceil(len(r['authors']) / 40),
                    math.ceil(len(r['journal']) / 34), math.ceil(len(r['kw_str']) / 30), 1)
        ws.row_dimensions[rw].height = min(14.5 * lines + 3, 72)
    ws.freeze_panes = ws.cell(row=start_row + 1, column=1)
    ws.auto_filter.ref = f"A{start_row}:J{start_row + len(data)}"
    ws.sheet_view.zoomScale = 100

wb = Workbook()

# ---------------- README ----------------
ws = wb.active
ws.title = "说明"
ws.sheet_properties.tabColor = NAVY
ws.sheet_view.showGridLines = False
for k, v in {"A": 4, "B": 30, "C": 30, "D": 24, "E": 16, "F": 4}.items():
    ws.column_dimensions[k].width = v

ws.merge_cells("B2:E2")
t = ws["B2"]; t.value = "设计学期刊关键词文献筛选表"
t.font = Font(name="Arial", size=18, bold=True, color=NAVY)
t.alignment = Alignment(vertical="center")
ws.row_dimensions[2].height = 38

ws.merge_cells("B3:E3")
s = ws["B3"]; s.value = "前三刊：education / training / teaching / learning / drilling　｜　IJA&DE：design"
s.font = Font(name="Arial", size=11, color=GREY)
ws.row_dimensions[3].height = 20

def section(row, text):
    ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=5)
    c = ws.cell(row=row, column=2, value=text)
    c.font = Font(name="Arial", size=11, bold=True, color=NAVY)
    c.fill = PatternFill("solid", fgColor=LIGHT)
    c.alignment = Alignment(vertical="center")
    for col in range(2, 6):
        ws.cell(row=row, column=col).border = Border(bottom=Side(style="thin", color=BLUE))
    ws.row_dimensions[row].height = 24

def disp_len(text):
    return sum(2 if ord(ch) > 127 else 1 for ch in text)

def para(row, text, height=None):
    need = 17 * math.ceil(disp_len(text) / 130)
    height = max(height or 18, need)
    ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=5)
    c = ws.cell(row=row, column=2, value=text)
    c.font = BFONT
    c.alignment = Alignment(vertical="top", wrap_text=True)
    ws.row_dimensions[row].height = height

section(5, "一、数据来源")
para(6, "原始文件：TXT(1).zip（桌面）。包含 4 本期刊的全文 TXT，本次四本全部纳入筛选。", 18)
para(7, "Design History 1,706 篇；Design Issues 1,238 篇；Design Studies 1,314 篇；Int. J. Art & Design Education 1,437 篇。", 18)
para(8, "四刊合计 5,695 篇。IJA&DE 即 International Journal of Art & Design Education（ISSN 1476-8062 / 1476-8070）。", 18)

section(10, "二、筛选方法")
para(11, "1. 前三刊检索词：education、training、teaching、learning、drilling，按词形变化匹配（educat*、train*、teach*、learn*、drill*）。", 18)
para(12, "2. IJA&DE 改用 design（design / designs / designed / designing）单独筛选，不再使用上述五个教育词。", 18)
para(13, "3. 检索范围：标题 + 摘要/关键词 + 正文开头（前 2,500 字符）；仅正文深处顺带出现的词不计入，以免范围过宽。", 18)
para(14, "4. 命中后逐篇核对元数据：以文内 DOI 或题名调取 Crossref 记录，确保时间、作者、标题、卷期、页码一致。", 18)
para(15, "5. 剔除书评、短评、社论、书讯、讣告、索引、无署名通知、会议信息、残页及重复记录，只保留研究性文章。", 18)

section(17, "三、筛选结果")
hdr = ["期刊", "文本总数", "关键词初筛命中", "最终纳入"]
for i, h in enumerate(hdr):
    c = ws.cell(row=18, column=2 + i, value=h)
    c.font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
    c.fill = PatternFill("solid", fgColor=BLUE)
    c.alignment = Alignment(horizontal="center", vertical="center")
    c.border = BORDER
ws.row_dimensions[18].height = 22

r0 = 19
for i, j in enumerate(JOURNALS):
    vals = [j['name'], j['texts'], j['cands'], by_j[j['name']]]
    for c, v in enumerate(vals, 2):
        cell = ws.cell(row=r0 + i, column=c, value=v)
        cell.font = BFONT; cell.border = BORDER
        cell.alignment = Alignment(horizontal="center" if c > 2 else "left", vertical="center")
        if i % 2 == 1:
            cell.fill = BANDFILL
    ws.row_dimensions[r0 + i].height = 20

tot_texts = sum(j['texts'] for j in JOURNALS)
tot_cands = sum(j['cands'] for j in JOURNALS)
tot_rows = len(rows)
vals = ["合计", tot_texts, tot_cands, tot_rows]
for c, v in enumerate(vals, 2):
    cell = ws.cell(row=r0 + 4, column=c, value=v)
    cell.font = Font(name="Arial", size=10, bold=True)
    cell.fill = PatternFill("solid", fgColor=LIGHT)
    cell.border = BORDER
    cell.alignment = Alignment(horizontal="center" if c > 2 else "left", vertical="center")

removed = tot_cands - tot_rows
para(24, f"初筛命中 {tot_cands:,} 篇，剔除 {removed} 篇非研究性条目（含书评/短评约 230 篇），最终纳入 {tot_rows:,} 篇。", 18)

section(26, "四、字段说明")
fields = [("序号", "表内顺序号，各表独立编号"),
          ("期刊", "Design History / Design Issues / Design Studies / Int. J. Art & Design Education"),
          ("出版时间", "年-月，取自 Crossref 印刷出版日期；源数据无月份者仅标年份"),
          ("作者", "多作者以分号分隔；书评已剔除，此处均为文章作者"),
          ("标题", "文章标题，以 Crossref 题录为准，已清理排版标记"),
          ("刊号（卷/期）", "如 Vol. 27, No. 3。Design Studies 2016 年起不再编期号，部分条目仅有卷号"),
          ("页码", "起止页码；部分在线优先出版文章为文章编号（如 epv040、101329）"),
          ("匹配关键词", "该文在检索范围内命中的检索词；前三刊可多个，IJA&DE 为 design"),
          ("全文出现次数", "检索词在全文中的合计出现次数（IJA&DE 为 design），仅供参考，未参与筛选"),
          ("DOI", "数字对象标识符，可点击跳转；无 DOI 者留空")]
for i, (f, d) in enumerate(fields):
    rr = 27 + i
    a = ws.cell(row=rr, column=2, value=f)
    a.font = Font(name="Arial", size=10, bold=True)
    a.alignment = Alignment(vertical="top", wrap_text=True)
    ws.merge_cells(start_row=rr, start_column=3, end_row=rr, end_column=5)
    b = ws.cell(row=rr, column=3, value=d)
    b.font = BFONT
    b.alignment = Alignment(vertical="top", wrap_text=True)
    for col in range(2, 6):
        ws.cell(row=rr, column=col).border = BORDER
    ws.row_dimensions[rr].height = 30 if len(d) > 30 else 20

section(39, "五、使用提示")
para(40, "1. 各分刊表已按“期刊—出版时间—卷—期—页码”排序，可直接用于文献综述或年表整理。", 18)
para(41, "2. 全部文献表含“期刊”列，可按刊筛选；表头均已启用筛选与冻结。", 18)
para(42, "3. “关键词统计”表可看各刊筛选词与六个词的篇数分布；“年度分布”表可看各刊逐年趋势。", 18)
para(43, "4. design 领域的 education / learning 常出现在设计教育、设计认知、工作室教学等主题，建议结合摘要二次判读。", 30)
para(44, "5. 元数据以 Crossref 为准；个别早期扫描件或缺期号、或缺页码，已在相应单元格留空，未作推测。", 30)
para(45, "6. Design Issues 2024–2025 年采用重新整理的单篇 TXT（88 篇，每篇含标题、作者、卷期页、DOI），按同一口径筛得 20 篇（2024 年 11 篇、2025 年 9 篇）。", 34)

# ---------------- data sheets ----------------
ws_all = wb.create_sheet("全部文献")
ws_all.sheet_properties.tabColor = BLUE
write_table(ws_all, rows)

for j in JOURNALS:
    sub = [r for r in rows if r['journal'] == j['name']]
    sh = wb.create_sheet(j['sheet'])
    sh.sheet_properties.tabColor = j['color']
    write_table(sh, sub)

# ---------------- keyword stats ----------------
TERMS6 = [('education', re.compile(r'\beducat\w*\b', re.I)),
          ('training', re.compile(r'\btrain\w*\b', re.I)),
          ('teaching', re.compile(r'\bteach\w*\b', re.I)),
          ('learning', re.compile(r'\blearn\w*\b', re.I)),
          ('drilling', re.compile(r'\bdrill\w*\b', re.I)),
          ('design', re.compile(r'\bdesign(?:s|ed|ing)?\b', re.I))]

present = {}
for r in rows:
    head = open(f"{BASE}/text/" + r['file'], encoding='utf-8', errors='replace').read()[:2500]
    present[r['file']] = {name for name, rx in TERMS6 if rx.search(head)}

ws_k = wb.create_sheet("关键词统计")
ws_k.sheet_properties.tabColor = "BFBFBF"
ws_k.sheet_view.showGridLines = False
ws_k.merge_cells("A1:I1")
c = ws_k["A1"]; c.value = "各刊纳入文献的检索词分布（单位：篇，可重复计数）"
c.font = Font(name="Arial", size=13, bold=True, color=NAVY)
ws_k.row_dimensions[1].height = 28

heads = ["期刊", "本刊筛选词", "文献数"] + [k.capitalize() for k in KW] + ["Design"]
for i, h in enumerate(heads, 1):
    cell = ws_k.cell(row=3, column=i, value=h)
    cell.font = HFONT; cell.fill = HFILL; cell.border = BORDER
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
ws_k.row_dimensions[3].height = 24
for i, w in enumerate([30, 12, 10, 12, 12, 12, 12, 12, 12], 1):
    ws_k.column_dimensions[get_column_letter(i)].width = w

for i, j in enumerate(JOURNALS, 4):
    sub = [r for r in rows if r['journal'] == j['name']]
    vals = [j['name'], j['screen'], len(sub)] + [sum(1 for r in sub if k in present[r['file']]) for k, _ in TERMS6]
    for col, v in enumerate(vals, 1):
        cell = ws_k.cell(row=i, column=col, value=v)
        cell.font = BFONT; cell.border = BORDER
        cell.alignment = Alignment(horizontal="center" if col > 2 else "left", vertical="center")
        if i % 2 == 0:
            cell.fill = BANDFILL
    ws_k.row_dimensions[i].height = 20

vals = ["合计", "—", tot_rows] + [sum(1 for r in rows if k in present[r['file']]) for k, _ in TERMS6]
for col, v in enumerate(vals, 1):
    cell = ws_k.cell(row=8, column=col, value=v)
    cell.font = Font(name="Arial", size=10, bold=True)
    cell.fill = PatternFill("solid", fgColor=LIGHT)
    cell.border = BORDER
    cell.alignment = Alignment(horizontal="center" if col > 2 else "left", vertical="center")

ws_k.merge_cells("A10:I10")
note = ws_k["A10"]
note.value = "注：IJA&DE 以 design 单词筛选，其余三刊以五个教育词筛选；六列数字为各刊纳入文献中相应词的出现篇数，供对照参考。"
note.font = Font(name="Arial", size=9, color=GREY)
note.alignment = Alignment(vertical="center", wrap_text=True)
ws_k.row_dimensions[10].height = 30

# ---------------- year distribution ----------------
ws_y = wb.create_sheet("年度分布")
ws_y.sheet_properties.tabColor = "BFBFBF"
ws_y.sheet_view.showGridLines = False
ws_y.merge_cells("A1:F1")
c = ws_y["A1"]; c.value = "纳入文献的年度分布"
c.font = Font(name="Arial", size=13, bold=True, color=NAVY)
ws_y.row_dimensions[1].height = 28
heads = ["年份"] + [j['name'] for j in JOURNALS] + ["合计"]
for i, h in enumerate(heads, 1):
    cell = ws_y.cell(row=3, column=i, value=h)
    cell.font = HFONT; cell.fill = HFILL; cell.border = BORDER
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
ws_y.row_dimensions[3].height = 30
for i, w in enumerate([10, 16, 15, 15, 22, 10], 1):
    ws_y.column_dimensions[get_column_letter(i)].width = w

years = sorted({int(str(r['date'])[:4]) for r in rows})
ycount = collections.Counter((int(str(r['date'])[:4]), r['journal']) for r in rows)
for i, y in enumerate(years, 4):
    vals = [y] + [ycount[(y, j['name'])] for j in JOURNALS] + [sum(ycount[(y, j['name'])] for j in JOURNALS)]
    for col, v in enumerate(vals, 1):
        cell = ws_y.cell(row=i, column=col, value=v)
        cell.font = BFONT; cell.border = BORDER
        cell.alignment = Alignment(horizontal="center", vertical="center")
        if i % 2 == 1:
            cell.fill = BANDFILL
last = 4 + len(years)
vals = ["合计"] + [by_j[j['name']] for j in JOURNALS] + [tot_rows]
for col, v in enumerate(vals, 1):
    cell = ws_y.cell(row=last, column=col, value=v)
    cell.font = Font(name="Arial", size=10, bold=True)
    cell.fill = PatternFill("solid", fgColor=LIGHT)
    cell.border = BORDER
    cell.alignment = Alignment(horizontal="center" if col > 1 else "left", vertical="center")

for sheet in wb.worksheets[1:]:
    sheet.print_title_rows = "1:1"
    sheet.page_setup.orientation = "landscape"
    sheet.page_setup.fitToWidth = 1
    sheet.sheet_properties.pageSetUpPr.fitToPage = True

wb.save(OUT)
print("saved", OUT, len(rows))
