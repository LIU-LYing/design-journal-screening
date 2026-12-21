#!/usr/bin/env python
# coding: utf-8

# # 各阶段的 TF-IDF 关键词
# 
# 使用 `261220修改/677_替换版_TXT_五时期` 中各阶段文件夹里的全部 TXT。逐篇清洗并提取词形，随后合并同一阶段的词频。
# 
# 以每个阶段作为一个 TF-IDF 文档，用五个阶段共同计算平滑 IDF。阶段内使用词项计数，每个阶段的向量做 L2 归一化。按 TF-IDF 降序取前 30 个，同分时按关键词排序。
# 
# 本 Notebook 包含全部文本读取、清洗、词形归并和排名代码。运行时需要 pandas、spaCy、en_core_web_sm、NLTK 英文停用词及 scikit-learn。语料换位置时，可在配置单元修改 `DATA_DIR`。

# In[2]:


from collections import Counter
from pathlib import Path
import os
import re
import unicodedata

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import pandas as pd
import spacy
from IPython.display import display
from nltk.corpus import stopwords
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_extraction.text import TfidfTransformer

DATA_DIR = Path("677_替换版_TXT_五时期")
TOP_N = 30
WORKERS = min(4, os.cpu_count() or 1)
output_csv = DATA_DIR.parent / f"阶段TF-IDF关键词前{TOP_N}.csv"

ADDITIONAL_STOP_WORDS = frozenset(
    "new work good different example way time year term world figure "
    "press issue art education london case century international book level".split()
)
PHASE_TERM_ALIASES = {
    "cultural": "culture",
    "cultures": "culture",
    "society": "social",
    "societies": "social",
    "creativity": "creative",
    "creativities": "creative",
    "cases": "case",
    "centuries": "century",
    "books": "book",
    "levels": "level",
}


# ## 文本读取和清洗函数
# 
# 以下函数读取 TXT，处理编码和长文件路径，并应用已有的词形、停用词、噪声词和页眉清洗规则。

# In[3]:


MIN_WORD_LENGTH = 3
# 关键词允许的 spaCy 词性。NOUN 是普通名词，PROPN 是专有名词，ADJ 是形容词。
KEYWORD_POS = frozenset({"NOUN", "PROPN", "ADJ"})
CUSTOM_STOP_WORDS = frozenset("""
    design study paper research article result finding method approach analysis
    based using present propose aim purpose however therefore significant implication
    contribution literature review journal author university
    iiiiiiii erþ ıve ãtel ácle âtoffes conexõe ßayır martınez
    vlsl mmm jjsh ldcs prtr dgtf nrcd cscb mslq cjss
""".split())
# spaCy 在相应语境中会把 based、using 和 finding 还原为这些形式。
CUSTOM_STOP_LEMMAS = frozenset({"base", "use", "find"})
LINE_WRAP_HYPHEN = re.compile(r"(?<=[^\W\d_]{2})-[ \t]*\r?\n[ \t]*(?=[a-z]{2})")
SOFT_HYPHEN = re.compile(r"\u00ad[ \t]*(?:\r?\n[ \t]*)?")

# spaCy 有时保留标题中的复数。按语料中核对过的词形归并，例如 girls → girl。
NOUN_ALIASES = {
    noun + "s": noun for noun in """
        art school craft archive teacher game museum issue textile designer review
        examination abstract order number contributor system collection phd material
        principle paper factor standard outcome method artist garden workshop room
        architect poster tool skill house island interior manager home resource place toy
        file point peer theme problem model image implication paradigm effect organization
        science student design project course instructor professor learner reflection
        figure term product document participant educator experiment article result
        finding aim purpose contribution literature journal author
        girl boy rhetoric hospital metal team way association adviser committee work consumer
        carpet respondent council artefact construct engineer plan carpenter condom limb son minister
        gift pastime consideration border night wall award mural letter scheme vignette relief
        handicraft scene munition election historian atelier context artifact reconstruction primitive
        type cup practice space matter friend critic court stereotype metaphor service circle concept
        mechanism user action nurse profession risk idea ngo degree discipline condition diploma object
        department dimension lesson progressive master pianist relationship communication drama comic
        descriptor need log threshold brother
        plate heuristic socialist american australian african cuban romanian
    """.split()
}
NOUN_ALIASES.update({
    "abilities": "ability", "activities": "activity", "analyses": "analysis", "approaches": "approach",
    "assemblies": "assembly", "biographies": "biography", "capabilities": "capability",
    "children": "child", "classes": "class", "communities": "community", "countries": "country",
    "controversies": "controversy", "criteria": "criterion",
    "curricula": "curriculum", "curriculums": "curriculum", "faculties": "faculty", "histories": "history",
    "inequalities": "inequality", "ladies": "lady", "men": "man", "mythologies": "mythology",
    "industries": "industry", "libraries": "library", "methodologies": "methodology",
    "pedagogies": "pedagogy", "policies": "policy", "realities": "reality", "researches": "research",
    "salespeople": "salesperson", "scarves": "scarf", "schemata": "schema", "sketches": "sketch",
    "stelae": "stele", "strategies": "strategy", "studies": "study",
    "technologies": "technology", "topoi": "topos", "universities": "university", "women": "woman",
})

