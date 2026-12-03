# 用整理版单篇 TXT（Design Issues 2024-2025）重建该两年的筛选结果
import csv, re, os, json

from paths import BASE

SRC = os.environ.get("DI_SRC") or os.path.join(BASE, "src", "Design Issues TXT")

KEY = re.compile(r'\b(educat\w*|train\w*|teach\w*|learn\w*|drill\w*)\b', re.I)
MAP = [('educat', 'education'), ('train', 'training'), ('teach', 'teaching'),
       ('learn', 'learning'), ('drill', 'drilling')]

def kw(text):
    h = {}
    for m in KEY.finditer(text):
        w = m.group(0).lower()
        for stem, name in MAP:
            if w.startswith(stem):
                h[name] = h.get(name, 0) + 1
                break
    return h

def span(p):
    m = re.match(r'(\d+)\D+(\d+)$', p or '')
    return int(m.group(2)) - int(m.group(1)) + 1 if m else 1

def typ(r):
    t, f = r['标题'].strip(), r['TXT文件名']
    if re.search(r'\((Book|Exhibition) Review\)', t + f):
        return 'review'
    if re.match(r'^(book reviews?|review of)\b', t, re.I):
        return 'review'
    if span(r['页码']) <= 4:
        return 'review'
    if re.match(r'^(introduction|contributors|books received|.*\bindex\b)', t, re.I):
        return 'front'
    return 'article'

def main():
    idx = list(csv.DictReader(open(os.path.join(SRC, '论文清单_Index.csv'), encoding='utf-8-sig')))
    recs = {r['DOI'].lower(): r for r in json.load(open(f"{BASE}/crossref_journal_Design_Issues.json")) if r.get('DOI')}
    out = []
    for r in idx:
        if typ(r) != 'article':
            continue
        y, no = r['年份'], r['期号'].replace('No.', '')
        rel = f"Design Issues/{y}/{r['TXT文件名']}"
        text = open(os.path.join(BASE, 'text', rel), encoding='utf-8', errors='replace').read()
        h = kw(text[:2500])
        if not h:
            continue
        date = f"{y}-01"
        c = recs.get(r['DOI'].lower())
        if c:
            d = (c.get('published-print') or c.get('issued') or {}).get('date-parts', [[None]])[0]
            if d and d[0]:
                date = f"{d[0]}-{int(d[1]) if len(d) > 1 and d[1] else 1:02d}"
        out.append({
            'journal': 'Design Issues', 'file': rel, 'folder_year': int(y), 'date': date, 'year': int(y),
            'authors': '; '.join(a.strip() for a in r['作者'].split(', ') if a.strip()),
            'title': r['标题'].replace('：', ': ').replace('／', '/').strip(),
            'volume': '40' if y == '2024' else '41', 'issue': no,
            'issue_str': f"Vol. {'40' if y == '2024' else '41'}, No. {no}",
            'pages': r['页码'], 'doi': r['DOI'], 'match': 'curated', 'type': 'article',
            'kw': h, 'kw_str': '; '.join(k for k in ['education', 'training', 'teaching', 'learning', 'drilling'] if k in h),
            'full_hits': sum(kw(text).values())})
    json.dump(out, open(f"{BASE}/di_2425_curated.json", 'w'), ensure_ascii=False, indent=1)
    print('rows', len(out))

if __name__ == '__main__':
    main()
