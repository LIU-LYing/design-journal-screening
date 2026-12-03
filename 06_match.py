import json, re, os, unicodedata, difflib, collections

from paths import BASE
JMAP = {"Design History": "Design_History", "Design Issues": "Design_Issues", "Design Studies": "Design_Studies"}
GENERIC = {'introduction','editorial','review','reviews','preface','index','calendar','erratum',
           'contributors','obituary','books received','contents','abstracts','front matter','back matter','evaluation'}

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

records = {}
for j, key in JMAP.items():
    items = json.load(open(f"{BASE}/crossref_journal_{key}.json"))
    recs = []
    for it in items:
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
    records[j] = recs

paths = {p['file']: p['doi'] for p in json.load(open(f"{BASE}/index_paths.json"))}
cands = json.load(open(f"{BASE}/candidates.json"))
by_doi = {j: {r['doi']: r for r in rs} for j, rs in records.items()}

def find(cand, head):
    j = cand['journal']; fn_year = int(cand['file'].split('/')[1])
    head_n = nrm(head[:1800]); fn_n = nrm(cand['title_fn'])
    doi = paths.get(cand['file'])
    if doi:
        r = by_doi[j].get(doi.lower())
        if r:
            sim = difflib.SequenceMatcher(None, fn_n, r['norm']).ratio() if fn_n else 0
            if r['norm'] and (r['norm'] in head_n or sim >= 0.45 or len(fn_n.split()) < 3):
                return r, 'doi'
    pool = [r for r in records[j] if r['year'] and abs(r['year'] - fn_year) <= 2] or records[j]
    best = None
    for r in pool:
        t = r['norm']; words = t.split()
        if len(t) < 10 or not words:
            continue
        if len(words) < 2 and (t in GENERIC or len(t) < 8):
            continue
        if t in GENERIC:
            continue
        if t in head_n:
            yb = 2 if (r['year'] and abs(r['year'] - fn_year) <= 1) else 0
            sim = difflib.SequenceMatcher(None, fn_n, t).ratio() if fn_n else 0
            if yb == 0 and sim < 0.6:
                continue
            score = yb + (2 if sim >= 0.75 else 1 if sim >= 0.5 else 0) + min(len(words), 6)/10
            if best is None or score > best[0]:
                best = (score, r)
    if best:
        return best[1], 'title'
    if len(fn_n) > 12 and len(fn_n.split()) >= 2:
        scored = sorted(((difflib.SequenceMatcher(None, fn_n, r['norm']).ratio(), r) for r in pool),
                        key=lambda x: x[0], reverse=True)[:2]
        for ratio, r in scored:
            if ratio >= 0.90 and r['year'] and abs(r['year'] - fn_year) <= 1:
                return r, 'fuzzy'
    return None, None

out = []
stats = collections.Counter()
for c in cands:
    text = open(os.path.join(BASE, 'text', c['file']), encoding='utf-8').read()
    r, how = find(c, text[:2500])
    o = dict(c)
    if r:
        o.update({'m_title': r['title'], 'm_subtitle': r['subtitle'], 'm_authors': r['authors'],
                  'm_volume': r['volume'], 'm_issue': r['issue'], 'm_page': r['page'],
                  'm_year': r['year'], 'm_month': r['month'], 'm_doi': r['doi'], 'match': how})
    stats[(c['journal'], str(how))] += 1
    out.append(o)
json.dump(out, open(f"{BASE}/matched3.json", 'w'), ensure_ascii=False, indent=1)
for k, v in sorted(stats.items()): print(k, v)