# 根据这批语料的关键词和上下文核对出的固定噪声。
NOISE_TERMS = frozenset("""
    ibid ibidem cit fig vol eds doi isbn issn ltd
    jstor ijade designissues designissue jdh http https www
    rst ect signi signifi specifi cantly âdie pdþ prþ ppþ 齆sead
    iii vii viii xii xiii xiv xvi xvii xviii xix xxi xxii xxiii
""".split())
PLACEHOLDER = re.compile(r"x{3,}")
MONTH = (
    r"jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|"
    r"aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?"
)
DOWNLOAD_DATE = rf"(?:(?:mon|tue|wed|thu|fri|sat|sun|{MONTH}|am|pm|utc) ){{0,4}}"
JOURNAL_ISSUE = rf"(?:number|numbers|issue|spring|summer|autumn|fall|winter|{MONTH}|iii|vii|viii|xxx|xxxx|month)"
OXFORD_DOWNLOAD_SOURCE = (
    r"aston university|university connecticut|university newcastle|georgetown university|"
    r"york university|frankfurt main|csu fresno|university toronto library|"
    r"universitaetsbibliothek giessen|universiteitsbibliotheek utrecht|"
    r"(?:university library )?university illinois chicago|university iowa libraries serials acquisitions|"
    r"university college london|university north dakota|north dakota state university|"
    r"simon fraser university|university tokyo library|hong kong libraries|florida international university"
)

# 整段去除重复页眉、版权和下载水印，保留在正文里有意义的同形词。
BOILERPLATE = re.compile(r"\b(?:" + "|".join((
    rf"(?:content )?download(?:ed)? {DOWNLOAD_DATE}use subject(?: jstor)?(?: terms conditions)?",
    rf"download(?:ed)? direct mit article pdf(?: guest| tongji university(?: qq ww)?)?(?: (?:{MONTH}))?",
    rf"download(?:ed)? guest(?: (?:{MONTH}))?",
    rf"(?:download )?oup site access(?: user)?(?: (?:{MONTH}))?(?: download)?",
    rf"download(?:ed)? (?:bethel university user|university new england|carleton university library|"
    rf"auckland university technology|nottingham trent university|insead user)(?: (?:{MONTH}))?",
    rf"(?:{OXFORD_DOWNLOAD_SOURCE})(?: (?:{MONTH}))? download",
    rf"(?:{MONTH}) download",
    r"(?:use )?jstor archive indicate acceptance terms conditions(?: use(?: available)?(?: info policy)?)?",
    r"jstor terms conditions|(?:stable )?url access(?:ed)? utc|jstor profit service",
    r"(?:download(?:ed)? (?:cochranechina|jian ping huang) )?"
    r"wiley online library terms conditions wiley online library rule use"
    r"(?: oa article govern applicable creative commons license)?",
    r"download(?:ed)?(?: cochranechina)? wiley online library|wiley online library",
    r"(?:(?:jade|ijade) (?:author (?:(?:journal )?compilation |(?:jade|ijade) )?)?)?"
    r"(?:nsead|national society education art design) (?:blackwell publishing|john wiley sons)(?: ltd)?(?: jade text)?",
    r"(?:jade|ijade) (?:author (?:(?:journal )?compilation |(?:jade|ijade) )?)?(?:nsead|齆sead)",
    r"international journal art design education nsead|wiley periodicals llc",
    r"blackwell publishing ltd|john wiley sons(?: ltd)?",
    r"dst design stud(?:y|ies) page(?: rev)?",
    r"design studies xxx xxxx xxx(?: crown copyright publish)?(?: elsevier right reserve)?",
    rf"(?:design (?:history|studies|study|issues?)|designissues?) (?:vol|volume)(?: {JOURNAL_ISSUE})*",
    r"(?:elsevier right reserve )?cite article(?: press)?",
    r"(?:signi|signifi) (?:nt|cant|cantly|cance)|specifi (?:cally|city|es)",
)) + r")\b")


