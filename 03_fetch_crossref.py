import json, urllib.request, urllib.parse, time, os, sys

from paths import BASE

MAILTO = os.environ.get("CROSSREF_MAILTO", "your-email@example.org")
rows = json.load(open(f"{BASE}/index_paths.json"))
dois = sorted({r['doi'] for r in rows if r['doi']})
print("unique dois:", len(dois), flush=True)

cache_path = f"{BASE}/crossref_doi.json"
cache = json.load(open(cache_path)) if os.path.exists(cache_path) else {}

SELECT = "DOI,title,author,volume,issue,page,published-print,published-online,container-title,type,abstract,subtitle,short-container-title"

def fetch(batch):
    f = ",".join("doi:" + d for d in batch)
    url = "https://api.crossref.org/works?" + urllib.parse.urlencode({
        "filter": f, "rows": str(len(batch)), "select": SELECT,
        "mailto": MAILTO})
    req = urllib.request.Request(url, headers={"User-Agent": f"JournalMetaTool/1.0 (mailto:{MAILTO})"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)["message"]["items"]

todo = [d for d in dois if d not in cache]
print("todo:", len(todo), flush=True)
B = 30
for i in range(0, len(todo), B):
    batch = todo[i:i+B]
    for attempt in range(3):
        try:
            items = fetch(batch)
            for it in items:
                cache[it["DOI"].lower()] = it
            break
        except Exception as e:
            print("ERR", e, batch[:2], flush=True)
            time.sleep(2 + attempt*2)
    if i % 300 == 0:
        json.dump(cache, open(cache_path, "w"))
        print(i, len(cache), flush=True)
    time.sleep(0.15)

json.dump(cache, open(cache_path, "w"))
print("done", len(cache), "missing", len([d for d in dois if d.lower() not in cache]), flush=True)
