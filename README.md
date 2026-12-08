# design-journal-screening

A small Python pipeline that screens the full text of four design journals for
education-related articles and exports the result as three Excel workbooks.

It was built for a literature review of design-education research and is
published so the counts can be reproduced and audited.

| Output | Rule | Articles* | Workbook |
|---|---|---:|---|
| First pass | `educat* / train* / teach* / learn* / drill*` (IJA&DE uses `design`) | 1,852 | [设计学四刊_关键词文献筛选表.xlsx](results/设计学四刊_关键词文献筛选表.xlsx) |
| Second pass A | the 50 terms in `data/words2.txt` | 1,737 | [设计学四刊_二次筛选_分刊表.xlsx](results/设计学四刊_二次筛选_分刊表.xlsx) |
| Second pass B | 54 "design education / design history teaching" phrases | 711 | [设计学四刊_二次筛选_设计教育词表.xlsx](results/设计学四刊_二次筛选_设计教育词表.xlsx) |

\* counts from the November 2025 corpus snapshot (four journals, 2015–2025).

The three workbooks from that snapshot are committed under `results/`, exactly
as the pipeline produced them, so the counts can be checked without re-running
anything. Sheet layouts, per-journal tallies and SHA-256 checksums are in
[`results/README.md`](results/README.md). They contain bibliographic metadata
only — no article full texts.

## Journals and corpus layout

| Journal | Coverage |
|---|---|
| Design Studies | 2015–2025 |
| Design Issues | 2015–2025 (2024–25 from curated per-article TXT) |
| Journal of Design History | 2015–2025 |
| International Journal of Art & Design Education | 2015–2025 |

The corpus is a tree of plain-text exports:

```
corpus/
├── Design History/2015-2019/2015_34_1-2_....txt
├── Design Issues/2020-2021/[DI-2020-1-03]_....txt
├── Design Studies/2015-2019/2015-036_Design-Stud-....txt
└── ...
```

Only `corpus/<journal>/<year-bucket>/<article>.txt` is read; journals and
buckets are discovered automatically. The article texts themselves are not
redistributed here — supply your own licensed exports.

## Install and run

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

bash run_all.sh /path/to/corpus
```

Default locations are `./corpus` and `./work`. Override with environment
variables:

| Variable | Meaning | Default |
|---|---|---|
| `CORPUS_DIR` | corpus root | `./corpus` |
| `JOURNAL_WORK` | scratch/derived data | `./work` |
| `DI_SRC` | Design Issues 2024–25 curated TXT | `$JOURNAL_WORK/src/Design Issues TXT` |
| `CROSSREF_MAILTO` | contact address for the Crossref API | `your-email@example.org` |
| `OUT_DIR` | where the workbooks go | repository root |

Individual steps also run on their own, e.g.
`CORPUS_DIR=/data/TXT python3 01_normalize_corpus.py`.

## Pipeline

```
corpus TXT
  │ 01 decode + index
  ▼
work/text ──02 five-word screen──► candidates.json
  │                                  │
  │ 03/04/05 Crossref metadata       │
  ▼                                  ▼
crossref_*.json ──06 match──► matched3.json ──07 compose──► composed3.json
                                                   │
                                              08 curate / dedupe
                                                   ▼
                                            final_rows.json
   09 IJA&DE (design) ──► ijade_design_final.json ─┐
   10/11 Design Issues 2024–25 ────────────────────┤
                                                   ▼
                                              12 merge
                                                   ▼
                                          final_rows_all2.json
                                          │        │
                              13 words2   │        │  14 design-education terms
                                          ▼        ▼
                                   second_pass  third_pass
                                          │        │
                              16 export ◄─┘        └─► 17 export
```

| Step | Script | What it does |
|---|---|---|
| 01 | `01_normalize_corpus.py` | decode UTF-16/CP1252 exports to UTF-8, locate DOIs, index paths |
| 02 | `02_first_screen.py` | five-word screen over title + abstract/keywords + first 2,500 chars |
| 03–05 | `03_fetch_crossref.py`, `04_fetch_journal.py`, `05_fetch_ijade.py` | Crossref metadata via DOI / ISSN / title queries, cached |
| 06 | `06_match.py` | resolve records to DOIs (DOI → title → filename similarity, year ±1) |
| 07 | `07_compose.py` | assemble authors, volume, issue, pages |
| 08 | `08_curate.py` | drop reviews, editorials, erratum, obituaries, indexes; dedupe |
| 09 | `09_screen_ijade.py` | IJA&DE pass using `design*` instead of the five words |
| 10–11 | `10_screen_di2425.py`, `11_replace_di2425.py` | rebuild Design Issues 2024–25 from curated single-article files |
| 12 | `12_merge.py` | merge the four journals |
| 13–14 | `13_second_words2.py`, `14_second_designedu.py` | second passes A and B |
| 15–17 | `15_export_first.py`, `16_export_words2.py`, `17_export_designedu.py` | write the formatted workbooks |

## Conventions

- **Terms**: `educat*/train*/teach*/learn*/drill*` for the three humanities
  journals, `design/designs/designed/designing` for IJA&DE.
- **Scope**: title + abstract/keywords + the first 2,500 characters. Matches
  deep inside the body are not counted.
- **Matching**: case-insensitive; spaces and hyphens interchangeable; a
  trailing `*` is a prefix wildcard; non-wildcard terms also match plurals.
- **Dedupe**: by DOI, then normalised title.
- **Vetting**: book reviews, editorials, errata, obituaries and unsigned
  notices are removed.

## Adapting it

1. Put the term lists in `data/` — no code change needed for second passes.
2. `15_export_first.py` holds per-journal text/hit totals as constants; update
   them for a new corpus snapshot.
3. Point `DI_SRC` at the curated Design Issues 2024–25 folder, or leave it
   unset to skip steps 10–11.

## Supplementary materials

`supplementary/` carries the supporting documents of the design-education
keyword study: the 677-article corpus (1980s–2020s) with per-article keywords
and TF-IDF weights, the expert coding consent script, the unified coding
dictionary (677 rows) and Appendix A with the three-level coding of 661
keywords. Details in [`supplementary/README.md`](supplementary/README.md).

## License

MIT for the code (see `LICENSE`). The term lists in `data/`, the screening
tables in `results/` and the documents in `supplementary/` are released under
CC BY 4.0. Article full texts are not included; the workbooks carry
bibliographic metadata only.
