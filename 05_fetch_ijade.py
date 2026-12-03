import json, urllib.request, urllib.parse, time, os

from paths import BASE

MAILTO = os.environ.get("CROSSREF_MAILTO", "your-email@example.org")
SELECT = "DOI,title,author,volume,issue,page,published-print,published-online,container-title,type,subtitle"
OUT = f"{BASE}/crossref_ijade.json"
items = {}
for issn in ["1476-8062", "1476-8070", "0260-9991"]:
    cursor = "*"
    while True:
        url = "https://api.crossref.org/works?" + urllib.parse.urlencode({
            "filter": f"issn:{issn}", "rows": "1000", "cursor": cursor,
            "select": SELECT, "mailto": MAILTO})
        req = urllib.request.Request(url, headers={"User-Agent": f"JournalMetaTool/1.0 (mailto:{MAILTO})"})
        m = json.load(urllib.request.urlopen(req, timeout=90))["message"]
        batch = m["items"]
        for it in batch:
            items[it["DOI"].lower()] = it
        print(issn, len(batch), m.get("total-results"), "unique", len(items), flush=True)
        if len(batch) < 1000:
            break
        cursor = m["next-cursor"]
        time.sleep(0.3)
json.dump(list(items.values()), open(OUT, "w"))
print("saved", len(items))
