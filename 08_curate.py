import json, re, os, collections, unicodedata, difflib, html

from paths import BASE
rows = [x for x in json.load(open(f"{BASE}/composed3.json")) if x['type'] == 'article']

# --- manual curation of edge cases -----------------------------------------
EXCLUDE_KEYS = [
    'Work in Progress  1991', 'Design History Society Conference', 'Anthony Coulson',
    '[DI-1985-2-16]', '[DI-1991-2-9]', '[DI-1996-2-8]', 'Bobos in Paradise',
    'Rememberances of Philip', 'Creative Code', 'Brighton 05-06-07',
    'Designerly Ways of Knowing', 'Airworld', 'Josef Hoffmann', 'The Transformer',
    'Standards.txt', 'Icograda', 'Images of the Pacific Rim', 'Pablo; Design is One',
    '2018 Resources', 'Anni Albers', "Authors' Index", 'EBSCO-FullText',
    'Glanzrevuen', 'Liubov Popova', 'Visual Resources for Design',
    'Bloomsbury Design Library', 'Museum Boijmans',
]
OVERRIDES = {
    'On the Current State of Brazilian Graphic Design Historiography': dict(
        authors='Farias, Priscila Lena', date='2015', volume='28', issue='', pages='epv040',
        doi='10.1093/jdh/epv040', title='On the Current State of Brazilian Graphic Design Historiography'),
    'Postmodern Propaganda': dict(
        authors='Cubbin, Tom', date='2016', volume='29', issue='', pages='epw028',
        doi='10.1093/jdh/epw028',
        title='Postmodern Propaganda? Semiotics, environment and the historical turn in Soviet design 1972–1985'),
    'The work of masculine fingers': dict(
        authors='McBrinn, Joseph', date='2016', volume='29', issue='', pages='epw043',
        doi='10.1093/jdh/epw043',
        title='‘The work of masculine fingers’: the Disabled Soldiers’ Embroidery Industry, 1918–1955'),
    'Design Quality, Mechanization and Taste': dict(
        authors='Tierney, Matt', date='2017', volume='30', issue='', pages='epw055',
        doi='10.1093/jdh/epw055',
        title='Design Quality, Mechanization and Taste in the British Textile Printing Industry, 1839–1852'),
    'Fostering Natural World Engagements': dict(
        authors='Phillips, Robert; Abbas-Nazari, Amir', date='2022', volume='38', issue='2',
        pages='47-63', doi='10.1162/desi_a_00681',
        title='Fostering Natural World Engagements: Design Lessons and Issues from The My Naturewatch Training Programme'),
    'A case study in action research': dict(
        authors='Baynes, Ken', date='1982', volume='3', issue='4', pages='213-219',
        doi='10.1016/0142-694x(82)90039-4', title='A case study in action research'),
    'Evaluation': dict(
        authors='Gregory, S. A.', date='1982', volume='3', issue='3', pages='149-152',
        doi='', title='Evaluation'),
}

def span(p):
    m = re.match(r'(\d+)\D+(\d+)$', p or '')
    if m:
        return int(m.group(2)) - int(m.group(1)) + 1
    return 1 if re.match(r'^\d+$', p or '') else None

def clean_title(t):
    t = re.sub(r'<[^>]{1,30}>', '', t or '')
    t = html.unescape(t)
    t = re.sub(r'\s+Get access\s*\d*\s*$', '', t, flags=re.I)
    return re.sub(r'\s+', ' ', t).strip()

def clean_authors(a):
    a = re.sub(r'\s+', ' ', a or '').strip(' ;,')
    return a

final, dropped_review, dropped_front = [], 0, 0
for x in rows:
    fn = x['file'].split('/')[-1]
    if any(k.lower() in fn.lower() for k in EXCLUDE_KEYS):
        continue
    title = clean_title(x['title'])
    # front-matter patterns
    if re.match(r'^(editorial|introduction|notes on contributors?|contributors|books? received|index|calendar|erratum|corrigendum|front matter|back matter|announcement|call for papers|in this issue|statement of editorial policy|charter|masthead|contents|preface|acknowledg|obituary|in memoriam|resources|authors?\W+index)\b', title, re.I):
        dropped_front += 1; continue
    # DH short items = book reviews (2-4 pages, no abstract)
    if x['journal'] == 'Design History':
        s = span(x['pages'])
        has_abs = bool(re.search(r'\bAbstract\b|\bKeywords\b', open(f"{BASE}/text/" + x['file'], encoding='utf-8', errors='replace').read()[:3000], re.I))
        if s is not None and s <= 4 and not has_abs:
            dropped_review += 1; continue
    row = dict(x)
    row['title'] = title
    row['authors'] = clean_authors(x['authors'])
    for key, ov in OVERRIDES.items():
        if key.lower() in title.lower():
            row.update(ov)
            row['title'] = ov['title']
            break
    y = str(row['date'])[:4]
    if not row['volume'] and y.isdigit():
        yy = int(y)
        if x['journal'] == 'Design History' and 1988 <= yy <= 2026:
            row['volume'] = str(yy - 1987)
        elif x['journal'] == 'Design Issues' and 1985 <= yy <= 2026:
            row['volume'] = str(yy - 1984)
    row['issue_str'] = (f"Vol. {row['volume']}, No. {row['issue']}" if row['volume'] and row['issue']
                        else (f"Vol. {row['volume']}" if row['volume'] else ''))
    if not row['authors'] or not row['title']:
        continue
    final.append(row)

# --- dedupe ----------------------------------------------------------------
def key(r):
    if r['doi']:
        return ('doi', r['doi'])
    return ('t', r['journal'], re.sub(r'\W+', '', r['title'].lower())[:90])

best = {}
for r in final:
    k = key(r)
    score = (bool(r['authors']), bool(r['volume']), bool(r['issue']), bool(r['pages']), r['match'] == 'doi')
    if k not in best or score > best[k][0]:
        best[k] = (score, r)

uniq = [v[1] for v in best.values()]

# two Design Issues 2024 articles recovered from EBSCO fragments (metadata from Crossref)
for add in [
    dict(journal='Design Issues', file='Design Issues/2024/EBSCO-FullText-11_23_2026 (1)-1.txt',
         date='2024-04', volume='40', issue='2', pages='68-80', doi='10.1162/desi_a_00756',
         authors='Beckett, Stephen', title='Design Semiotics and the Economy of Surplus-Enjoyment',
         kw={'education': 1}, kw_str='education', full_hits=1),
    dict(journal='Design Issues', file='Design Issues/2024/EBSCO-FullText-11_23_2026 (4).txt',
         date='2024-01', volume='40', issue='1', pages='15-30', doi='10.1162/desi_a_00741',
         authors='Kolks, Laurens', title='Devices of Articulation: Who Ever Said They Have to Be Smart?',
         kw={'learning': 1}, kw_str='learning', full_hits=1),
]:
    add['issue_str'] = f"Vol. {add['volume']}, No. {add['issue']}"
    uniq.append(add)
uniq.sort(key=lambda r: (r['journal'], str(r['date']), r['volume'].zfill(3), r['issue'], str(r['pages'])))
print("final", len(uniq), "dropped review", dropped_review, "front", dropped_front,
      "dups", len(final) - len(uniq))
print(collections.Counter(r['journal'] for r in uniq))
print("no issue", sum(1 for r in uniq if not r['issue']), "no vol", sum(1 for r in uniq if not r['volume']))
json.dump(uniq, open(f"{BASE}/final_rows.json", 'w'), ensure_ascii=False, indent=1)
