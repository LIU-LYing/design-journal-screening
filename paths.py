"""Filesystem layout for the screening pipeline.

Everything is resolved relative to this file, so the repository can be cloned
anywhere.  Override the data workspace with the JOURNAL_WORK environment
variable (default: ./work, created on demand by run_all.sh).

    work/
    ├── text/                 decoded corpus (mirrors the corpus tree)
    ├── index_paths.json      produced by 01
    ├── candidates.json       produced by 02
    ├── crossref_*.json       produced by 03-05
    └── final_rows_all2.json  final merged rows, consumed by the exports
"""

import os

HERE = os.path.dirname(os.path.abspath(__file__))

BASE = os.environ.get("JOURNAL_WORK") or os.path.join(HERE, "work")

# where 15-17 write the three workbooks
OUT_DIR = os.environ.get("OUT_DIR") or HERE
