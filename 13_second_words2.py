import json, re, os, collections

from paths import BASE
WORDS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "words2.txt")
rows = json.load(open(f"{BASE}/final_rows_all2.json"))

raw = open(WORDS, encoding="utf-8-sig").read()
terms = []
for line in raw.splitlines():
    line = re.sub(r'^\s*\d+\s*[:.]\s*', '', line).strip()
    if not line:
        continue
    for t in re.split(r'\s*,\s*', line):
        t = t.strip().lower()
        if t and t not in terms:
            terms.append(t)

def rx(t):
    body = r'[\s\-]+'.join(re.escape(p).replace('\\-', '[\\s\\-]+') for p in t.split())
    if t.endswith('y'):
        pl = r'(?:ies|ys)?'
    elif t.endswith('s'):
        pl = r'(?:es)?'
    else:
        pl = r'(?:s|es)?'
    return re.compile(r'\b' + body + pl + r'\b', re.I)

R = {t: rx(t) for t in terms}
EDU = {'learner','student','novice','undergraduate student','postgraduate student','educator','teacher',
       'instructor','faculty','tutor','professor','pedagogy','studio','teaching','workshop',
       'pedagogical reflection','teaching reflection','learning outcome'}
HIST = {'history-oriented','historical','archival research','primary source analysis','historical material',
        'history','historical thinking','historical awareness','historiographical'}

out = []
for r in rows:
    text = open(f"{BASE}/text/" + r['file'], encoding='utf-8', errors='replace').read()[:2500]
    found = [t for t in terms if R[t].search(text)]
    if not found:
        continue
    o = dict(r)
    o['terms'] = found
    o['term_str'] = '; '.join(found)
    o['n_terms'] = len(found)
    o['title_terms'] = [t for t in terms if R[t].search(r['title'])]
    o['core'] = bool([t for t in found if t in HIST]) and bool([t for t in found if t in EDU])
    out.append(o)

tf = collections.Counter(t for o in out for t in o['terms'])
print("scanned", len(rows), "any", len(out), "ge3", sum(1 for o in out if o['n_terms'] >= 3),
      "title", sum(1 for o in out if o['title_terms']), "core", sum(1 for o in out if o['core']))
json.dump({'terms': terms, 'rows': out, 'n_total': len(rows),
           'term_freq': {t: tf[t] for t in terms}},
          open(f"{BASE}/second_pass2.json", 'w'), ensure_ascii=False, indent=1)
print(tf.most_common(8))
