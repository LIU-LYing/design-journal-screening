# 01 语料解码 + 索引
# 用法: python3 01_normalize_corpus.py [语料根目录，默认 $CORPUS_DIR 或 ./corpus]
import glob, os, re, json, sys

from paths import BASE

ROOT = (sys.argv[1] if len(sys.argv) > 1
        else os.environ.get("CORPUS_DIR") or os.path.join(os.path.dirname(BASE), "corpus"))
OUT = os.path.join(BASE, "text")

def dec(p):
    raw = open(p, "rb").read()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16", errors="replace")
    if raw[:400].count(b"\x00") > 50:
        return raw.decode("utf-16-le", errors="replace")
    for enc in ("utf-8", "cp1252", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            pass
    return raw.decode("latin-1", errors="replace")

def main():
    rows, n = [], 0
    for p in sorted(glob.glob(os.path.join(ROOT, "*", "*", "*.txt"))):
        rel = os.path.relpath(p, ROOT)
        dst = os.path.join(OUT, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        text = dec(p)
        open(dst, "w", encoding="utf-8").write(text)
        j = rel.split(os.sep)[0]
        dois = re.findall(r"10\.\d{4,9}/[^\s\"<>\)\]]+", text[:20000])
        doi = None
        for d in dois:
            d = d.rstrip(".,;")
            if j == "Design History" and "jdh" in d: doi = d; break
            if j == "Design Issues" and "desi" in d: doi = d; break
            if j == "Design Studies" and "destud" in d: doi = d; break
        if doi is None and dois:
            doi = dois[0].rstrip(".,;")
        rows.append({"journal": j, "folder_year": rel.split(os.sep)[1],
                     "file": rel, "filename": os.path.basename(p)[:-4],
                     "doi": doi, "chars": len(text)})
        n += 1
    json.dump(rows, open(os.path.join(BASE, "index_paths.json"), "w"), ensure_ascii=False, indent=1)
    print("normalized", n, "->", OUT)

if __name__ == "__main__":
    main()
