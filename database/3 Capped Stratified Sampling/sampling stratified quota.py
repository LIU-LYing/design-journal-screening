#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Stratified quota sampling of the four design journals
=====================================================
Design: "journal x historical period" stratification with a per-cell cap.

  1. Each journal-year folder is assigned to one of five decades:
     1980s, 1990s, 2000s, 2010s, 2020s.  Four journals x five periods
     give 20 cells (none empty).
  2. A cell whose size N is at most K is taken in full (census).
     A cell larger than K contributes exactly K articles.
  3. Inside a sampled cell, the K slots are apportioned across publication
     years in proportion to the number of articles in each year, using the
     largest-remainder method.  Ties are broken towards the earlier year.
  4. Within a year, articles are drawn without replacement by
     random.Random(seed=42).  The RNG is derived from crc32 of
     "journal|period|year" and the candidates are ordered by a
     content-independent key (MD5 of the folded file stem), so the result
     never depends on filesystem order or file timestamps.

The output is deterministic: re-running the script reproduces the same
sample, byte for byte, on any machine.

Usage
-----
  python3 "sampling stratified quota.py" \
      --corpus  "/path/to/screened_texts" \
      --outdir  ./out \
      --manifest "/path/to/TXT_research_articles/_file_manifest.csv" \
      --k 35 --seed 42 --copy

The manifest is optional; it only enriches the sample list with author,
volume/issue/pages and DOI taken from the original corpus inventory.  If one is
supplied it must provide the columns `relative_path`, `title`, `authors`,
`volume`, `issue`, `pages`, `doi` and `chars`.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import os
import random
import re
import shutil
import sys
import unicodedata
import zlib
from collections import defaultdict

JOURNALS = [
    "Design History",
    "Design Issues",
    "Design Studies",
    "International Journal of Art & Design Education",
]
PERIODS = ["1980s", "1990s", "2000s", "2010s", "2020s"]
CELL_CODE = {
    "Design History": "DH",
    "Design Issues": "DI",
    "Design Studies": "DS",
    "International Journal of Art & Design Education": "IJADE",
}


def period_of(year: int) -> str:
    if year < 1990:
        return "1980s"
    if year < 2000:
        return "1990s"
    if year < 2010:
        return "2000s"
    if year < 2020:
        return "2010s"
    return "2020s"


