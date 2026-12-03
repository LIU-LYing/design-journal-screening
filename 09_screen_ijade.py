import json, re, os, glob, html, unicodedata, difflib, collections

from paths import BASE
J = "Int. J. Art & Design Education"
FOLDER = "International Journal of Art & Design Education"
PAT = re.compile(r'\bdesign(?:s|ed|ing)?\b', re.I)

def nrm(s):
    s = unicodedata.normalize('NFKD', s or '')
    s = ''.join(c for c in s if not unicodedata.combining(c)).lower().replace('&', ' and ')
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()

def dp(rec):
    for k in ('published-print', 'published-online', 'issued'):
        d = rec.get(k, {}).get('date-parts', [[None]])[0]
        if d and d[0]:
            return d
    return [None]

recs = []
for it in json.load(open(f"{BASE}/crossref_ijade.json")):
    if it.get('type') == 'journal-issue':
        continue
    d = dp(it)
    t = (it.get('title') or [''])[0].strip()
    recs.append({'doi': it['DOI'].lower(), 'title': t,
                 'subtitle': ((it.get('subtitle') or [''])[0] if it.get('subtitle') else ''),
                 'authors': [((a.get('given','') + ' ' + a.get('family','')).strip()) for a in it.get('author', [])],
                 'volume': it.get('volume','') or '', 'issue': it.get('issue','') or '',
                 'page': it.get('page','') or '', 'year': d[0] if d else None,
                 'month': d[1] if len(d) > 1 else None, 'norm': nrm(t)})
by_doi = {r['doi']: r for r in recs}
GENERIC = {'introduction','editorial','review','reviews','preface','index','calendar','erratum',
           'contributors','obituary','books received','contents','abstracts','front matter','back matter'}

def doi_from_stem(stem):
    cands = []
    if stem.startswith('j.'):
        cands.append('10.1111/' + stem)
    if stem.startswith('jade.'):
        cands.append('10.1111/' + stem)
    if re.match(r'^\d{4}-\d{3}[\dX]\.\d+$', stem):
        cands += ['10.1111/' + stem, '10.1111/j.' + stem]
    if re.match(r'^[a-z]+\.\d+$', stem):
        cands.append('10.1111/' + stem)
    return cands

def find(head, stem, year):
    for d in doi_from_stem(stem):
        r = by_doi.get(d)
        if r:
            return r, 'doi'
    hn = nrm(head[:2000])
    pool = [r for r in recs if r['year'] and abs(r['year'] - year) <= 1] or recs
    best = None
    for r in pool:
        t = r['norm']; words = t.split()
        if len(t) < 10 or not words or t in GENERIC:
            continue
        if len(words) < 2 and len(t) < 8:
            continue
        if t in hn:
            early = t in nrm(head[:600])
            score = (2 if early else 0) + (2 if r['year'] == year else 1) + min(len(words), 8)/10
            if best is None or score > best[0]:
                best = (score, r)
    if best:
        return best[1], 'title'
    for ratio, r in sorted(((difflib.SequenceMatcher(None, nrm(head[:180]), r['norm']).ratio(), r) for r in pool), key=lambda x: x[0], reverse=True)[:2]:
        if ratio >= 0.9:
            return r, 'fuzzy'
    return None, None

FRONT = re.compile(r'^(editorial|introduction|notes? on contributors?|contributors|books? received|book reviews?|index|calendar|erratum|corrigendum|front matter|back matter|announcement|call for papers|in this issue|contents|preface|obituary|in memoriam|list of contributors)\b', re.I)

def classify(text, title):
    head, tail = text[:700], text[-900:]
    if re.search(r'\bBook Reviews?\b', head) or re.search(r'\bBook Reviews?\b', tail) or 'Review by:' in head:
        return 'review'
    if re.match(r'\s*REVIEWS?\s*\n', head, re.I):
        return 'review'
    if FRONT.match(title.strip()):
        return 'front'
    return 'article'

def clean(t):
    t = re.sub(r'<[^>]{1,30}>', '', t or '')
    t = html.unescape(t)
    t = re.sub(r'\s+', ' ', t).strip(' ;,')
    return re.sub(r'[:;,]+\s*$', '', t)

rows, stats = [], collections.Counter()
for p in sorted(glob.glob(os.path.join(BASE, 'text', FOLDER, '*', '*.txt'))):
    text = open(p, encoding='utf-8', errors='replace').read()
    head = text[:2500]
    hits = len(PAT.findall(head))
    stats['files'] += 1
    if not hits:
        continue
    stats['cand'] += 1
    folder_year = int(os.path.basename(os.path.dirname(p)))
    stem = os.path.basename(p)[:-4]
    r, how = find(head, stem, folder_year)
    if not r:
        stats['no_record'] += 1
        continue
    title = clean(r['title'])
    if r['subtitle']:
        title += ': ' + r['subtitle'].strip()
    typ = classify(text, title)
    y, mo = r['year'], r['month']
    date = f"{y}" + (f"-{int(mo):02d}" if mo else '') if y else str(folder_year)
    vol, iss = r['volume'], r['issue']
    rows.append({'journal': J, 'file': os.path.relpath(p, os.path.join(BASE, 'text')),
                 'folder_year': folder_year, 'date': str(date), 'year': y or folder_year,
                 'authors': '; '.join(a for a in r['authors'] if a), 'title': title,
                 'volume': vol, 'issue': iss,
                 'issue_str': f"Vol. {vol}, No. {iss}" if vol and iss else (f"Vol. {vol}" if vol else ''),
                 'pages': r['page'], 'doi': r['doi'], 'match': how, 'type': typ,
                 'kw': {'design': hits}, 'kw_str': 'design',
                 'full_hits': len(PAT.findall(text))})
    stats[how] += 1

print("stats", dict(stats), "rows", len(rows), collections.Counter(r['type'] for r in rows))

out = []
for r in rows:
    if r['type'] != 'article' or not r['authors'] or not r['title']:
        continue
    if re.match(r'^(notes? and notices?|letters? to the editor|exhibition reviews?|conference report)', r['title'], re.I):
        continue
    out.append(r)

seen, uniq = set(), []
for r in out:
    k = r['doi'].lower() if r['doi'] else re.sub(r'\W+', '', r['title'].lower())[:90]
    if k in seen:
        continue
    seen.add(k); uniq.append(r)
uniq.sort(key=lambda r: (r['date'], r['volume'].zfill(3), str(r['issue']), str(r['pages'])))
print("articles", len(out), "unique", len(uniq))
json.dump(uniq, open(f"{BASE}/ijade_design_final.json", 'w'), ensure_ascii=False, indent=1)
