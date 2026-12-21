# -*- coding: utf-8 -*-
"Build 242_289_Basic Corpus_Top20.xlsx from the 229 Word tables.\n\nInputs (default paths):\n  - sus_literature/229_289_Basic Corpus_Top20.docx\n  - sus_literature/677_388_Abstract_Keywords_289_Title_Body/289_Title_Body_List.xlsx\n  - sus_literature/677_388_Abstract_Keywords_289_Title_Body/289_Title_Body/\n  - sus_literature/224_388_Title_Abstract_Keywords_Body_TFIDF_Top20.xlsx\n  - workspace helper: 215_tfidf_top20.py\n\nRun (from anywhere):\n  python 242_289_Word_to_Excel.py\n  python 242_289_Word_to_Excel.py --out /path/to/new.xlsx --force\n"
import argparse
import importlib.util, os
from pathlib import Path
from collections import Counter, defaultdict
from docx import Document
from openpyxl import load_workbook, Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# --- config ---
BASE=Path("sus_literature")
WORK=Path.home() / "Documents" / "sus_stratified_sampling"
DOC229=BASE/"229_289_Basic Corpus_Top20.docx"
SRC224=BASE/"224_388_Title_Abstract_Keywords_Body_TFIDF_Top20.xlsx"
MAN=BASE/"677_388_Abstract_Keywords_289_Title_Body/289_Title_Body_List.xlsx"
DIR=BASE/"677_388_Abstract_Keywords_289_Title_Body/289_Title_Body"
HELPER=WORK/"215_tfidf_top20.py"
DEFAULT_OUT=BASE/"242_289_Basic Corpus_Top20.xlsx"
ap=argparse.ArgumentParser(description="289 Word Top20 -> Excel (224 style)")
ap.add_argument("--out", default=str(DEFAULT_OUT))
ap.add_argument("--force", action="store_true")
args=ap.parse_args()
out=Path(args.out)
if out.exists() and not args.force:
    raise SystemExit(f"output exists: {out}; pass --force to overwrite")
# --- pipeline ---
spec=importlib.util.spec_from_file_location("m215",HELPER); M=importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
wb289=load_workbook(MAN,read_only=True); ws289=wb289["289_Title and body"]
meta={}
for r in ws289.iter_rows(min_row=2,values_only=True):
    if r[0] is None: continue
    seq=int(r[0]); meta[seq]=dict(seq=seq,journal=r[1],year=r[2],content_type=r[3],title=r[4],file=r[6])
docs=[]
for seq,mm in meta.items():
    title,body=M.parse_title_body(mm["file"],DIR)
    docs.append(dict(seq=seq,group="289",content_type="Title + body",journal=mm["journal"],year=mm["year"],title=mm["title"],segs=M.split_sents(title)+M.split_sents(body)))
rows,df,n_docs,global_rank=M.analyze(docs)
by_title={d["title"]:(d,cnt,w) for d,cnt,w in rows}
# --- 229 Word parse ---
doc=Document(DOC229)
wrows=[]
for t in doc.tables:
    for row in t.rows[1:]:
        c=[x.text.strip() for x in row.cells]
        if len(c)<6 or not c[3]: continue
        kws=[x.strip() for x in c[4].split(";") if x.strip()]
        vals=[float(x) for x in c[5].split(";") if x.strip()]
        wrows.append(dict(journal=c[0],period=c[1],year=int(c[2]),title=c[3],kws=kws,vals=vals))
# map seq by title/year/journal
# title -> seq, assert unique
title2seq={}
for seq,mm in meta.items():
    title2seq.setdefault(mm["title"],[]).append(seq)
for w in wrows:
    cand=title2seq.get(w["title"],[])
    if len(cand)!=1:
        # fallback by year/journal
        cand=[seq for seq,mm in meta.items() if mm["title"]==w["title"] and str(mm["year"])==str(w["year"])]
    if len(cand)!=1: raise RuntimeError((w["title"],len(cand)))
    w["seq"]=cand[0]
