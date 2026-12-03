import json, urllib.request, urllib.parse, time, os

from paths import BASE

MAILTO = os.environ.get("CROSSREF_MAILTO", "your-email@example.org")
ISSN = {"Design History": "0952-4649", "Design Issues": "0747-9360", "Design Studies": "0142-694X"}
SELECT = "DOI,title,author,volume,issue,page,published-print,published-online,container-title,type,subtitle"

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": f"JournalMetaTool/1.0 (mailto:{MAILTO})"})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.load(r)["message"]

for j, issn in ISSN.items():
    out = f"{BASE}/crossref_journal_{j.replace(' ','_')}.json"
    if os.path.exists(out):
        print("skip", j); continue
    items, cursor = [], "*"
    while True:
        url = "https://api.crossref.org/works?" + urllib.parse.urlencode({
            "filter": f"issn:{issn}", "rows": "1000", "cursor": cursor,
            "select": SELECT, "mailto": MAILTO})
        m = get(url)
        batch = m["items"]
        items.extend(batch)
        print(j, len(items), m.get("total-results"), flush=True)
        if len(batch) < 1000:
            break
        cursor = m["next-cursor"]
        time.sleep(0.3)
    json.dump(items, open(out, "w"))
    print("saved", j, len(items), flush=True)
