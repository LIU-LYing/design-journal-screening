"""Extract nouns and adjectives from the manually reviewed stratified texts and
write the top 50 TF-IDF terms of every article.

Usage:    python "03_text preprocessing and TF-IDF.py"
Requires: spaCy, en_core_web_sm, the NLTK English stopword list and scikit-learn
"""

import argparse
import csv
from importlib import import_module
import os
from pathlib import Path
import re
import unicodedata

first_screening = import_module("01_Journal screening")


TOP_N = 50
MIN_WORD_LENGTH = 3
# spaCy part-of-speech tags accepted for keywords: NOUN is a common noun,
# PROPN a proper noun and ADJ an adjective.
KEYWORD_POS = frozenset({"NOUN", "PROPN", "ADJ"})
REVIEWED_CORPUS = "stratified_journal-period-year"
REVIEWED_RESULTS = "text_processing_results-manual-review"
CUSTOM_STOP_WORDS = frozenset("""
    design study paper research article result finding method approach analysis
    based using present propose aim purpose however therefore significant implication
    contribution literature review journal author university
    iiiiiiii erþ ıve ãtel ácle âtoffes conexõe ßayır martınez
    vlsl mmm jjsh ldcs prtr dgtf nrcd cscb mslq cjss
""".split())
# In context spaCy lemmatises based, using and finding to these forms.
CUSTOM_STOP_LEMMAS = frozenset({"base", "use", "find"})
LINE_WRAP_HYPHEN = re.compile(r"(?<=[^\W\d_]{2})-[ \t]*\r?\n[ \t]*(?=[a-z]{2})")
SOFT_HYPHEN = re.compile(r"\u00ad[ \t]*(?:\r?\n[ \t]*)?")

# spaCy sometimes keeps the plurals of titles. The forms below were verified on
# this corpus and are merged, e.g. girls -> girl.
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

