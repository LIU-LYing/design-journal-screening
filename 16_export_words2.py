import os, json, math, collections
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from paths import BASE, OUT_DIR
OUT = os.path.join(OUT_DIR, "设计学四刊_二次筛选_分刊表.xlsx")
d = json.load(open(f"{BASE}/second_pass2.json"))
rows = d['rows']
terms = d['terms']
n_total = d['n_total']
term_freq = d['term_freq']
base_by = collections.Counter(r['journal'] for r in json.load(open(f"{BASE}/final_rows_all2.json")))

EDU = {'learner','student','novice','undergraduate student','postgraduate student','educator','teacher',
       'instructor','faculty','tutor','professor','pedagogy','studio','teaching','workshop',
       'pedagogical reflection','teaching reflection','learning outcome'}
HIST = {'history-oriented','historical','archival research','primary source analysis','historical material',
        'history','historical thinking','historical awareness','historiographical'}

JOURNALS = [
    ("Design History", "Design History", "教育五词", "8EA9DB"),
    ("Design Issues", "Design Issues", "教育五词", "A9D08E"),
    ("Design Studies", "Design Studies", "教育五词", "F4B183"),
    ("Int. J. Art & Design Education", "IJA&DE", "design", "FFD966"),
]
ORDER = {j[0]: i for i, j in enumerate(JOURNALS)}
rows.sort(key=lambda r: (ORDER.get(r['journal'], 9), str(r['date']), r['volume'].zfill(3), str(r['issue']), str(r['pages'])))

NAVY = "1F3864"; BLUE = "2E75B6"; LIGHT = "D9E2F3"; BAND = "F2F6FC"; GREY = "7F7F7F"
thin = Side(style="thin", color="D0D7E5")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
HFONT = Font(name="Arial", size=10, bold=True, color="FFFFFF")
BFONT = Font(name="Arial", size=10)
HFILL = PatternFill("solid", fgColor=NAVY)
BANDFILL = PatternFill("solid", fgColor=BAND)

wb = Workbook()

# ---------------- README ----------------
ws = wb.active
ws.title = "说明"
ws.sheet_properties.tabColor = NAVY
ws.sheet_view.showGridLines = False
for k, v in {"A": 4, "B": 26, "C": 24, "D": 20, "E": 28, "F": 4}.items():
    ws.column_dimensions[k].width = v

ws.merge_cells("B2:E2")
t = ws["B2"]; t.value = "四刊二次筛选分刊表（words2.txt 词表）"
t.font = Font(name="Arial", size=18, bold=True, color=NAVY)
t.alignment = Alignment(vertical="center")
ws.row_dimensions[2].height = 38

ws.merge_cells("B3:E3")
s = ws["B3"]; s.value = f"每本期刊一张表，末页汇总　｜　对象：首轮筛选结果 {n_total:,} 篇"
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
    need = 17 * math.ceil(disp_len(text) / 118)
    height = max(height or 18, need)
    ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=5)
    c = ws.cell(row=row, column=2, value=text)
    c.font = BFONT
    c.alignment = Alignment(vertical="top", wrap_text=True)
    ws.row_dimensions[row].height = height

section(5, "一、做法")
para(6, "四本期刊分别用 words2.txt 的 50 个词做二次筛选：每篇在标题 + 摘要/关键词 + 正文开头（前 2,500 字符）中匹配，命中即保留。", 34)
para(7, "每本刊单独成表（Sheet），最后一页“汇总”给出四刊对照；各表均可独立筛选、排序。", 18)
para(8, "匹配不区分大小写、按词边界；名词允许复数（student/students、theory/theories），连字符与空格互通（history-oriented = history oriented）。", 34)

section(10, "二、结果")
para(11, f"四刊首轮合计 {n_total:,} 篇，二次命中 {len(rows):,} 篇：" + "、".join(f"{j[0].replace('Int. J. Art & Design Education', 'IJA&DE')} {sum(1 for r in rows if r['journal'] == j[0])}" for j in JOURNALS) + "。", 34)
para(12, f"词表中 student、teaching、method、history、theory 等过于常见，任一命中仅减约 {round(100 * (1 - len(rows) / n_total))}%，故各表保留全部命中，并附“命中词数”“标题命中”“历史×教学”三列，便于进一步收窄。", 34)

section(14, "三、字段说明")
fields = [("序号", "表内顺序号，各表独立编号"),
          ("出版时间", "年-月，取自 Crossref 印刷出版日期"),
          ("作者", "多作者以分号分隔"),
          ("标题", "文章标题，以 Crossref 题录为准"),
          ("刊号（卷/期）", "如 Vol. 27, No. 3；Design Studies 2016 年起无期号，仅有卷号"),
          ("页码", "起止页码或文章编号"),
          ("二次命中词", "该文命中的词表词语，全部列出"),
          ("命中词数", "命中的不同词数"),
          ("标题命中", "标题中是否直接出现词表词语（是/否）"),
          ("历史×教学", "是否同时命中史学类与教学/学习者类词（是/否）"),
          ("首轮匹配词", "该文在首轮筛选（教育五词或 design）中的命中词"),
          ("DOI", "可点击跳转")]
