# Analysis database

The working database behind the study, organised by the chapter and section of
the paper it belongs to. Each folder holds the scripts and the outputs of that
step.

| Folder | Outputs and scripts |
|---|---|
| `4 Secondary screening based on search terms/` | `1. initial screening/` — `Journal screening.py`, `screening details.xlsx`; `2. secondary screening/` — `Journal screening2.py`, `secondary screening details.xlsx` |
| `4.1 Capped Stratified Sampling/` | `sampling stratified quota.py`, `Sampling_Execution.xlsx`, `Balance_and_Robustness.xlsx`; `388_Title_Abstract_Keywords_Body_289_Title_Body/` with the `388_Research_Samples/` and `289_Research_Samples/` scripts, keyword tables and lists |
| `4.2 Keyword Extraction/` | `text preprocessing and TF-IDF.py`, the per-journal keyword workbooks, `Unified-Criteria Recheck/`; the Basic Corpus and the consent script |
| `4.3 KJ Method/` | `A Three-level coding of global design education keywords.docx`, `Unified_Coding_Dictionary.xlsx`, `Literature list by major category and sub-category.xlsx`, `Top 100 keywords per cluster.xlsx`, `Sensitivity Analysis 677 vs 1789/` |
| `5.1 Overall Evolution of Research Topics/` | `Article_Share_Distribution_of_Six_Major_Theme_Clusters_Across_Five_Stages.xlsx`, `Keyword Extraction by Stage_TF-IDF.py`, `NEW TOP 30.csv` |
| `5.2 Cluster Hotspot Transition Terms/` | `1 top50_stage_tfidf.py`, `2 Top 50 keywords per stage by mean TF-IDF.docx`, `Cluster_Excluded_Terms_List.xlsx`, `Final_20_Retained_Terms.xlsx`, `S_Ranking_Table_by_Cluster_and_Stage.xlsx`, `stage_transition.py`, `weight_robustness.py` |
| `5.3 Core Topics by Stage/` | `Mid_Level_Sub_Topic_Share_Data_by_Stage.xlsx`, `Stage_Share_Change_Period_on_Period.xlsx`, `stage_share_change.py` |
| `5.4 Topic diversity analysis/` | `Copy of 107_sub-topic distribution and SDI across five stages.xlsx`, `SDI_overall_five stages.xlsx`, `SDI trend regression_transformed.xlsx`, `sdi_full_analysis.py` |

## Running the scripts

Each script carries its usage and requirements in its module docstring.
Dependencies: `openpyxl` for the screening, sampling and chapter 5 stages;
`spaCy` with `en_core_web_sm`, the NLTK English stopword list and `scikit-learn`
for the TF-IDF stages; `numpy` for the SDI bootstrap.

The scripts read the plain-text exports of the four journals, which are licensed
material and are not included here.

## Notes

- **Full texts not included.** The 677 article files under
  `4.1 …/388_Research_Samples/388_Title_Abstract_Keywords_Body_Research_Samples/`
  and the 289 title+body samples under
  `4.1 …/289_Research_Samples/289_Title_Body_Research_Samples/` are excluded.
  Everything else in those folders (scripts, lists, keyword tables) is present.
- **Contact list not included.** `388_Title_Abstract_Keywords_Body_List.xlsx`
  holds the corresponding-author e-mail addresses of the sampled articles and
  is excluded.
- **Office metadata** (`dc:creator`, `cp:lastModifiedBy`, company fields) was
  cleared. 28 workbooks arrived with a malformed `docProps/core.xml` (missing
  namespace declarations); they were repaired so the files open normally, sheet
  data untouched.
- **Script paths**: local absolute paths (`/Users/…`, `C:/Users/…`, a WeChat
  directory) were replaced with paths relative to the script or the repository.
- Folder and file names match the author's export, including `Copy of …`.

Licence: CC BY 4.0 — see the repository [`LICENSE`](../LICENSE).
