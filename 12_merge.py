# 12 合并三刊 + IJA&DE，排序输出 final_rows_all2.json
import json, re, collections
from paths import BASE
a = json.load(open(f"{BASE}/final_rows.json"))
b = json.load(open(f"{BASE}/ijade_design_final.json"))
rows = a + b
for r in rows:
    r["title"] = re.sub(r"\b((?:19|20)\d{2})\s(\d{2})\b", r"\1–\2", r["title"])
    r["title"] = re.sub(r"[:;,]\s*$", "", r["title"])
order = {"Design History": 0, "Design Issues": 1, "Design Studies": 2, "Int. J. Art & Design Education": 3}
rows.sort(key=lambda r: (order.get(r["journal"], 9), str(r["date"]), r["volume"].zfill(3), str(r["issue"]), str(r["pages"])))
json.dump(rows, open(f"{BASE}/final_rows_all2.json", "w"), ensure_ascii=False, indent=1)
print(len(rows), dict(collections.Counter(r["journal"] for r in rows)))
