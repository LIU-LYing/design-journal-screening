# 11 用整理版单篇 TXT 的结果替换 Design Issues 2024-2025
import json
from paths import BASE
rows = json.load(open(f"{BASE}/final_rows.json"))
keep = [r for r in rows if not (r["journal"] == "Design Issues" and str(r["date"])[:4] in ("2024", "2025"))]
new = json.load(open(f"{BASE}/di_2425_curated.json"))
json.dump(keep + new, open(f"{BASE}/final_rows.json", "w"), ensure_ascii=False, indent=1)
print("removed", len(rows) - len(keep), "added", len(new), "total", len(keep) + len(new))
