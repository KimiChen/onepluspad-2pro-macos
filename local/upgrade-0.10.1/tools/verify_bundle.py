# Check every file listed in a bundle's install.json (size and SHA-256).
# Usage: python3 -I verify_bundle.py /path/to/bundle
import hashlib, json, os, sys
from concurrent.futures import ThreadPoolExecutor
b = sys.argv[1]
files = json.load(open(os.path.join(b, "install.json")))["files"]
def check(item):
    key, f = item
    p = os.path.join(b, f["name"])
    size = os.path.getsize(p)
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(8 << 20), b""):
            h.update(chunk)
    ok = size == f["bytes"] and h.hexdigest() == f["sha256"]
    return f"{'OK  ' if ok else 'FAIL'} {f['name']:<20} {size:>12} {h.hexdigest()[:16]}", ok
with ThreadPoolExecutor(4) as ex:
    res = list(ex.map(check, files.items()))
for line, _ in res: print(line)
extra = sorted(set(os.listdir(b)) - {f["name"] for f in files.values()} - {"install.json"})
print(f"{sum(ok for _, ok in res)}/{len(res)} match; files not in manifest: {extra or 'none'}")
sys.exit(0 if all(ok for _, ok in res) else 1)
