# Supplementary data — design education keyword coding

Public data package for the study

> *The Evolution Toward Interactive Experience and Inclusive Sustainability:
> A Mixed-Methods Analysis of International Design Education Research
> (1980s–2025)*

## Contents

| File | Content |
|---|---|
| [`supplementary/01_basic_corpus.docx`](supplementary/01_basic_corpus.docx) | The 677-article corpus as five decade tables (1980s–2020s): journal, period, year, title, keywords and the article's TF-IDF weight. |
| [`supplementary/02_verbal_informed_consent_script.docx`](supplementary/02_verbal_informed_consent_script.docx) | The consent script read to expert coders before each session. |
| [`supplementary/03_unified_coding_dictionary.xlsx`](supplementary/03_unified_coding_dictionary.xlsx) | The unified coding dictionary: one row per article (serial number, journal, year, title, code), 677 rows. |
| [`supplementary/04_appendix_a_three_level_coding.docx`](supplementary/04_appendix_a_three_level_coding.docx) | Appendix A — three-level coding (BC = major theme, IC = sub-theme, SC = sub-sub-theme) of the design-education keywords. |

[`supplementary/README.md`](supplementary/README.md) documents provenance,
per-file detail and the metadata handling.

## Analysis database

[`database/`](database/README.md) holds the working database as the analysis was
run: six numbered stages, each with its script and output side by side.

| Folder | Stage |
|---|---|
| `1 Secondary screening based on search terms/` | keyword screening of the full texts, round one and two |
| `2 Keyword Extraction/` | noun/adjective extraction and TF-IDF, per journal |
| `3 Capped Stratified Sampling/` | the journal × decade sampling that produced the 677-article sample |
| `4 Stage-level article counts and word frequencies/` | per-stage word frequencies |
| `5 Hotspot trends/` | hotspot categories by year |
| `6 Topic diversity analysis/` | sub-topic distribution and SDI |

[`database/README.md`](database/README.md) lists every script, its output and its
dependencies.

## Corpus composition

| Decade | Articles |
|---|---:|
| 1980s | 136 |
| 1990s | 140 |
| 2000s | 121 |
| 2010s | 140 |
| 2020s | 140 |
| **Total** | **677** |

## Method in brief

- Full texts of the sampled journal articles were exported as plain text;
  keywords and their TF-IDF weights were computed per article. The 1980s table
  lists the top 20 keywords per article, the later decades the full lists.
- Every article received a code in the unified coding dictionary
  (`03_…xlsx`), which is the join key for the three-level coding in Appendix A.
- The three-level coding was produced in expert sessions: major theme (BC),
  sub-theme (IC) and sub-sub-theme (SC). The session protocol and the verbal
  consent script are part of this package.
- No participant data is included. The consent script is the blank instrument;
  sessions were recorded as anonymised written notes only.

## Licence

CC BY 4.0 — see [`LICENSE`](LICENSE). You may share and adapt the material for
any purpose, including commercially, provided you give appropriate credit.

## Citation

See [`CITATION.cff`](CITATION.cff) (GitHub's "Cite this repository" button reads
it). Please cite the article above, and this data package where the files
themselves are reused.
