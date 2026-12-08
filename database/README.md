# Analysis database

The working database behind the study, exported exactly as the analysis was run:
one folder per stage, the stage's script and its output side by side.

| Folder | Stage | Script | Output |
|---|---|---|---|
| `1 Secondary screening based on search terms/` | Keyword screening of the full texts | `initial screening/Journal screening.py`, `secondary screening/Journal screening2.py` | `screening details.xlsx`, `secondary screening details.xlsx` |
| `2 Keyword Extraction/` | Noun/adjective extraction and TF-IDF | `text preprocessing and TF-IDF.py` | `design history/issues/studies keywords.xlsx`, `ijade keywords.csv`, `TF-IDF top 50 keywords.csv`, `TFIDF_Keywords_EN.xlsx` |
| `3 Capped Stratified Sampling/` | Capped stratified quota sampling (journal × decade) | `sampling stratified quota.py` | produces the 677-article sample |
| `4 Stage-level article counts and word frequencies/` | Per-stage word frequencies | — | `Keyword comparison across stages incl. 1980s.xlsx`, `Top 50 keywords per stage by mean TF-IDF.docx` |
| `5 Hotspot trends/` | Hotspot categories by year | — | `Literature list by major category and sub-category.xlsx`, `Sub-topic article counts and shares by year (1).xlsx` |
| `6 Topic diversity analysis/` | Sub-topic distribution and SDI | — | `Copy of 107_sub-topic distribution and SDI across five stages.xlsx`, `SDI_overall_five stages.xlsx`, `SDI trend regression_transformed.xlsx` |

Three files sit at this level and belong to no single stage:

| File | Content |
|---|---|
| `EN_Major_Mid_Sub_by_article.docx` | Article-level coding: major theme (BC), mid-level theme (MC) and the article's sub-theme preceded by its ID, one row per article (677 rows). |
| `Keywords and TF-IDF values.docx` | Keyword and TF-IDF summary across the whole corpus. |
| `Top 100 keywords per cluster.xlsx` | The top 100 keywords of each cluster. |

## Running the scripts

Each script carries its usage and requirements in its module docstring. From the
stage folder:

```bash
python "Journal screening.py"
python "Journal screening2.py"
python "text preprocessing and TF-IDF.py"
python "sampling stratified quota.py"
```

Dependencies: `openpyxl` for the screening and sampling stages; `spaCy` with
`en_core_web_sm`, the NLTK English stopword list and `scikit-learn` for the
TF-IDF stage.

The scripts read the plain-text exports of the four journals, which are licensed
material and are not included here. They expect the corpus as a
`<journal>/<decade>/<year>/<article>.txt` tree; see the docstrings for the exact
arguments.

## Notes

- Folder and file names match the version submitted with the manuscript,
  including artefacts such as `Copy of …` and `(1)`; they were left untouched so
  the repository can be checked against the paper.
- Office metadata (`dc:creator`, `cp:lastModifiedBy`, company fields) was cleared
  before publication; the content is unchanged.
- **Replaced on 8 December 2026** with the authors' revised export: the numeric
  prefixes were dropped from the script and workbook names (`01_`, `02_`, `03_`,
  `13_`, `108_`, `130_`), and three documentation sheets were removed upstream —
  `Overview` in `TFIDF_Keywords_EN.xlsx`, `Notes` and `02_Interpretation` in
  `SDI trend regression_transformed.xlsx`, which now holds only
  `01_Regression results`. Every data sheet and every other file is identical to
  the previous upload.

Licence: CC BY 4.0 — see the repository [`LICENSE`](../LICENSE).