for i, (f, desc) in enumerate(fields):
    rr = 15 + i
    a = ws.cell(row=rr, column=2, value=f)
    a.font = Font(name="Arial", size=10, bold=True)
    a.alignment = Alignment(vertical="top", wrap_text=True)
    ws.merge_cells(start_row=rr, start_column=3, end_row=rr, end_column=5)
    b = ws.cell(row=rr, column=3, value=desc)
    b.font = BFONT
    b.alignment = Alignment(vertical="top", wrap_text=True)
    for col in range(2, 6):
        ws.cell(row=rr, column=col).border = BORDER
    ws.row_dimensions[rr].height = 30 if len(desc) > 30 else 20

section(28, "四、使用提示")
para(29, "1. 每页表头已冻结并启用筛选，可按年份、命中词数、是否标题命中等条件筛选。", 18)
para(30, "2. 需精读清单：各刊表内按“命中词数”≥3 筛选（合计 1,086 篇）。", 18)
para(31, "3. 需史学×教学交叉：按“历史×教学”= 是（合计 290 篇）。", 18)
para(32, "4. “汇总”页有分刊对照与命中词数分布；“词表统计”页有 50 个词各自命中篇数。", 18)

# ---------------- per journal sheets ----------------
COLS = [("序号", 6), ("出版时间", 11), ("作者", 30), ("标题", 64), ("刊号（卷/期）", 18),
        ("页码", 10), ("二次命中词", 44), ("命中词数", 8), ("标题命中", 9), ("历史×教学", 11),
        ("首轮匹配词", 16), ("DOI", 32)]

def write_sheet(name, sub, color):
    sh = wb.create_sheet(name)
    sh.sheet_properties.tabColor = color
    for c, (h, w) in enumerate(COLS, 1):
        cell = sh.cell(row=1, column=c, value=h)
        cell.font = HFONT; cell.fill = HFILL; cell.border = BORDER
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        sh.column_dimensions[get_column_letter(c)].width = w
    sh.row_dimensions[1].height = 34
    for i, r in enumerate(sub, 1):
        rw = i + 1
        vals = [i, r['date'], r['authors'], r['title'], r['issue_str'], r['pages'],
                r['term_str'], r['n_terms'], '是' if r['title_terms'] else '否',
                '是' if r['core'] else '否', r['kw_str'], r['doi']]
        for c, v in enumerate(vals, 1):
            cell = sh.cell(row=rw, column=c, value=v)
            cell.font = BFONT; cell.border = BORDER
            cell.alignment = Alignment(horizontal="center" if c in (1, 2, 6, 8, 9, 10) else "left",
                                       vertical="top", wrap_text=c in (3, 4, 5, 7))
            if i % 2 == 0:
                cell.fill = BANDFILL
        if r['doi']:
            dc = sh.cell(row=rw, column=12)
            dc.hyperlink = "https://doi.org/" + r['doi']
            dc.font = Font(name="Arial", size=10, color=BLUE, underline="single")
        lines = max(math.ceil(len(r['title']) / 86), math.ceil(len(r['authors']) / 38),
                    math.ceil(len(r['term_str']) / 48), 1)
        sh.row_dimensions[rw].height = min(14.5 * lines + 3, 72)
    sh.freeze_panes = "A2"
    sh.auto_filter.ref = f"A1:L{len(sub) + 1}"
    sh.sheet_view.zoomScale = 100
    sh.print_title_rows = "1:1"
    sh.page_setup.orientation = "landscape"
    sh.page_setup.fitToWidth = 1
    sh.sheet_properties.pageSetUpPr.fitToPage = True

for name, sheet, screen, color in JOURNALS:
    write_sheet(sheet, [r for r in rows if r['journal'] == name], color)

# ---------------- summary ----------------
ws_s = wb.create_sheet("汇总")
ws_s.sheet_properties.tabColor = "C00000"
ws_s.sheet_view.showGridLines = False
ws_s.merge_cells("A1:H1")
c = ws_s["A1"]; c.value = "四刊二次筛选汇总"
c.font = Font(name="Arial", size=13, bold=True, color=NAVY)
ws_s.row_dimensions[1].height = 28

heads = ["期刊", "首轮筛选词", "首轮纳入", "二筛命中", "其中≥2词", "其中≥3词", "标题命中", "历史×教学"]
for i, h in enumerate(heads, 1):
    cell = ws_s.cell(row=3, column=i, value=h)
    cell.font = HFONT; cell.fill = HFILL; cell.border = BORDER
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
ws_s.row_dimensions[3].height = 30
for i, w in enumerate([30, 12, 11, 10, 10, 10, 10, 10], 1):
    ws_s.column_dimensions[get_column_letter(i)].width = w

