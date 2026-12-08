"""Screen the texts included in the first round by phrase; a text is included as
soon as one rule matches.

Usage:    python "02_Journal screening2.py"
An asterisk matches zero or more characters inside the last word. Plain phrases
match whole words only.
"""

from collections import Counter, defaultdict
from importlib import import_module
from pathlib import Path
import re
import shutil
import unicodedata

first_screening = import_module("01_Journal screening")


PHRASES = tuple(dict.fromkeys("""
design learner*
design student*
novice designer
undergraduate design student
postgraduate design student*
design educator
design teacher*
design instructor
design faculty
studio tutor*
design professor*
design studio pedagogy
studio-based learning
studio teaching
design workshop*
history-oriented design
historically informed design
inquiry-based design learning
project-based design learning
design course*
design curriculum
field project*
fieldwork
archival research
primary source analysis
historical material*
design history
history of design
design theory
design methodology
design method*
critical design
critical practice
speculative design
design cognition
design thinking
cognitive development
conceptual understanding
design reasoning
critical thinking
critical reflection
critical design literacy
critical awareness
design critique
historical literacy
historical thinking
historical awareness
contextual understanding
historiographical
pedagogical reflection
teaching reflection
curriculum evaluation
course assessment
learning outcome
""".strip().splitlines()))
DASHES = str.maketrans({char: "-" for char in "‐‑‒–—−"})
SOFT_HYPHEN = re.compile(r"\u00ad[ \t]*(?:\r?\n[ \t]*)?")
LINE_WRAP = re.compile(r"(?<=[^\W\d_])-[ \t]*\r?\n[ \t]*(?=[^\W\d_])")
SECOND_OUTPUT = "secondary_screening_results"
MATCHED_TEXTS = "screened_texts"


def compile_rules():
    by_prefix = defaultdict(list)
    for phrase in PHRASES:
        words = phrase.rstrip("*").split()
        prefix = words[0].split("-")[0]
        parts = [r"(?:\s*-\s*|\s+)".join(map(re.escape, word.split("-"))) for word in words]
        suffix = r"\w*" if phrase.endswith("*") else ""
        pattern = re.compile(r"\s+".join(parts) + suffix + r"(?!\w)", re.IGNORECASE)
        by_prefix[prefix].append((phrase, pattern))
    prefixes = re.compile(r"\b(?:" + "|".join(map(re.escape, by_prefix)) + r")\b", re.IGNORECASE)
    return by_prefix, prefixes


RULES_BY_PREFIX, PREFIXES = compile_rules()


def matching_rules(body):
    body = SOFT_HYPHEN.sub("", unicodedata.normalize("NFKC", body).translate(DASHES))
    joined = LINE_WRAP.sub("", body)
    variants = (body,) if joined == body else (body, joined)
    matches = set()
    for text in variants:
        for match in PREFIXES.finditer(text):
            for phrase, rule in RULES_BY_PREFIX.get(match[0].lower(), ()):
                if phrase not in matches and rule.match(text, match.start()):
                    matches.add(phrase)
    return [phrase for phrase in PHRASES if phrase in matches]


def screen_again(source, destination):
    if not source.is_dir():
        raise FileNotFoundError('The texts included in the first round were not found; '
                                'run "01_Journal screening.py" first.')
    counts = defaultdict(Counter)
    rows = []
    with first_screening.staged_result(destination) as result:
        target = result / MATCHED_TEXTS
        target.mkdir()
        for path in sorted(source.rglob("*")):
            relative = path.relative_to(source)
            if path.is_dir():
                (target / relative).mkdir(parents=True, exist_ok=True)
                continue
            if path.suffix.casefold() != ".txt" or not path.is_file():
                continue
            body, _ = first_screening.read_article(path)
            hits = matching_rules(body)
            journal = relative.parts[0]
            if hits:
                copied = target / relative
                copied.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, copied)
            status = "Included" if hits else "Not included"
            rows.append([journal, first_screening.publication_year(relative), status,
                         ", ".join(hits), relative.as_posix()])
            counts[journal][status] += 1
        first_screening.write_workbook(
            rows, result / "secondary screening details.xlsx",
            title="Secondary screening details",
            headers=("Journal", "Year", "Second-screening flag", "Matched rules",
                     "Original file relative path"),
            widths=(48, 10, 18, 97, 97), wrapped_columns=(4, 5),
        )
    for journal, count in counts.items():
        print(f"{journal}: included {count['Included']:,} / {sum(count.values()):,}", flush=True)
    print(f"Saved {len(rows):,} second-screening records from {len(PHRASES)} rules.")


if __name__ == "__main__":
    project = first_screening.long_path(Path(__file__).resolve().parent)
    screen_again(project / "screening_results" / "screened_texts", project / SECOND_OUTPUT)
