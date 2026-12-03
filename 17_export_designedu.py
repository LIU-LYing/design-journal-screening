import os, json, math, collections
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from paths import BASE, OUT_DIR
OUT = os.path.join(OUT_DIR, "设计学四刊_二次筛选_设计教育词表.xlsx")
d = json.load(open(f"{BASE}/third_pass.json"))
rows = d['rows']; terms = d['terms']; n_total = d['n_total']
term_freq = d.get('term_freq') or dict(collections.Counter(t for r in rows for t in r['terms']))
base = json.load(open(f"{BASE}/final_rows_all2.json"))
base_by = collections.Counter(r['journal'] for r in base)

JOURNALS = [
    ("Design History", "Design History", "8EA9DB"),
    ("Design Issues", "Design Issues", "A9D08E"),
    ("Design Studies", "Design Studies", "F4B183"),
    ("Int. J. Art & Design Education", "IJA&DE", "FFD966"),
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
t = ws["B2"]; t.value = "四刊二次筛选（设计教育词表）"
t.font = Font(name="Arial", size=18, bold=True, color=NAVY)
t.alignment = Alignment(vertical="center")
ws.row_dimensions[2].height = 38

ws.merge_cells("B3:E3")
s = ws["B3"]; s.value = f"在首轮筛选结果 {n_total:,} 篇基础上，用 54 个设计教育/设计史教学词组再筛"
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

section(5, "一、词表与匹配")
para(6, "词表共 54 个（去重后；design workshop* 在原清单中出现两次）。词组围绕四条线：设计学习者与教师角色、工作室/课程与教学法、设计史与史料方法、设计认知与批判性思维。", 34)
para(7, "匹配规则：不区分大小写；* 为前缀通配（design student* 可匹配 design students）；词组内空格与连字符互通（studio-based learning = studio based learning）；非通配词允许复数（novice designers、design faculties）。", 34)
para(8, "范围与首轮一致：标题 + 摘要/关键词 + 正文开头（前 2,500 字符）；仅在正文深处出现不计。", 18)

section(10, "二、结果")
para(11, f"1,852 篇中命中 {len(rows):,} 篇（{round(100*len(rows)/n_total)}%）：Design History {sum(1 for r in rows if r['journal']=='Design History')}、Design Issues {sum(1 for r in rows if r['journal']=='Design Issues')}、Design Studies {sum(1 for r in rows if r['journal']=='Design Studies')}、IJA&DE {sum(1 for r in rows if r['journal']=='Int. J. Art & Design Education')}。", 34)
para(12, f"命中强度：1 个词组 {sum(1 for r in rows if r['n_terms']==1)} 篇、2 个 {sum(1 for r in rows if r['n_terms']==2)} 篇、3 个及以上 {sum(1 for r in rows if r['n_terms']>=3)} 篇；标题中直接命中 {sum(1 for r in rows if r['title_terms'])} 篇。", 34)
para(13, "说明：这版词表比 words2.txt 更聚焦“设计教育 / 设计史教学”，命中率约 38%，可直接作为精读清单，与那版二筛并行使用。", 18)

section(15, "三、字段说明")
fields = [("序号", "表内顺序号，各表独立编号"),
          ("出版时间", "年-月，取自 Crossref 印刷出版日期"),
          ("作者", "多作者以分号分隔"),
          ("标题", "文章标题，以 Crossref 题录为准"),
          ("刊号（卷/期）", "如 Vol. 27, No. 3；Design Studies 2016 年起无期号，仅有卷号"),
          ("页码", "起止页码或文章编号"),
          ("二次命中词", "该文命中的词组，全部列出"),
          ("命中词数", "命中的不同词组数"),
          ("标题命中", "标题中是否直接出现词组（是/否）"),
          ("首轮匹配词", "该文在首轮（教育五词或 design）中的命中词"),
          ("DOI", "可点击跳转")]
for i, (f, desc) in enumerate(fields):
    rr = 16 + i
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
para(29, "1. 每页表头已冻结并启用筛选，可按期刊、年份、命中词数、是否标题命中筛选。", 18)
para(30, "2. 需最贴近主题的清单：按“命中词数”≥2（204 篇）或“标题命中”= 是（121 篇）。", 18)
para(31, "3. “汇总”页给四刊对照；“词表统计”页给 54 个词组的分刊命中矩阵，可看哪些词最常用。", 18)

# ---------------- per journal ----------------
COLS = [("序号", 6), ("出版时间", 11), ("作者", 30), ("标题", 64), ("刊号（卷/期）", 18),
        ("页码", 10), ("二次命中词", 46), ("命中词数", 8), ("标题命中", 9),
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
                r['term_str'], r['n_terms'], '是' if r['title_terms'] else '否', r['kw_str'], r['doi']]
        for c, v in enumerate(vals, 1):
            cell = sh.cell(row=rw, column=c, value=v)
            cell.font = BFONT; cell.border = BORDER
            cell.alignment = Alignment(horizontal="center" if c in (1, 2, 6, 8, 9) else "left",
                                       vertical="top", wrap_text=c in (3, 4, 5, 7))
            if i % 2 == 0:
                cell.fill = BANDFILL
        if r['doi']:
            dc = sh.cell(row=rw, column=11)
            dc.hyperlink = "https://doi.org/" + r['doi']
            dc.font = Font(name="Arial", size=10, color=BLUE, underline="single")
        lines = max(math.ceil(len(r['title']) / 78), math.ceil(len(r['authors']) / 38),
                    math.ceil(len(r['term_str']) / 50), 1)
        sh.row_dimensions[rw].height = min(14.5 * lines + 3, 72)
    sh.freeze_panes = "A2"
    sh.auto_filter.ref = f"A1:K{len(sub) + 1}"
    sh.sheet_view.zoomScale = 100
    sh.print_title_rows = "1:1"
    sh.page_setup.orientation = "landscape"
    sh.page_setup.fitToWidth = 1
    sh.sheet_properties.pageSetUpPr.fitToPage = True

for name, sheet, color in JOURNALS:
    write_sheet(sheet, [r for r in rows if r['journal'] == name], color)

# ---------------- summary ----------------
ws_s = wb.create_sheet("汇总")
ws_s.sheet_properties.tabColor = "C00000"
ws_s.sheet_view.showGridLines = False
ws_s.merge_cells("A1:F1")
c = ws_s["A1"]; c.value = "四刊二次筛选汇总（设计教育词表）"
c.font = Font(name="Arial", size=13, bold=True, color=NAVY)
ws_s.row_dimensions[1].height = 28

heads = ["期刊", "首轮纳入", "二筛命中", "其中≥2词", "其中≥3词", "标题命中"]
for i, h in enumerate(heads, 1):
    cell = ws_s.cell(row=3, column=i, value=h)
    cell.font = HFONT; cell.fill = HFILL; cell.border = BORDER
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
ws_s.row_dimensions[3].height = 28
for i, w in enumerate([30, 11, 10, 10, 10, 10], 1):
    ws_s.column_dimensions[get_column_letter(i)].width = w

for i, (name, sheet, color) in enumerate(JOURNALS, 4):
    sub = [r for r in rows if r['journal'] == name]
    vals = [name, base_by[name], len(sub), sum(1 for r in sub if r['n_terms'] >= 2),
            sum(1 for r in sub if r['n_terms'] >= 3), sum(1 for r in sub if r['title_terms'])]
    for col, v in enumerate(vals, 1):
        cell = ws_s.cell(row=i, column=col, value=v)
        cell.font = BFONT; cell.border = BORDER
        cell.alignment = Alignment(horizontal="center" if col > 1 else "left", vertical="center")
        if i % 2 == 1:
            cell.fill = BANDFILL
    ws_s.row_dimensions[i].height = 20

vals = ["合计", n_total, len(rows), sum(1 for r in rows if r['n_terms'] >= 2),
        sum(1 for r in rows if r['n_terms'] >= 3), sum(1 for r in rows if r['title_terms'])]
for col, v in enumerate(vals, 1):
    cell = ws_s.cell(row=8, column=col, value=v)
    cell.font = Font(name="Arial", size=10, bold=True)
    cell.fill = PatternFill("solid", fgColor=LIGHT)
    cell.border = BORDER
    cell.alignment = Alignment(horizontal="center" if col > 1 else "left", vertical="center")

ws_s.merge_cells("A10:F10")
n = ws_s["A10"]
n.value = "注：在首轮 1,852 篇上做二次筛选；同一篇可命中多个词组，故分项之和大于命中篇数。"
n.font = Font(name="Arial", size=9, color=GREY)
n.alignment = Alignment(vertical="center", wrap_text=True)
ws_s.row_dimensions[10].height = 26

# ---------------- term matrix ----------------
ws_t = wb.create_sheet("词表统计")
ws_t.sheet_properties.tabColor = "BFBFBF"
ws_t.sheet_view.showGridLines = False
ws_t.merge_cells("A1:F1")
c = ws_t["A1"]; c.value = "54 个词组的分刊命中篇数"
c.font = Font(name="Arial", size=13, bold=True, color=NAVY)
ws_t.row_dimensions[1].height = 28

heads = ["词组", "Design History", "Design Issues", "Design Studies", "IJA&DE", "合计"]
for i, h in enumerate(heads, 1):
    cell = ws_t.cell(row=3, column=i, value=h)
    cell.font = Font(name="Arial", size=9, bold=True, color="FFFFFF")
    cell.fill = HFILL; cell.border = BORDER
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
ws_t.row_dimensions[3].height = 30
for i, w in enumerate([44, 17, 16, 16, 11, 9], 1):
    ws_t.column_dimensions[get_column_letter(i)].width = w

counts = collections.defaultdict(collections.Counter)
for r in rows:
    for t in r['terms']:
        counts[t][r['journal']] += 1
ordered = sorted(terms, key=lambda t: (-sum(counts[t].values()), t))
for i, t in enumerate(ordered, 4):
    vals = [t] + [counts[t][j[0]] for j in JOURNALS] + [sum(counts[t].values())]
    for col, v in enumerate(vals, 1):
        cell = ws_t.cell(row=i, column=col, value=v)
        cell.font = BFONT; cell.border = BORDER
        cell.alignment = Alignment(horizontal="center" if col > 1 else "left", vertical="center")
        if i % 2 == 1:
            cell.fill = BANDFILL
    ws_t.row_dimensions[i].height = 18
ws_t.freeze_panes = "A4"
ws_t.auto_filter.ref = f"A3:F{3 + len(terms)}"

wb.save(OUT)
print("saved", OUT, len(rows))
