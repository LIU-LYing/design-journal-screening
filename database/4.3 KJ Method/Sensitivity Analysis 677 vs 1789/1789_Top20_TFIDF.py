# -*- coding: utf-8 -*-
"Build 236_1789_Cleaned_Title_Top20_TF-IDF_Custom_Stopwords_v2.xlsx.\n\nInput:\n  - Desktop/sus_literature/1789_Cleaned_Title_Body/   (1,789 cleaned title+body TXT files)\n  - workspace/164_Selected_2466_Articles_Replacement_Version_List.xlsx   (metadata)\n  - workspace/stopwords_nltk_en.txt             (NLTK stopwords)\n\nRun:\n  python 236_1789_Top20_TFIDF.py\n  python 236_1789_Top20_TFIDF.py --out /path/to/new.xlsx --force\n"
import argparse
import os,re,math,unicodedata
from pathlib import Path
from collections import Counter
from openpyxl import load_workbook, Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

BASE=Path("sus_literature/1789_Cleaned_Title_Body")
WORK=Path.home() / "Documents" / "sus_stratified_sampling"
META_FILE=WORK/"164_Selected_2466_Articles_Replacement_Version_List.xlsx"
STOP_FILE=WORK/"stopwords_nltk_en.txt"
DEFAULT_OUT=Path("sus_literature/236_1789_Cleaned_Title_Top20_TF-IDF_Custom_Stopwords_v2.xlsx")
ap=argparse.ArgumentParser(description="1,789 cleaned title+body -> Top20 TF-IDF (custom stopwords)")
ap.add_argument("--out",default=str(DEFAULT_OUT))
ap.add_argument("--force",action="store_true")
args=ap.parse_args()
out_path=Path(args.out)
if out_path.exists() and not args.force:
    raise SystemExit(f"output exists: {out_path}; pass --force to overwrite")
# stopwords
NLTK=set(w.strip().lower() for w in open(STOP_FILE,encoding="utf-8") if w.strip())
custom_raw="""design study paper research article result finding method approach analysis based using present propose aim purpose however therefore significant implication contribution literature review journal author university thesis dissertation chapter abstract questions product space user process art arts education new work design education""".split()
# include 'design education' as a phrase filter (both tokens are already stop, kept for explicit note)
custom=set(w.lower() for w in custom_raw)
# irregular plural/verb variants for custom words
irregular={"analyses":"analysis","theses":"thesis","hypotheses":"hypothesis","crises":"crisis","diagnoses":"diagnosis","phenomena":"phenomenon","criteria":"criterion","universities":"university"}
def variants(w):
    out={w}
    if w in irregular:
        out.add(irregular[w]); return out
    if w.endswith("y") and len(w)>1:
        out.update({w[:-1]+"ies",w[:-1]+"ied",w[:-1]+"ying",w+"s",w+"ed",w+"ing"})
    elif w.endswith("e"):
        out.update({w+"s",w+"d",w[:-1]+"ing"})
    else:
        out.update({w+"s",w+"es",w+"ed",w+"ing"})
    return out
custom_variants=set()
for w in custom:
    if " " not in w: custom_variants |= variants(w)
# additional common forms / phrases
NOISE={"designissue","designissues","designstudies","designhistory","www","http","https","pdf","com","org","net","accessed","doi","download","downloaded","jstor","copyright","cite","erent","please","destud"}
custom_variants |= NOISE
custom_variants.update({"questions","findings","results","methods","approaches","analyses","theses","universities","chapters","dissertations","abstracts","implications","contributions","products","spaces","users","processes","arts","works","educations","purposes","aims","presents","proposes","reviews","journals","authors","literatures","question","finding","result","method","approach","analysis","thesis","university","chapter","dissertation","abstract","implication","contribution","product","space","user","process","art","work","education"})
# verb forms for explicit custom words
for w in custom:
    if " " not in w:
        custom_variants |= {w+"s",w+"es",w+"ed",w+"ing"}