LEGACY_BYTES = re.compile(rb"[\x80-\xff]+")


def long_path(path):
    """在 Windows 上使用扩展路径，避免截断长文件名或限制目录层级。"""
    value = str(path)
    if os.name != "nt" or value.startswith("\\\\?\\"):
        return path
    if value.startswith("\\\\"):
        return Path("\\\\?\\UNC\\" + value[2:])
    return Path("\\\\?\\" + value)


def read_article(path):
    """返回解码文本及编码标记，并兼容旧文档中的损坏字节。"""
    data = path.read_bytes()
    if data.startswith(b"\xff\xfe"):
        return data.decode("utf-16"), "utf-16le"
    if data.startswith(b"\xfe\xff"):
        return data.decode("utf-16"), "utf-16be"
    for encoding, label in (("utf-8-sig", "utf-8"), ("gb18030", "gb18030")):
        try:
            return data.decode(encoding), label
        except UnicodeDecodeError:
            pass

    # 个别旧文档混入损坏字节。逐段修复，避免吞掉相邻的 ASCII 字母。
    repaired = LEGACY_BYTES.sub(
        lambda span: span[0].decode("gb18030", errors="replace").encode("utf-8"),
        data,
    )
    return repaired.decode("utf-8"), "gb18030（修复）"


def read_text(path):
    text, _ = read_article(path)
    text = unicodedata.normalize("NFKC", text)
    text = SOFT_HYPHEN.sub("", text)
    text = LINE_WRAP_HYPHEN.sub("", text)
    return " ".join(text.split())


def lemmatized_documents(nlp, source, files, workers):
    stop_words = nlp.Defaults.stop_words
    documents = nlp.pipe(
        (read_text(source / relative) for relative in files),
        batch_size=8,
        n_process=workers,
    )
    for document in documents:
        tagged_lemmas = []
        for token in document:
            if not token.is_alpha or token.is_stop:
                continue
            lemma = token.lemma_.lower()
            if len(lemma) > 1 and lemma.isalpha() and lemma not in stop_words:
                # 保存每次出现时的原文词性。同一个词可以在不同句子中作名词或动词。
                tagged_lemmas.append((lemma, token.pos_))
        yield tagged_lemmas


def filter_terms(tagged_lemmas):
    text = " ".join(lemma for lemma, _ in tagged_lemmas)
    # 每个命中的页眉词替换成一个占位符，保留词元与词性的位置对应关系。
    masked = BOILERPLATE.sub(lambda match: " ".join(["-"] * len(match[0].split())), text)
    return [
        (word, pos) for word, (_, pos) in zip(masked.split(), tagged_lemmas)
        if len(word) >= MIN_WORD_LENGTH and word not in NOISE_TERMS and not PLACEHOLDER.fullmatch(word)
    ]


def clean_terms(tagged_lemmas, stop_words):
    terms = []
    for word, pos in filter_terms(tagged_lemmas):
        lemma = NOUN_ALIASES.get(word, word)
        if lemma not in stop_words:
            terms.append((lemma, pos))
    return terms


# ## 按阶段读取文本
# 
# 阶段名取自文件夹原名。每个 TXT 保留原始路径，通过已有的长路径和文本解码逻辑读取。兼容文件名中的 Unicode 字符。

# In[4]:


corpus_root = long_path(DATA_DIR.resolve())
if not corpus_root.is_dir():
    raise FileNotFoundError(f'找不到语料目录（{DATA_DIR}）。请检查配置单元的 DATA_DIR。')

