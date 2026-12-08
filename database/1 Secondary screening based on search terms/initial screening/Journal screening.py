"""Screen every full text by journal, copy the included originals and export the
screening record as an Excel workbook.

Usage:    python "01_Journal screening.py"
Requires: openpyxl
"""

from collections import Counter
from contextlib import contextmanager
import os
from pathlib import Path
import re
import shutil
import tempfile
import unicodedata


EDUCATION_RULE = "education|training|teaching|learning|drilling"
JOURNAL_RULES = {
    "Design History": EDUCATION_RULE,
    "Design Issues": EDUCATION_RULE,
    "Design Studies": EDUCATION_RULE,
    "International Journal of Art & Design Education": "design",
}
LEGACY_BYTES = re.compile(rb"[\x80-\xff]+")


def journal_key(name):
    """Normalise a journal name for matching, so that full-width characters and
    invisible format characters do not break the comparison. The original folder
    name is kept when files are saved."""
    text = unicodedata.normalize("NFKC", name)
    visible = "".join(char for char in text if unicodedata.category(char) != "Cf")
    return " ".join(visible.casefold().split())


def publication_year(relative):
    if len(relative.parts) < 3:
        return None
    directory = unicodedata.normalize("NFKC", relative.parts[1]).strip()
    return int(directory) if re.fullmatch(r"[0-9]{4}", directory) else None


def long_path(path):
    """Use extended-length paths on Windows so that long file names or deep
    folder levels are not truncated."""
    value = str(path)
    if os.name != "nt" or value.startswith("\\\\?\\"):
        return path
    if value.startswith("\\\\"):
        return Path("\\\\?\\UNC\\" + value[2:])
    return Path("\\\\?\\" + value)


def read_article(path):
    """Return the decoded text and an encoding label. The original bytes are
    kept untouched so that included files can be copied as they are."""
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

    # A few older documents contain damaged bytes. Repair them span by span so
    # that neighbouring ASCII letters are not swallowed.
    repaired = LEGACY_BYTES.sub(
        lambda span: span[0].decode("gb18030", errors="replace").encode("utf-8"),
        data,
    )
    return repaired.decode("utf-8"), "gb18030 (repaired)"


@contextmanager
def staged_result(destination):
    """Publish a result only once it is complete; if writing fails the previous
    result is kept."""
    staging = Path(tempfile.mkdtemp(prefix=f".{destination.name}-staging-", dir=destination.parent))
    result = staging / "result"
    backup = staging / "previous"
    keep_backup = False
    try:
        result.mkdir()
        yield result
        try:
            destination.rename(backup)
            keep_backup = True
        except FileNotFoundError:
            pass
        try:
            result.rename(destination)
        except OSError:
            if keep_backup:
                backup.rename(destination)
                keep_backup = False
            raise
        keep_backup = False
    finally:
        if not keep_backup:
            shutil.rmtree(staging)


def screen_journal(source, journal_dir, rule, target):
    pattern = re.compile(rule, re.IGNORECASE | re.ASCII)
    rule_words = rule.split("|")
    journal = journal_dir.name
    (target / journal).mkdir()
    for path in sorted(journal_dir.rglob("*")):
        relative = path.relative_to(source)
        if path.is_dir():
            (target / relative).mkdir(parents=True, exist_ok=True)
            continue
        if not path.is_file():
            continue
        year = publication_year(relative)
        if path.suffix.casefold() != ".txt":
            yield [journal, "Skipped (not a TXT file)", "", "", "", relative.as_posix(), year]
            continue

        body, encoding = read_article(path)
        found = {match[0].lower() for match in pattern.finditer(body)}
        matches = ", ".join(word for word in rule_words if word in found)
        if matches:
            copied = target / relative
            copied.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, copied)
        yield [journal, "Included" if matches else "Not included", matches, rule, encoding,
               relative.as_posix(), year]


def write_workbook(rows, output, *, title="Screening details",
                   headers=("Journal", "Screening flag", "Matched keywords", "Matching rule",
                            "Text encoding", "Original file relative path", "Year"),
                   widths=(48, 19, 42, 50, 22, 97, 10), wrapped_columns=(6,)):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.table import Table, TableStyleInfo

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = title
    sheet.freeze_panes = "A2"
    sheet.sheet_view.showGridLines = False
    sheet.append(headers)
    for row in rows:
        sheet.append(row)

    for index, width in enumerate(widths, start=1):
        sheet.column_dimensions[get_column_letter(index)].width = width
    sheet.row_dimensions[1].height = 25
    for cell in sheet[1]:
        cell.font = Font(name="Microsoft YaHei", size=10, color="FFFFFF", bold=True)
        cell.fill = PatternFill("solid", fgColor="23466B")
        cell.alignment = Alignment(vertical="center")
    body_font = Font(name="Microsoft YaHei", size=10, color="172B42")
    body_alignment = Alignment(vertical="center")
    path_alignment = Alignment(vertical="center", wrap_text=True)
    for cells in sheet.iter_rows(min_row=2):
        for cell in cells:
            cell.font = body_font
            cell.alignment = body_alignment
        longest = 0
        for column in wrapped_columns:
            cell = cells[column - 1]
            cell.alignment = path_alignment
            longest = max(longest, len(cell.value or ""))
        height = 21 if longest <= 90 else 32 if longest <= 175 else 47 + 15 * ((longest - 176) // 90)
        sheet.row_dimensions[cells[0].row].height = min(height, 400)

    last_column = get_column_letter(len(headers))
    table = Table(displayName="ScreeningResults", ref=f"A1:{last_column}{sheet.max_row}")
    table.tableStyleInfo = TableStyleInfo(name="TableStyleLight9", showRowStripes=True)
    sheet.add_table(table)
    workbook.save(output)


def screen_dataset(source, destination):
    directories = [path for path in source.iterdir() if path.is_dir()]
    folders = {journal_key(path.name): path for path in directories}
    rules = {journal_key(journal): rule for journal, rule in JOURNAL_RULES.items()}
    if len(directories) != len(rules) or folders.keys() != rules.keys():
        names = "; ".join(path.name for path in directories)
        raise ValueError("The dataset must contain the four specified journals; "
                         f"the folders found are: {names}")

    rows = []
    with staged_result(destination) as result:
        target = result / "screened_texts"
        target.mkdir()
        for journal, rule in rules.items():
            folder = folders[journal]
            journal_rows = list(screen_journal(source, folder, rule, target))
            counts = Counter(row[1] for row in journal_rows)
            rows.extend(journal_rows)
            total = counts["Included"] + counts["Not included"]
            print(f"{folder.name}: included {counts['Included']:,} / {total:,}", flush=True)
        write_workbook(rows, result / "screening details.xlsx")
    print(f"Saved records for {len(rows):,} source files.")


if __name__ == "__main__":
    project = long_path(Path(__file__).resolve().parent)
    screen_dataset(project / "dataset", project / "screening_results")