# NLTK + custom stop set
STOP=NLTK | custom_variants
# comments: preserve these multiword terms
# singularization for output
KEEP_UNCHANGED={"news","series","species","analysis","basis","crisis","thesis","hypothesis","status","focus","campus","business","process"}
IRREGULAR={"children":"child","women":"woman","men":"man","people":"person","persons":"person","criteria":"criterion","phenomena":"phenomenon","indices":"index","appendices":"appendix","matrices":"matrix","vertices":"vertex","diagnoses":"diagnosis","crises":"crisis","analyses":"analysis","theses":"thesis","hypotheses":"hypothesis"}
def singular(w):
    if w in IRREGULAR: return IRREGULAR[w]
    if w in KEEP_UNCHANGED: return w
    if w.endswith("sses"): return w[:-2]
    if w.endswith(("ches","shes","xes","zes")): return w[:-2]
    if w.endswith("ies") and len(w)>3: return w[:-3]+"y"
    if w.endswith("s") and not w.endswith(("ss","us","is","ous")):
        return w[:-1]
    return w
STOP |= {singular(w) for w in list(STOP)}
TOK=re.compile(r"[a-z][a-z\-]{1,}")
PHRASE_CO=re.compile(r"\bco[\s-]*design(?:s|ed|ing)?\b",re.I)
PHRASE_DT=re.compile(r"\bdesign[\s-]+thinking\b",re.I)
def preprocess(text):
    t=str(text).lower()
    t=PHRASE_CO.sub(" codesigntoken ",t)
    t=PHRASE_DT.sub(" designthinkingtoken ",t)
    return t
def tokens(text):
    t=preprocess(text)
    ts=[]
    for w in TOK.findall(t):
        if len(w)<3: continue
        if w=="designthinkingtoken":
            ts.append("design thinking"); continue
        if w=="codesigntoken":
            ts.append("co-design"); continue
        if w in STOP: continue
        sw=singular(w)
        if sw in STOP: continue
        ts.append(sw)
    return ts
# metadata
wb=load_workbook(META_FILE,read_only=True)
rows={r[0]:list(r) for r in wb["Included list"].iter_rows(min_row=2,values_only=True) if r[0] is not None}
def norm(s): return unicodedata.normalize("NFC",str(s).strip())
path2id={norm(r[5]):rid for rid,r in rows.items()}
def stage(y):
    y=int(y)
    return "1980s" if 1980<=y<=1989 else "1990s" if 1990<=y<=1999 else "2000s" if 2000<=y<=2009 else "2010s" if 2010<=y<=2019 else "2020s"
# read clean files
files=sorted(BASE.rglob("*.txt")); docs=[]; skipped=[]
for p in files:
    rel=str(p.relative_to(BASE)); rid=path2id.get(norm(rel)) or path2id.get(norm(rel.replace("?.txt","_.txt")))
    if rid is None: skipped.append(rel); continue
    docs.append((rid,rel,p.read_text(encoding="utf-8",errors="ignore")))
print("docs",len(docs),"skipped",len(skipped))
# df and tokens
dfs=Counter(); tf={}
for rid,rel,text in docs:
    c=Counter(tokens(text)); tf[rid]=c
    for w in c: dfs[w]+=1
N=len(docs); idf={w:math.log(N/df) for w,df in dfs.items() if df>=3}
print("N",N,"vocab",len(idf))
out=[]
for rid,rel,text in docs:
    c=tf[rid]; scores={w:n*idf[w] for w,n in c.items() if w in idf}
    normv=math.sqrt(sum(v*v for v in scores.values())) or 1
    top=sorted(((w,v/normv) for w,v in scores.items()),key=lambda t:(-t[1],t[0]))[:20]
    out.append((rid,top))
out.sort(key=lambda x:x[0])
# validation: no custom stop residual (apart from protected phrases)
resid=Counter()
for rid,top in out:
    for w,_ in top:
        if w in ("design thinking","co-design"): continue
        if w in STOP or singular(w) in STOP: resid[w]+=1
print("residual custom top",resid.most_common(10))
# styles
thin=Side(style="thin",color="D3D8D3"); BD=Border(left=thin,right=thin,top=thin,bottom=thin)
def header(ws,heads):
    for i,h in enumerate(heads,1):
        c=ws.cell(row=1,column=i,value=h); c.font=Font(bold=True); c.fill=PatternFill("solid",fgColor="D9D9D9")
        c.alignment=Alignment(horizontal="center",vertical="center",wrap_text=True); c.border=BD
    ws.row_dimensions[1].height=32
