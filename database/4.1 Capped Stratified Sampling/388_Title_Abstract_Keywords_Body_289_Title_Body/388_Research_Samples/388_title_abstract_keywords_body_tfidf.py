# -*- coding: utf-8 -*-
"""TF-IDF Top20 for the 388 title+abstract+keywords+body files in 223 zip."""
import os, re, zipfile, importlib.util
from collections import Counter

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment

HERE=os.path.dirname(os.path.abspath(__file__))
ZIP="sus_literature/223_388_Title_Abstract_Keywords_Body.zip"
META_XLSX=os.path.join(HERE,"677_388_Abstract_Keywords_289_Title_Body","677_388_Abstract_Keywords_289_Title_Body_List.xlsx")
OUT=os.path.join(HERE,"224_388_Title_Abstract_Keywords_Body_TFIDF_Top20.xlsx")

spec=importlib.util.spec_from_file_location("m215",os.path.join(HERE,"215_tfidf_top20.py"))
M=importlib.util.module_from_spec(spec); spec.loader.exec_module(M)

NOISE={"keyword","keywords","et","al","ibid","ibidem","cit","op","passim","cf","eds","vol",
       "doi","isbn","issn","http","https","www","html","jstor","ijade","nsead","pdf"}
M.CUSTOM |= NOISE
M.GENERAL_BLOCK |= NOISE
M.PHRASE_STOP |= NOISE
M.PHRASES=Counter({k:v for k,v in M.PHRASES.items() if not any(t in NOISE for t in k)})
M.PHRASE_LENGTHS={len(k) for k in M.PHRASES}

wb=load_workbook(META_XLSX,read_only=True)
meta={}
for r in wb["388_Title_Abstract_Keywords"].iter_rows(min_row=2,values_only=True):
    meta[r[0]]=dict(seq=r[0],journal=r[1],year=r[2],title=r[4])

def decode(b):
    if b[:2] in (b"\xff\xfe",b"\xfe\xff") or b[1:2]==b"\x00":
        return b.decode("utf-16")
    for enc in ("utf-8-sig","utf-8","gb18030","latin-1"):
        try:return b.decode(enc)
        except UnicodeDecodeError:pass
    return b.decode("latin-1",errors="replace")

z=zipfile.ZipFile(ZIP)
names=[n for n in z.namelist() if n.endswith(".txt") and not n.startswith("__MACOSX/") and not os.path.basename(n).startswith("._")]
print("files",len(names))
docs=[]
for n in names:
    m=re.search(r"/(\d+)_",n)
    if not m: continue
    seq=int(m.group(1))
    text=decode(z.read(n))
    mm=meta.get(seq,{})
    docs.append(dict(seq=seq,group="388",content_type="Title + abstract + keywords + body",
                     journal=mm.get("journal",""),year=mm.get("year",""),
                     title=mm.get("title",""),segs=M.split_sents(text)))
print("docs",len(docs))
if len(docs)!=388: raise RuntimeError("not 388")
rows,df,n_docs,global_rank=M.analyze(docs)

wbx=Workbook(); ws=wbx.active; ws.title="Notes"; ws.sheet_view.showGridLines=False
ws["A1"]="388 articles (title + abstract + keywords + body) Top 20 TF-IDF"
ws["A1"].font=Font(size=18,bold=True,color=M.INK); ws.merge_cells("A1:F1")
ws["A2"]=("Input: 223_388_Title_Abstract_Keywords_Body.zip (388 articles; title + abstract + keywords + body)."
          "Rules follow the previous round: NLTK 179 + specified design stopwords and variants + supplementary function words + art/arts/education/new/work;"
          "Multi-word terms such as co-design/design thinking are retained; noun plurals are normalised to singular.")
ws["A2"].alignment=Alignment(wrap_text=True,vertical="top"); ws.merge_cells("A2:F2")
ws["A2"].font=Font(size=10,color="5A6A62"); ws.row_dimensions[2].height=48
facts=[
 ("Text",f"{n_docs} articles, title+abstract+keywords+body"),
 ("TF-IDF","tf = term frequency / total number of terms in the article; idf = ln((N+1)/(df+1))+1; within-article L2 normalisation"),
 ("Full corpus","TF-IDF after within-article L2 normalisation is averaged across the 388 articles, then the top 20 are taken"),
 ("Per article","Within each article, the top 20 are taken by descending TF-IDF"),
 ("Multi-word terms",f"Keyword phrases {len(M.PHRASES)}; plus 2–3-word corpus phrases (articles ≥5)"),
 ("Hyphenated terms","co-design, eco-design, user-centered, etc. are retained as single terms"),
 ("Stopwords","NLTK 179 + custom words and variants + supplementary function words + art/arts/education/new/work"),
 ("Noise","Abstract/Keywords/et al/doi/http/jstor labels and citation noise are also removed"),
 ("Old file","The old 215–223 files are not overwritten; this file is the new 224 file"),
]
r=4
for k,v in facts:
    ws.cell(row=r,column=1,value=k).font=Font(bold=True,size=10.5,color=M.ACCENT)
    ws.cell(row=r,column=2,value=v).font=Font(size=10.5,color=M.INK)
    ws.merge_cells(start_row=r,start_column=2,end_row=r,end_column=6)
    ws.cell(row=r,column=2).alignment=Alignment(wrap_text=True,vertical="top"); r+=1
r+=1
ws.cell(row=r,column=1,value="Notes").font=Font(bold=True,size=12,color=M.INK); r+=1
notes=[
 "This table computes only the 388 articles in 223_388_Title_Abstract_Keywords_Body.zip.",
 "The input text is title + abstract + keywords + body; the body has had back matter such as References/Acknowledgements removed (though untitled footnote fragments from the original may remain).",
 "Keyword matching and TF-IDF rules are the same as 217/220: NLTK + specified design stopwords + supplementary function words + art/arts/education/new/work; singularisation; multi-word terms retained.",
 "Following the previous round's quality processing, citation noise such as et/al/doi/http/jstor and Abstract/Keywords labels are also removed.",
 "In the 388 source files, 55 articles have no keywords and 2 have no abstract; this table is computed from the merged text, with the body still serving as the main source of terms.",
]
for t in notes:
    ws.cell(row=r,column=1,value=t).font=Font(size=9.8,color="333333")
    ws.cell(row=r,column=1).alignment=Alignment(wrap_text=True,vertical="top")
    ws.merge_cells(start_row=r,start_column=1,end_row=r,end_column=6)
    ws.row_dimensions[r].height=30; r+=1
ws.column_dimensions["A"].width=160

ws=wbx.create_sheet("388_Article Top20"); M.write_compact(ws,rows,"388")
ws=wbx.create_sheet("388_Article Top20 wide"); M.write_wide(ws,rows)
ws=wbx.create_sheet("388_Corpus Top20"); M.write_global(ws,rows,df,n_docs,global_rank,
    f"388 articles (title+abstract+keywords+body): corpus-wide Top20 (N={n_docs}; by mean TF-IDF)")
ws=wbx.create_sheet("Multi-word terms"); M.write_phrases(ws)
ws=wbx.create_sheet("Stopwords and parameters"); M.write_stopwords(ws)

wbx.save(OUT)
print("saved",OUT)
print("global",[(t,round(v,4)) for t,v in global_rank[:20]])