stage_directories = sorted(path for path in corpus_root.iterdir() if path.is_dir())
if not stage_directories:
    raise ValueError(f"语料目录下没有阶段文件夹：{corpus_root}")

files = []
stages_by_file = []
article_counts = {}
for stage_directory in stage_directories:
    stage = stage_directory.name
    stage_files = sorted(
        path.relative_to(corpus_root) for path in stage_directory.rglob("*")
        if path.is_file() and path.suffix.lower() == ".txt"
    )
    if not stage_files:
        raise ValueError(f"阶段文件夹没有 TXT：{stage}")
    files.extend(stage_files)
    stages_by_file.extend([stage] * len(stage_files))
    article_counts[stage] = len(stage_files)

display(pd.Series(article_counts, name="文章数").rename_axis("阶段").to_frame())
print(f"共 {len(article_counts)} 个阶段、{len(files)} 篇文章。")


# ## 沿用原有的词形和停用词规则
# 
# 使用 spaCy 英文模型做词形还原，结合 spaCy、NLTK 和自定义停用词清洗。沿用长度下限、噪声词过滤和已有的单复数归并规则，如 `arts → art`、`girls → girl`。用于关键词计算的词性包括普通名词、专有名词和形容词。
# 
# 阶段词频汇总时，将 `cultural` 归并为 `culture`，将 `society` 归并为 `social`，将 `creativity` 归并为 `creative`，并处理相应复数词形。
# 
# 阶段停用词包括 `london`、`case`、`century`、`international`、`book` 和 `level`。`idea` 从阶段停用词中移除，恢复参与关键词排名。

# In[5]:


stop_words = (
    set(stopwords.words("english"))
    | CUSTOM_STOP_WORDS
    | CUSTOM_STOP_LEMMAS
)
nlp = spacy.load("en_core_web_sm", disable=["parser", "ner"])

phase_terms = {stage: Counter() for stage in article_counts}
processed = Counter()
documents = lemmatized_documents(nlp, corpus_root, files, WORKERS)

for stage, tagged_terms in zip(stages_by_file, documents):
    terms = clean_terms(tagged_terms, stop_words)
    normalized_terms = (
        PHASE_TERM_ALIASES.get(word, word) for word, pos in terms if pos in KEYWORD_POS
    )
    phase_terms[stage].update(word for word in normalized_terms if word not in ADDITIONAL_STOP_WORDS)
    processed[stage] += 1
    if processed[stage] == article_counts[stage]:
        print(f"{stage} 已处理 {processed[stage]} 篇，得到 {len(phase_terms[stage]):,} 个不同词项。")

if dict(processed) != article_counts:
    raise RuntimeError("完成处理的文章数与各阶段目录中的文件数不一致。")

for stage, terms in phase_terms.items():
    if not terms:
        raise ValueError(f"清洗后没有可用词项：{stage}")


# ## 计算阶段 TF-IDF 并导出 Top 30
# 
# CSV 包含完整的阶段、排名、关键词和 TF-IDF 权重。下方预览每阶段前 5 个词，并显示阶段内词频。

# In[7]:


stages = list(phase_terms)
vectorizer = DictVectorizer()
counts = vectorizer.fit_transform(phase_terms[stage] for stage in stages)
vocabulary = vectorizer.get_feature_names_out()
tfidf = TfidfTransformer(norm="l2", smooth_idf=True).fit_transform(counts)

results = []
for stage, row in zip(stages, tfidf):
    ranked = sorted(
        zip(row.indices, row.data),
        key=lambda item: (-item[1], vocabulary[item[0]]),
    )[:TOP_N]
    for rank, (index, score) in enumerate(ranked, start=1):
        term = vocabulary[index]
        results.append((stage, rank, term, float(score), phase_terms[stage][term]))

keywords = pd.DataFrame(results, columns=["阶段", "排名", "关键词", "TF-IDF", "阶段内词频"])
keywords.drop(columns="阶段内词频").to_csv(output_csv, index=False, encoding="utf-8-sig")
print(f"已导出 {len(keywords)} 条关键词，文件位于 {output_csv}。")
display(keywords.groupby("阶段", sort=False).head(5).reset_index(drop=True))

