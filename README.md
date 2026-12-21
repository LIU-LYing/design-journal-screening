# Supplementary data — design education keyword coding

Public data package for the study

> *The Evolution Toward Interactive Experience and Inclusive Sustainability:
> A Mixed-Methods Analysis of International Design Education Research
> (1980s–2025)*

## Contents

| Path | Content |
|---|---|
| [`supplementary/`](supplementary/README.md) | Basic corpus (677 articles, 1980s–2020s, per-article keywords and TF-IDF weights), unified coding dictionary, Appendix A three-level coding |
| [`database/`](database/README.md) | The working database, organised by the chapter and section of the paper: screening, capped stratified sampling, keyword extraction, KJ coding, topic evolution and topic diversity |

The two README files inside those folders list every script, table and
dependency.

## What is not included

The package as submitted also carried the article texts themselves:

- 677 full-text articles (`database/4.1 …/388_Research_Samples/388_Title_Abstract_Keywords_Body_Research_Samples/`)
- 289 title+body samples (`database/4.1 …/289_Research_Samples/289_Title_Body_Research_Samples/`)

These are publisher-licensed material and are not redistributed here. The
corresponding-author contact list (`388_Title_Abstract_Keywords_Body_List.xlsx`)
is likewise omitted. Scripts, lists and derived tables that accompany them are
included.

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
  keywords and their TF-IDF weights were computed per article, then aggregated
  into five decades.
- Every article received a code in the unified coding dictionary, which is the
  join key for the three-level coding in Appendix A.
- The three-level coding was produced in expert sessions: major theme (BC),
  sub-theme (IC) and sub-sub-theme (SC). The consent script is part of the
  package.
- No participant data is included. The consent script is the blank instrument;
  sessions were recorded as anonymised written notes only.

## Metadata

Author identifiers in the Office file properties were cleared before
publication; `dc:creator` and `cp:lastModifiedBy` read `Public Repository`.
28 workbooks arrived with a malformed `docProps/core.xml` and were repaired so
they open normally; sheet data is untouched. Local absolute paths in the scripts
were replaced with paths relative to the repository.

## Licence

CC BY 4.0 — see [`LICENSE`](LICENSE). You may share and adapt the material for
any purpose, including commercially, provided you give appropriate credit.

## Citation

See [`CITATION.cff`](CITATION.cff) (GitHub's "Cite this repository" button reads
it). Please cite the article above, and this data package where the files
themselves are reused.