# sort by seq (like 224 sequence ordering)
wrows.sort(key=lambda x:x["seq"])
print("rows",len(wrows),"seq unique",len({x['seq'] for x in wrows}))
# journal abbreviation
JMAP={"Design Studies":"DS","Design History":"DH","Design Issues":"DI","International Journal of Art & Design Education":"IJADE"}
# --- base workbook from 224 (keep stopword sheet/style) ---

wb=load_workbook(SRC224)
for sn in list(wb.sheetnames):
    if sn!="Stopwords and parameters": del wb[sn]
# styles
INK="1F2A33"; ACCENT="2E5C4E"; ZEBRA="F7F9F7"
THIN=Side(style="thin",color="D8DDD8"); BD=Border(left=THIN,right=THIN,top=THIN,bottom=THIN)
def style_header(ws,row,ncols,height=34):
    for c in range(1,ncols+1):
        cell=ws.cell(row=row,column=c); cell.font=Font(bold=True,color="FFFFFF",size=10)
        cell.fill=PatternFill("solid",fgColor=ACCENT); cell.alignment=Alignment(horizontal="center",vertical="center",wrap_text=True); cell.border=BD
    ws.row_dimensions[row].height=height
def style_rows(ws,first,last,ncols,center_cols=(),wrap_cols=()):
    for r in range(first,last+1):
        for c in range(1,ncols+1):
            cell=ws.cell(row=r,column=c); cell.border=BD; cell.font=Font(size=9.5,color=INK)
            cell.alignment=Alignment(vertical="center",horizontal="center" if c in center_cols else "left",wrap_text=(c in wrap_cols or c in center_cols))
            if (r-first)%2==1: cell.fill=PatternFill("solid",fgColor=ZEBRA)
def set_widths(ws,widths):
    for i,w in enumerate(widths,1): ws.column_dimensions[get_column_letter(i)].width=w
# move stopword last later
# --- Notes ---
ws=wb.create_sheet("Notes",0); ws.sheet_view.showGridLines=False
ws["A1"]="289 articles (title + body) Top 20 TF-IDF"; ws["A1"].font=Font(size=16,bold=True,color=INK)
ws.merge_cells("A1:F1")
ws["A2"]="Input: Desktop 229_289_Basic Corpus_Top20.docx (289 articles; title + body). The result table follows the layout of 224_388_Title_Abstract_Keywords_Body_TFIDF_Top20.xlsx; article numbers, term counts, etc. come from 289_Title_Body_List.xlsx and the same TF-IDF pipeline."
ws["A2"].font=Font(size=9.5,color="5A6A62"); ws["A2"].alignment=Alignment(wrap_text=True,vertical="top"); ws.merge_cells("A2:F2"); ws.row_dimensions[2].height=36
facts=[
("Text","289 articles, title + body"),
("TF-IDF","tf = term frequency / total number of terms in the article; idf = ln((N+1)/(df+1))+1; within-article L2 normalisation"),
("Per article","Within each article, the top 20 are taken by descending TF-IDF"),
("Full corpus","TF-IDF after within-article L2 normalisation is averaged across the 289 articles, then the top 20 are taken"),
("Multi-word terms","Multi-word phrases from the Top 20 keywords of the 289 articles"),
("Language rules","NLTK 179 + specified design stopwords and variants + supplementary function words + art/arts/education/new/work; retain co-design/design thinking, etc."),
("Sort order","The article-level table is sorted by original number; group=289; content type=title+body"),
("Original file","The 229 Word / 224 Excel files are not modified; this file is the Excel version for 289"),
]
r=4
for k,v in facts:
    ws.cell(row=r,column=1,value=k).font=Font(bold=True,size=10,color=ACCENT)
    ws.cell(row=r,column=2,value=v).font=Font(size=10,color=INK)
    ws.merge_cells(start_row=r,start_column=2,end_row=r,end_column=6)
    r+=1
set_widths(ws,[18,70,20,20,20,20])
# --- compact ---
ws=wb.create_sheet("289_Article Top20"); ws.sheet_view.showGridLines=False
heads=["No.","Group","Content type","Journal","Year","Title","Term count","Top 20 keywords (by TF-IDF)","TF-IDF"]
ws.append(heads); style_header(ws,1,len(heads))
for x in wrows:
    d,cnt,w=by_title[x["title"]]
    kws="; ".join(x["kws"])+"; "
    vals="; ".join(f"{v:.4f}" for v in x["vals"])+"; "
    ws.append([x["seq"],"289","Title + body",JMAP.get(x["journal"],x["journal"]),x["year"],x["title"],len(cnt),kws,vals])
