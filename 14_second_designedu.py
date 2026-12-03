# 14 二筛（设计教育词表）：在首轮结果上用 54 个词组再筛
# 词表: data/design_edu_terms.txt（一行一个，* 为前缀通配）
import json, re, os, collections

from paths import BASE
TERMS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "design_edu_terms.txt")

terms = []
for line in open(TERMS_FILE, encoding="utf-8"):
    t = line.strip().lower()
    if t and t not in terms:
        terms.append(t)
print("terms", len(terms))

def term_regex(t):
    star = t.endswith("*")
    core = t[:-1] if star else t
    parts = [p for p in re.split(r"[\s\-]+", core) if p]
    body = r"[\s\-]+".join(re.escape(p) for p in parts)
    if star:
        return re.compile(r"\b" + body + r"[a-z]*", re.I)
    last = parts[-1]
    if last.endswith("y"):
        pl = r"(?:ies|ys)?"
    elif last.endswith("s"):
        pl = r"(?:es)?"
    else:
        pl = r"(?:s|es)?"
    return re.compile(r"\b" + body + pl + r"\b", re.I)

RX = {t: term_regex(t) for t in terms}
rows = json.load(open(f"{BASE}/final_rows_all2.json"))

out = []
for r in rows:
    head = open(f"{BASE}/text/" + r["file"], encoding="utf-8", errors="replace").read()[:2500]
    found = [t for t in terms if RX[t].search(head)]
    if not found:
        continue
    o = dict(r)
    o["terms"] = found
    o["term_str"] = "; ".join(found)
    o["n_terms"] = len(found)
    o["title_terms"] = [t for t in terms if RX[t].search(r["title"])]
    out.append(o)

print("scanned", len(rows), "any", len(out))
json.dump({"terms": terms, "rows": out, "n_total": len(rows)},
          open(f"{BASE}/third_pass.json", "w"), ensure_ascii=False, indent=1)