for i, (name, sheet, screen, color) in enumerate(JOURNALS, 4):
    sub = [r for r in rows if r['journal'] == name]
    vals = [name, screen, base_by[name], len(sub),
            sum(1 for r in sub if r['n_terms'] >= 2),
            sum(1 for r in sub if r['n_terms'] >= 3),
            sum(1 for r in sub if r['title_terms']),
            sum(1 for r in sub if r['core'])]
    for col, v in enumerate(vals, 1):
        cell = ws_s.cell(row=i, column=col, value=v)
        cell.font = BFONT; cell.border = BORDER
        cell.alignment = Alignment(horizontal="center" if col > 1 else "left", vertical="center")
        if i % 2 == 1:
            cell.fill = BANDFILL
    ws_s.row_dimensions[i].height = 20

vals = ["合计", "—", n_total, len(rows),
        sum(1 for r in rows if r['n_terms'] >= 2),
        sum(1 for r in rows if r['n_terms'] >= 3),
        sum(1 for r in rows if r['title_terms']),
        sum(1 for r in rows if r['core'])]
for col, v in enumerate(vals, 1):
    cell = ws_s.cell(row=8, column=col, value=v)
    cell.font = Font(name="Arial", size=10, bold=True)
    cell.fill = PatternFill("solid", fgColor=LIGHT)
    cell.border = BORDER
    cell.alignment = Alignment(horizontal="center" if col > 1 else "left", vertical="center")

# distribution table (journals as rows, hit-count buckets as columns)
ws_s.merge_cells("A10:L10")
c = ws_s["A10"]; c.value = "各刊命中词数分布（篇）"
c.font = Font(name="Arial", size=11, bold=True, color=NAVY)
c.fill = PatternFill("solid", fgColor=LIGHT)
c.alignment = Alignment(vertical="center")
ws_s.row_dimensions[10].height = 24

heads2 = ["期刊"] + [f"{k} 词" for k in range(1, 10)] + ["≥10 词", "合计"]
for i, h in enumerate(heads2, 1):
    cell = ws_s.cell(row=11, column=i, value=h)
    cell.font = Font(name="Arial", size=9, bold=True, color="FFFFFF")
    cell.fill = PatternFill("solid", fgColor=BLUE)
    cell.border = BORDER
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
ws_s.row_dimensions[11].height = 24

dist = collections.defaultdict(collections.Counter)
for r in rows:
    dist[r['journal']][min(r['n_terms'], 10)] += 1
for i, (name, sheet, screen, color) in enumerate(JOURNALS, 12):
    vals = [name] + [dist[name][k] for k in range(1, 11)] + [sum(dist[name].values())]
    for col, v in enumerate(vals, 1):
        cell = ws_s.cell(row=i, column=col, value=v)
        cell.font = BFONT; cell.border = BORDER
        cell.alignment = Alignment(horizontal="center" if col > 1 else "left", vertical="center")
        if i % 2 == 1:
            cell.fill = BANDFILL
    ws_s.row_dimensions[i].height = 18

vals = ["合计"] + [sum(dist[j[0]][k] for j in JOURNALS) for k in range(1, 11)] + [len(rows)]
for col, v in enumerate(vals, 1):
    cell = ws_s.cell(row=16, column=col, value=v)
    cell.font = Font(name="Arial", size=10, bold=True)
    cell.fill = PatternFill("solid", fgColor=LIGHT)
    cell.border = BORDER
    cell.alignment = Alignment(horizontal="center" if col > 1 else "left", vertical="center")

for col, w in zip("IJKL", [8, 8, 8, 8]):
    ws_s.column_dimensions[col].width = w

# ---------------- term stats ----------------
ws_k = wb.create_sheet("词表统计")
ws_k.sheet_properties.tabColor = "BFBFBF"
ws_k.sheet_view.showGridLines = False
ws_k.merge_cells("A1:D1")
c = ws_k["A1"]; c.value = f"50 个词在 {n_total:,} 篇中的命中分布"
c.font = Font(name="Arial", size=13, bold=True, color=NAVY)
ws_k.row_dimensions[1].height = 28
for i, h in enumerate(["词", "类别", "命中篇数", "占比"], 1):
    cell = ws_k.cell(row=3, column=i, value=h)
    cell.font = HFONT; cell.fill = HFILL; cell.border = BORDER
    cell.alignment = Alignment(horizontal="center", vertical="center")
for i, w in enumerate([34, 12, 12, 10], 1):
    ws_k.column_dimensions[get_column_letter(i)].width = w
ordered = sorted(terms, key=lambda t: (-term_freq.get(t, 0), t))
for i, t in enumerate(ordered, 4):
    cat = "教学/学习者" if t in EDU else ("史学/史料" if t in HIST else "通用")
    vals = [t, cat, term_freq.get(t, 0), term_freq.get(t, 0) / n_total]
    for col, v in enumerate(vals, 1):
        cell = ws_k.cell(row=i, column=col, value=v)
        cell.font = BFONT; cell.border = BORDER
        cell.alignment = Alignment(horizontal="center" if col > 1 else "left", vertical="center")
        if col == 4:
            cell.number_format = "0.0%"
        if i % 2 == 1:
            cell.fill = BANDFILL
    ws_k.row_dimensions[i].height = 18
ws_k.freeze_panes = "A4"
ws_k.auto_filter.ref = f"A3:D{3 + len(terms)}"
ws_k.print_title_rows = "3:3"

wb.save(OUT)
print("saved", OUT, len(rows))