style_rows(ws,2,len(wrows)+1,len(heads),center_cols=(1,2,3,5,7),wrap_cols=(4,6,8,9))
ws.freeze_panes="H2"; set_widths(ws,[6,8,12,12,7,55,8,90,80])
# --- wide ---
ws=wb.create_sheet("289_Article Top20 wide"); ws.sheet_view.showGridLines=False
heads=["No.","Group","Content type","Journal","Year","Title"]
for i in range(1,21): heads += [f"Keyword {i}",f"TFIDF{i}"]
ws.append(heads); style_header(ws,1,len(heads))
for x in wrows:
    vals=[x["seq"],"289","Title + body",JMAP.get(x["journal"],x["journal"]),x["year"],x["title"]]
    for k,v in zip(x["kws"],x["vals"]): vals += [k,round(v,4)]
    ws.append(vals)
style_rows(ws,2,len(wrows)+1,len(heads),center_cols=(1,2,3,5),wrap_cols=(4,6))
ws.freeze_panes="G2"; set_widths(ws,[6,8,12,12,7,50]+[18,11]*20)
# --- global ---
ws=wb.create_sheet("289_Corpus Top20"); ws.sheet_view.showGridLines=False
ws["A1"]="289 articles (title + body): full-corpus Top 20 (N=289; by mean TF-IDF)"; ws["A1"].font=Font(size=13,bold=True,color=INK); ws.merge_cells("A1:G1")
ws.append([]); heads=["Rank","Term","Type","Articles containing term","Share of articles","Total TF-IDF","Mean TF-IDF"]; ws.append(heads); style_header(ws,3,len(heads))
for rank,(term,mean) in enumerate(global_rank[:20],1):
    total=sum(row[2].get(term,0.0) for row in rows)
    ws.append([rank,term,"Single word" if " " not in term else f"{len(term.split())} word phrases",df[term],df[term]/n_docs,round(total,3),round(mean,6)])
style_rows(ws,4,23,len(heads),center_cols=(1,2,3,4,5,6,7))
for r in range(4,24):
    ws.cell(row=r,column=5).number_format="0.0%"; ws.cell(row=r,column=6).number_format="0.000"; ws.cell(row=r,column=7).number_format="0.000000"
ws.freeze_panes="A4"; set_widths(ws,[7,34,14,12,10,12,14])
# --- multiword ---
ph=Counter()
for x in wrows:
    for k in x["kws"]:
        if " " in k: ph[k]+=1
ws=wb.create_sheet("Multi-word terms"); ws.sheet_view.showGridLines=False
ws["A1"]="Multi-word term list (from the Top 20 keywords of 289 articles)"; ws["A1"].font=Font(size=13,bold=True,color=INK); ws.merge_cells("A1:C1")
ws["A2"]="Hyphenated terms (e.g. co-design) are retained as single words; the table below lists multi-word phrases from the Top 20 keywords, ordered by the number of articles containing each phrase."
ws["A2"].font=Font(size=9.5,color="5A6A62"); ws["A2"].alignment=Alignment(wrap_text=True,vertical="top"); ws.merge_cells("A2:C2"); ws.row_dimensions[2].height=30
ws.append([]); ws.append(["Multi-word terms","Articles containing term",""]); style_header(ws,4,3)
for term,n in ph.most_common(): ws.append([term,n,""])
style_rows(ws,5,4+len(ph),3,center_cols=(2,))
ws.freeze_panes="A5"; set_widths(ws,[38,14,4])
# --- reorder stopword last ---
order=["Notes","289_Article Top20","289_Article Top20 wide","289_Corpus Top20","Multi-word terms","Stopwords and parameters"]
wb._sheets=[wb[n] for n in order]
wb.save(out)
print("saved",out,"rows",len(wrows),"multi",len(ph),"global",global_rank[:5])