wbo=Workbook(); ws=wbo.active; ws.title="Notes"; ws.sheet_view.showGridLines=False
ws["A1"]="1,789 cleaned texts: title + TF-IDF top 20 keywords (custom stopword version)"; ws["A1"].font=Font(bold=True,size=14)
notes=[
"",
"Corpus: 1789_Cleaned_Title_Body (1,789 articles, title + body).",
"Stopwords: NLTK general English stopwords (179, stopwords_nltk_en.txt) + custom design-domain stopwords; custom words and common singular/plural/verb variants are filtered together.",
"Custom words: design, study, paper, research, article, result, finding, method, approach, analysis, based, using, present, propose, aim, purpose, however, therefore, significant, implication, contribution, literature, review, journal, author, university, thesis, dissertation, chapter, abstract, questions, product, space, user, process, art, arts, education, new, work, design education.",
"Keep multi-word terms: co-design, design thinking; case-insensitive, with hyphen/space variants unified.",
"Journal footer/link/OCR noise is also removed: designissue, www, http, pdf, org, doi, accessed, jstor, cite, erent, please, destud, etc.; judgments about design-topic terms are not changed.",
"Singular/plural: output is unified to the singular form; irregular forms such as analyses→analysis, theses→thesis, universities→university have been handled.",
"TF-IDF: TF is the term frequency in a single article, IDF = ln(1789/df), and only df ≥ 3 is retained; after within-article L2 normalisation, the top 20 are taken.",
"Title, journal, year, and stage are taken from the 164 list. Extremely short cleaned texts such as no. 716 may contain fewer than 20 terms.",
]
for i,t in enumerate(notes,3): ws.cell(row=i,column=1,value=t).font=Font(size=10.3)
ws.column_dimensions["A"].width=155
heads=["No.","Journal","Year","Stage","Title"]
for i in range(1,21): heads += [f"Keyword {i}",f"TFIDF{i}"]
ws=wbo.create_sheet("1789_Top20 wide"); ws.sheet_view.showGridLines=False
for i,h in enumerate(heads,1): ws.cell(row=1,column=i,value=h)
header(ws,heads)
for ri,(rid,top) in enumerate(out,2):
    r=rows[rid]; vals=[rid,r[1],r[2],stage(r[2]),r[3]]
    for w,v in top: vals += [w,round(v,4)]
    while len(vals)<len(heads): vals.append("")
    for ci,v in enumerate(vals,1):
        c=ws.cell(row=ri,column=ci,value=v); c.border=BD
        c.alignment=Alignment(horizontal="center" if ci not in (2,5) else "left",vertical="top",wrap_text=(ci==5))
for i,w in enumerate([7,28,7,8,60]+[16,9]*20,1): ws.column_dimensions[get_column_letter(i)].width=w
ws.freeze_panes="F2"; ws.auto_filter.ref=f"A1:{get_column_letter(len(heads))}{ws.max_row}"
ws2=wbo.create_sheet("1789_Top20 long"); ws2.sheet_view.showGridLines=False
heads2=["No.","Journal","Year","Stage","Title","Rank","Keyword","TF-IDF"]
for i,h in enumerate(heads2,1): ws2.cell(row=1,column=i,value=h)
header(ws2,heads2)
r0=2
for rid,top in out:
    r=rows[rid]
    for rank,(w,v) in enumerate(top,1):
        for ci,vv in enumerate([rid,r[1],r[2],stage(r[2]),r[3],rank,w,round(v,4)],1):
            c=ws2.cell(row=r0,column=ci,value=vv); c.border=BD
            c.alignment=Alignment(horizontal="center" if ci not in (2,5,7) else "left",vertical="top",wrap_text=(ci==5))
        r0+=1
for i,w in enumerate([7,28,7,8,60,7,18,10],1): ws2.column_dimensions[get_column_letter(i)].width=w
ws2.freeze_panes="A2"; ws2.auto_filter.ref=f"A1:H{ws2.max_row}"
# custom stop list sheet
wst=wbo.create_sheet("Stopwords and rules"); wst.sheet_view.showGridLines=False
wst["A1"]="Stopwords and rules"; wst["A1"].font=Font(bold=True,size=13)
wst["A3"]="NLTK English stopwords"; wst["B3"]=len(NLTK)
wst["A4"]="Custom design-domain stopwords"; wst["B4"]=len(custom)
r=6
wst.cell(row=r,column=1,value="Custom stopwords/phrases").font=Font(bold=True)
for i,w in enumerate(custom_raw,1): wst.cell(row=r+i,column=1,value=w)
wst.column_dimensions["A"].width=35
print("bad20",sum(1 for _,t in out if len(t)!=20),"long rows",ws2.max_row-1)
wbo.save(out_path)
print("saved",out_path,"custom",len(custom),"variants",len(custom_variants),"stop",len(STOP))
