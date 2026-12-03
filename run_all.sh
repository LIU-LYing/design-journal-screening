#!/usr/bin/env bash
# Run the whole pipeline, 01 -> 17.
#
#   bash run_all.sh [CORPUS_DIR]
#
# Environment variables:
#   JOURNAL_WORK     data workspace          (default: ./work)
#   CORPUS_DIR       corpus root             (default: ./corpus)
#   DI_SRC           Design Issues 2024-25   (default: $JOURNAL_WORK/src/Design Issues TXT)
#   CROSSREF_MAILTO  contact address for the Crossref API (default: your-email@example.org)
set -euo pipefail
cd "$(dirname "$0")"

export JOURNAL_WORK="${JOURNAL_WORK:-$PWD/work}"
mkdir -p "$JOURNAL_WORK"

CORPUS="${1:-${CORPUS_DIR:-$PWD/corpus}}"
echo "corpus: $CORPUS"
echo "work:   $JOURNAL_WORK"

python3 01_normalize_corpus.py "$CORPUS"

for step in 02_first_screen 03_fetch_crossref 04_fetch_journal 05_fetch_ijade \
            06_match 07_compose 08_curate 09_screen_ijade; do
  echo "--- $step"
  python3 "$step.py"
done

# 10-11 rebuild Design Issues 2024-25 from the curated per-article TXT files.
DI_DIR="${DI_SRC:-$JOURNAL_WORK/src/Design Issues TXT}"
if [ -d "$DI_DIR" ]; then
  for step in 10_screen_di2425 11_replace_di2425; do
    echo "--- $step"
    python3 "$step.py"
  done
else
  echo "--- 10/11 skipped (no '$DI_DIR'; set DI_SRC to include it)"
fi

for step in 12_merge 13_second_words2 14_second_designedu \
            15_export_first 16_export_words2 17_export_designedu; do
  echo "--- $step"
  python3 "$step.py"
done

echo "done: 3 workbooks written next to the scripts"