# Fixed noise terms verified against the keywords and contexts of this corpus.
# The garbled token is a by-product of the PDF extraction; it is written as a
# unicode escape so that the patterns still match the damaged bytes exactly.
NOISE_TERMS = frozenset("""
    ibid ibidem cit fig vol eds doi isbn issn ltd
    jstor ijade designissues designissue jdh http https www
    rst ect signi signifi specifi cantly âdie pdþ prþ ppþ \u9f46sead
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

# Remove repeated page headers, copyright lines and download watermarks as whole
# spans, while keeping the same words where they carry meaning in the body text.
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
    r"(?:jade|ijade) (?:author (?:(?:journal )?compilation |(?:jade|ijade) )?)?(?:nsead|\u9f46sead)",
    r"international journal art design education nsead|wiley periodicals llc",
    r"blackwell publishing ltd|john wiley sons(?: ltd)?",
    r"dst design stud(?:y|ies) page(?: rev)?",
    r"design studies xxx xxxx xxx(?: crown copyright publish)?(?: elsevier right reserve)?",
    rf"(?:design (?:history|studies|study|issues?)|designissues?) (?:vol|volume)(?: {JOURNAL_ISSUE})*",
    r"(?:elsevier right reserve )?cite article(?: press)?",
    r"(?:signi|signifi) (?:nt|cant|cantly|cance)|specifi (?:cally|city|es)",
)) + r")\b")


def filter_terms(tagged_lemmas):
    text = " ".join(lemma for lemma, _ in tagged_lemmas)
    # Every matched header word is replaced by a placeholder, so that lemmas and
    # part-of-speech tags stay aligned by position.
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


def article_metadata(relative):
    if len(relative.parts) >= 4:
        journal, stage, folder = relative.parts[:3]
        year = unicodedata.normalize("NFKC", folder).strip()
        if re.fullmatch(r"[0-9]{4}", year):
            return [journal, stage, int(year), relative.as_posix()]
    raise ValueError(f"Files must sit under journal/period/year folders: {relative.as_posix()}")


def read_text(path):
    text, _ = first_screening.read_article(path)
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
                # Keep the part of speech of every occurrence: the same word can
                # be a noun in one sentence and a verb in another.
                tagged_lemmas.append((lemma, token.pos_))
        yield tagged_lemmas


def cleaned_documents(documents, files, cleaned):
    for index, (tagged_terms, relative) in enumerate(zip(documents, files), start=1):
        output = cleaned / relative
        output.parent.mkdir(parents=True, exist_ok=True)
        joined = " ".join(term for term, _ in tagged_terms)
        output.write_text(joined + "\n" if joined else "", encoding="utf-8")
        if index % 200 == 0 or index == len(files):
            print(f"Cleaned {index:,} / {len(files):,} articles", flush=True)
        # Keyword part-of-speech filtering happens here. The cleaned TXT written
        # above keeps every lemma; only the common nouns, proper nouns and
        # adjectives selected below enter the TF-IDF computation.
        keyword_terms = [term for term, pos in tagged_terms if pos in KEYWORD_POS]
        yield keyword_terms


def write_keywords(documents, files, output):
    from sklearn.feature_extraction.text import TfidfVectorizer

    identities = [article_metadata(relative) for relative in files]
    # One shared IDF is computed from the nouns and adjectives of all manually
    # reviewed articles.
    vectorizer = TfidfVectorizer(analyzer=lambda tokens: tokens, norm="l2", smooth_idf=True)
    matrix = None
    terms = []
    if files:
        try:
            matrix = vectorizer.fit_transform(documents)
            terms = vectorizer.get_feature_names_out()
        except ValueError as error:
            if not str(error).startswith("empty vocabulary"):
                raise

    keyword_count = 0
    short_count = 0
    with output.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["Journal", "Period", "Year", "Original file relative path",
                         "Rank", "Keyword", "TF-IDF"])
        for index, identity in enumerate(identities):
            if matrix is None:
                ranked = []
            else:
                row = matrix.getrow(index)
                ranked = sorted(zip(row.indices, row.data), key=lambda item: (-item[1], terms[item[0]]))[:TOP_N]
            for rank, (term_index, score) in enumerate(ranked, start=1):
                writer.writerow([*identity, rank, terms[term_index], repr(float(score))])
            if not ranked:
                writer.writerow([*identity, "", "", ""])
            short_count += len(ranked) < TOP_N
            keyword_count += len(ranked)
    return keyword_count, short_count


def write_results(documents, files, directories, destination):
    with first_screening.staged_result(destination) as result:
        cleaned = result / "cleaned_texts"
        cleaned.mkdir()
        for relative in directories:
            (cleaned / relative).mkdir(parents=True, exist_ok=True)
        persisted = cleaned_documents(documents, files, cleaned)
        keyword_count, short_count = write_keywords(
            persisted, files, result / f"TF-IDF top {TOP_N} keywords.csv")
    print(f"Processed {len(files):,} articles and wrote {keyword_count:,} keyword records.")
    if short_count:
        print(f"{short_count:,} of them have fewer than {TOP_N} usable keywords; "
              "all of their usable keywords were written.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=min(4, os.cpu_count() or 1),
                        help="number of spaCy worker processes")
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("--workers must be at least 1")
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    os.environ.setdefault("OMP_NUM_THREADS", "1")

    import spacy
    from nltk.corpus import stopwords

    project = first_screening.long_path(Path(__file__).resolve().parent)
    source = project / REVIEWED_CORPUS
    if not source.is_dir():
        parser.error(f"The manually reviewed text directory was not found: {source}")
    try:
        extra_stop_words = set(stopwords.words("english")) | CUSTOM_STOP_WORDS | CUSTOM_STOP_LEMMAS
    except LookupError:
        parser.error("The NLTK English stopwords were not found; run "
                     "python -m nltk.downloader stopwords in this Python environment.")
    entries = sorted(source.rglob("*"))
    files = [path.relative_to(source) for path in entries if path.suffix.lower() == ".txt" and path.is_file()]
    directories = [path.relative_to(source) for path in entries if path.is_dir()]
    nlp = spacy.load("en_core_web_sm", disable=["parser", "ner"])
    lemmas = lemmatized_documents(nlp, source, files, args.workers)
    documents = (clean_terms(terms, extra_stop_words) for terms in lemmas)
    write_results(documents, files, directories, project / REVIEWED_RESULTS)


if __name__ == "__main__":
    main()
