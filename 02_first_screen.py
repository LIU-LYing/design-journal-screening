import glob, os, re, json

from paths import BASE
KEY = re.compile(r'\b(educat\w*|train\w*|teach\w*|learn\w*|drill\w*)\b', re.I)
KEYWORDS = ['education', 'training', 'teaching', 'learning', 'drilling']

def clean_title(j, fn):
    t = fn
    if j == "Design History":
        t = re.sub(r'\s+\d{4}\s+\d{2}\s*$', '', t)
        t = re.sub(r'\s+Get access Arrow\s*\d*\s*$', '', t)
    elif j == "Design Studies":
        t = re.sub(r'^\d{4}-\d{1,3}\s+', '', t)
        m = re.match(r'^(.*?)_(\d{4})_Design[- ]?Stud.*$', t)
        if m:
            t = m.group(1).replace('--', ': ').replace('-', ' ')
        t = re.sub(r'^\d{4}-\d{1,3}', '', t)
    elif j == "Design Issues":
        t = re.sub(r'^\[DI-\d{4}-\d+-\d+\]', '', t)
        t = re.sub(r'_20\d{12}$', '', t)
    t = re.sub(r'\s+', ' ', t).strip(' ._-')
    return t

def score_title(t):
    """0..1 how title-like a filename-derived string is"""
    if not t: return 0
    letters = sum(ch.isalpha() for ch in t)
    if letters < 12: return 0
    if re.search(r'(EBSCO|FullText|epad\d|^\[|^10\.)', t, re.I): return 0.1
    words = t.split()
    if len(words) < 3: return 0.3
    return 1.0

rows = []
for j in ["Design History", "Design Issues", "Design Studies"]:
    for p in sorted(glob.glob(os.path.join(BASE, 'text', j, '*', '*.txt'))):
        t = open(p, encoding='utf-8').read()
        fn = os.path.basename(p)[:-4]
        title = clean_title(j, fn)
        head = t[:2500]
        matches = {}
        for m in KEY.finditer(head):
            w = m.group(0).lower()
            stem = next(k for k in ('educat','train','teach','learn','drill') if w.startswith(k))
            matches.setdefault(stem, []).append(m.start())
        # where
        fields = []
        low_head = head.lower()
        if KEY.search(title): fields.append('title')
        if re.search(r'\bkeywords?\b', low_head) and KEY.search(head[low_head.find('keywords'):low_head.find('keywords')+400] if 'keywords' in low_head else ''):
            fields.append('keywords')
        if 'abstract' in low_head[:1200]:
            fields.append('abstract')
        full = len(KEY.findall(t))
        rows.append({
            'journal': j, 'file': os.path.relpath(p, os.path.join(BASE,'text')),
            'filename': fn, 'title_fn': title, 'title_score': score_title(title),
            'head_hits': {k: len(v) for k, v in matches.items()},
            'head_total': sum(len(v) for v in matches.values()),
            'fields': fields, 'full_hits': full,
            'first_pos': min((min(v) for v in matches.values()), default=None),
        })

json.dump(rows, open(f"{BASE}/candidates.json", 'w'), ensure_ascii=False, indent=1)
import collections
print(len(rows))
print(collections.Counter((r['journal'], r['head_total'] > 0) for r in rows))
print("low title score among matched:",
      collections.Counter(r['journal'] for r in rows if r['head_total']>0 and r['title_score']<0.5))