def fold(text: str) -> str:
    """Lower-case, strip diacritics and punctuation, drop a trailing ' 1988 01'."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch)).lower()
    text = re.sub(r"\s+\d{4}\s+\d{2}$", "", text)
    return re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "", text)


def stable_key(filename: str) -> str:
    """Order candidates by a hash of the folded stem; no timestamps involved."""
    stem = os.path.splitext(filename)[0]
    return hashlib.md5(fold(stem).encode("utf-8")).hexdigest()


def rng_for(*parts: str, seed: int) -> random.Random:
    """A random source that depends only on journal, period and year."""
    material = "|".join(parts).encode("utf-8")
    derived = zlib.crc32(material) ^ (seed * 0x9E3779B1 & 0xFFFFFFFF)
    return random.Random(derived)


def largest_remainder(total: int, weights: dict[str, int]) -> dict[str, int]:
    """Apportion `total` slots over keys; floor first, then by largest remainder."""
    weight_sum = sum(weights.values())
    raw = {key: total * w / weight_sum for key, w in weights.items()}
    alloc = {key: int(value) for key, value in raw.items()}
    left = total - sum(alloc.values())
    order = sorted(raw, key=lambda key: (-(raw[key] - alloc[key]), int(key)))
    for key in order[:left]:
        alloc[key] += 1
    return alloc


def load_manifest(path: str | None) -> dict[str, dict]:
    """Index the original inventory by folded title and by folded filename."""
    if not path or not os.path.exists(path):
        return {}
    table: dict[str, dict] = {}
    with open(path, encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            rel = (row.get("relative_path") or "").replace("\\", "/")
            stem = os.path.splitext(os.path.basename(rel))[0]
            for raw in (row.get("title", ""), stem):
                key = fold(raw)
                if key:
                    table.setdefault(key, row)
    return table


def scan_corpus(root: str):
    """Return {(journal, period): {year: [paths]}}."""
    cells = defaultdict(lambda: defaultdict(list))
    for journal in sorted(os.listdir(root)):
        jdir = os.path.join(root, journal)
        if not os.path.isdir(jdir):
            continue
        for year_name in sorted(os.listdir(jdir)):
            ydir = os.path.join(jdir, year_name)
            if not os.path.isdir(ydir) or not year_name.isdigit():
                continue
            files = sorted(f for f in os.listdir(ydir)
                           if f.lower().endswith(".txt") and not f.startswith("._"))
            if files:
                cells[(journal, period_of(int(year_name)))][int(year_name)] = [
                    os.path.join(ydir, f) for f in files
                ]
    return cells


def clean_title(filename: str) -> str:
    stem = os.path.splitext(filename)[0]
    stem = re.sub(r"\s{2,}\d{4}\s+\d{2}$", "", stem)
    return re.sub(r"\s+\d{4}\s+\d{2}$", "", stem).strip()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Stratified quota sampling: journal x historical period, cap K per cell.")
    parser.add_argument("--corpus", required=True, help="root of the journal/year TXT corpus")
    parser.add_argument("--outdir", default=".", help="output directory")
    parser.add_argument("--manifest", default=None, help="optional original inventory CSV")
    parser.add_argument("--k", type=int, default=35, help="cap per journal-period cell (default 35)")
    parser.add_argument("--seed", type=int, default=42, help="random seed (default 42)")
    parser.add_argument("--copy", action="store_true",
                        help="copy the sampled TXT into outdir/sample_text/")
    parser.add_argument("--notes", action="store_true",
                        help="write a short English protocol note (sampling_protocol_EN.md)")
    args = parser.parse_args(argv)

    outdir = os.path.abspath(args.outdir)
    os.makedirs(outdir, exist_ok=True)
    manifest = load_manifest(args.manifest)
    cells = scan_corpus(args.corpus)
    total_n = sum(len(v) for years in cells.values() for v in years.values())
    if total_n == 0:
        print("Empty corpus; check --corpus.", file=sys.stderr)
        return 1

    plan, picked = [], []
    for journal in JOURNALS:
        for period in PERIODS:
            years = cells.get((journal, period), {})
            if not years:
                continue
            cell_n = sum(len(v) for v in years.values())
            census = cell_n <= args.k
            take = cell_n if census else args.k
            alloc = largest_remainder(take, {str(y): len(v) for y, v in years.items()})

            for year in sorted(years):
                candidates = sorted(years[year], key=lambda p: stable_key(os.path.basename(p)))
                quota = alloc.get(str(year), 0)
                chosen = set(rng_for(journal, period, str(year), seed=args.seed)
                             .sample(candidates, quota)) if quota else set()
                for path in candidates:
                    name = os.path.basename(path)
                    meta = manifest.get(fold(clean_title(name)), {})
                    row = {
                        "journal": journal,
                        "period": period,
                        "year": year,
                        "cell": f"{CELL_CODE[journal]}-{period}",
                        "cell_total": cell_n,
                        "cell_quota": take,
                        "census": "yes" if census else "no",
                        "year_total": len(candidates),
                        "year_quota": quota,
                        "selected": "1" if path in chosen else "0",
                        "file_name": name,
                        "title": meta.get("title") or clean_title(name),
                        "authors": meta.get("authors", ""),
                        "volume_issue_pages": " ".join(
                            x for x in [meta.get("volume", ""), meta.get("issue", ""),
                                        meta.get("pages", "")] if x),
                        "doi": meta.get("doi", ""),
                        "chars": meta.get("chars") or str(os.path.getsize(path)),
                        "relative_path": os.path.relpath(path, args.corpus).replace("\\", "/"),
                    }
                    plan.append(row)
                    if path in chosen:
                        picked.append(row)

    picked.sort(key=lambda r: (JOURNALS.index(r["journal"]), PERIODS.index(r["period"]),
                               r["year"], r["file_name"]))
    for i, row in enumerate(picked, 1):
        row["sample_id"] = i

    plan_cols = ["journal", "period", "year", "cell", "cell_total", "cell_quota", "census",
                 "year_total", "year_quota", "selected", "file_name", "title", "authors",
                 "volume_issue_pages", "doi", "chars", "relative_path"]
    with open(os.path.join(outdir, "sampling_plan_full_corpus.csv"), "w",
              encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=plan_cols, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(plan)

    sample_cols = ["sample_id", "journal", "period", "year", "cell", "census", "title",
                   "authors", "volume_issue_pages", "doi", "chars", "file_name", "relative_path"]
    with open(os.path.join(outdir, "sample_list.csv"), "w",
              encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=sample_cols, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(picked)

    if args.copy:
        base = os.path.join(outdir, "sample_text")
        for row in picked:
            target = os.path.join(base, row["journal"], row["period"], str(row["year"]))
            os.makedirs(target, exist_ok=True)
            shutil.copy2(os.path.join(args.corpus, row["relative_path"]), target)

    # ---- console summary ----
    print(f"Population N = {total_n:,}")
    print(f"Cells        = {len(cells)} ({len(JOURNALS)} journals x {len(PERIODS)} periods)")
    print(f"Sample n     = {len(picked):,} ({len(picked) / total_n:.1%})")
    print()
    header = f"{'journal':48s}{'N':>6s}{'n':>6s}{'share':>8s}"
    print(header)
    print("-" * len(header))
    for journal in JOURNALS:
        n_j = sum(1 for r in picked if r["journal"] == journal)
        total_j = sum(len(v) for (j, _), years in cells.items() if j == journal
                      for v in years.values())
        print(f"{journal:48s}{total_j:>6d}{n_j:>6d}{n_j / len(picked):>7.1%}")
    print("-" * len(header))
    print(f"{'total':48s}{total_n:>6d}{len(picked):>6d}{1.0:>7.1%}")

    if args.notes:
        census_cells = [f"{j} {p}" for (j, p), years in cells.items()
                        if sum(len(v) for v in years.values()) <= args.k]
        md5 = hashlib.md5(open(os.path.join(outdir, "sample_list.csv"), "rb").read()).hexdigest()
        lines = [
            "# Sampling protocol (English)",
            "",
            f"- Frame: {total_n:,} research articles from four design journals, organised as "
            "'journal / publication year' folders.",
            f"- Strata: journal x decade (1980s, 1990s, 2000s, 2010s, 2020s), "
            f"{len(cells)} cells.",
            f"- Quota: k = {args.k} per cell; cells with N <= {args.k} are censused "
            f"({len(census_cells)} cells: {', '.join(census_cells)}).",
            f"- Within-cell allocation: proportional to the yearly article counts, "
            "largest-remainder rounding, ties to the earlier year.",
            f"- Selection: random.Random(seed={args.seed}), without replacement; the seed is "
            "derived per journal-period-year via CRC32, and candidates are ordered by an "
            "MD5 of the folded file stem, so the draw is independent of filesystem order.",
            f"- Realised sample: n = {len(picked):,} articles ({len(picked) / total_n:.1%} of the frame).",
            f"- Reproducibility check: MD5 of sample_list.csv = `{md5}`.",
            "",
            "Journals: " + "; ".join(
                f"{j} {sum(1 for r in picked if r['journal'] == j)}" for j in JOURNALS) + ".",
        ]
        with open(os.path.join(outdir, "sampling_protocol_EN.md"), "w", encoding="utf-8") as handle:
            handle.write("\n".join(lines) + "\n")
        print(f"\nWrote {os.path.join(outdir, 'sampling_protocol_EN.md')}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
