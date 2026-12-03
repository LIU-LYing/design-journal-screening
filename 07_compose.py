import json, re, os, collections, unicodedata, difflib

from paths import BASE
rows = json.load(open(f"{BASE}/matched3.json"))

def nrm(s):
    s = unicodedata.normalize('NFKD', s or '')
    s = ''.join(c for c in s if not unicodedata.combining(c)).lower()
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()

KEYMAP = [('educat','education'),('train','training'),('teach','teaching'),('learn','learning'),('drill','drilling')]
ORDER = ['education','training','teaching','learning','drilling']
PAT = re.compile(r'\b(educat\w*|train\w*|teach\w*|learn\w*|drill\w*)\b', re.I)

def kw_hits(text):
    h = collections.Counter()
    for m in PAT.finditer(text):
        w = m.group(0).lower()
        for stem, name in KEYMAP:
            if w.startswith(stem):
                h[name] += 1; break
    return h

FRONT = re.compile(r'^(editorial|introduction|notes? on contributors?|contributors|books? received|index|calendar|erratum|corrigendum|front matter|back matter|announcement|call for papers|in this issue|statement of editorial policy|charter|masthead|contents|preface|acknowledgements?)\b', re.I)

def classify(text, title):
    head, tail = text[:700], text[-900:]
    if re.search(r'\bBook Reviews?\b', head) or re.search(r'\bBook Reviews?\b', tail) or 'Review by:' in head:
        return 'review'
    if re.match(r'\s*REVIEWS?\s*\n', head, re.I):
        return 'review'
    if 'Stable URL' in text[:3000] and re.search(r'^\s*Review\s*$', head, re.M):
        return 'review'
    if FRONT.match(title.strip()) or re.search(r'ISBN|pp\.|\u00a3|\$', head[:250]):
        if FRONT.match(title.strip()):
            return 'front'
    return 'article'

out = []
for r in rows:
    text = open(os.path.join(BASE, 'text', r['file']), encoding='utf-8').read()
    head = text[:2500]
    hh = kw_hits(head)
    if not hh:
        continue
    title = (r.get('m_title') or r['title_fn']).strip()
    if r.get('m_subtitle'):
        title += ': ' + r['m_subtitle'].strip()
    typ = classify(text, title)
    y = r.get('m_year'); mo = r.get('m_month')
    folder_y = int(r['file'].split('/')[1])
    date = (f"{y}" + (f"-{int(mo):02d}" if mo else '')) if y else str(folder_y)
    vol = r.get('m_volume','') or ''; iss = r.get('m_issue','') or ''
    issue_str = f"Vol. {vol}, No. {iss}" if vol and iss else (f"Vol. {vol}" if vol else '')
    authors = '; '.join(a for a in r.get('m_authors',[]) if a)
    tk = [k for k in ORDER if kw_hits(r['title_fn'])[k] or kw_hits(title)[k]]
    out.append({'journal': r['journal'], 'file': r['file'], 'folder_year': folder_y,
                'date': date, 'year': y or folder_y, 'authors': authors, 'title': title,
                'volume': vol, 'issue': iss, 'issue_str': issue_str, 'pages': r.get('m_page',''),
                'doi': r.get('m_doi') or '', 'match': r.get('match'), 'type': typ,
                'kw': {k: hh[k] for k in ORDER if hh[k]}, 'kw_str': '; '.join(k for k in ORDER if hh[k]),
                'title_kw': tk, 'full_hits': len(PAT.findall(text)),
                'title_sim': difflib.SequenceMatcher(None, nrm(r['title_fn']), nrm(title)).ratio() if r['title_fn'] else None})

json.dump(out, open(f"{BASE}/composed3.json",'w'), ensure_ascii=False, indent=1)
c = collections.Counter((x['journal'], x['type']) for x in out)
print("total", len(out)); [print(k,v) for k,v in sorted(c.items())]
art=[x for x in out if x['type']=='article']
print("articles", len(art), "no author", sum(1 for x in art if not x['authors']),
      "no issue", sum(1 for x in art if not x['issue']), "no vol", sum(1 for x in art if not x['volume']))
