import json, urllib.request
g = lambda u: json.load(urllib.request.urlopen(u, timeout=30))
for p in ["pillow", "torch", "torchvision", "transformers", "marker-pdf", "pygments"]:
    d = g(f"https://pypi.org/pypi/{p}/json")
    rel = [(v, min((f["upload_time"][:10] for f in fs), default="")) for v, fs in d["releases"].items() if fs]
    rel.sort(key=lambda x: x[1])
    print(p, "latest", d["info"]["version"], "| recent:", ", ".join(f"{v} {t}" for v, t in rel[-6:]))
for p, v in [("torchvision", "0.26.0"), ("torchvision", "0.27.0"), ("marker-pdf", "1.10.2")]:
    r = g(f"https://pypi.org/pypi/{p}/{v}/json")["info"]["requires_dist"] or []
    print(p, v, [x for x in r if x.split(" ")[0].split(">")[0].split("=")[0].split("<")[0] in ("torch", "transformers", "pillow", "Pillow")])
for i in ["CVE-2026-4539", "PYSEC-2026-139", "PYSEC-2026-2987"]:
    d = g(f"https://api.osv.dev/v1/vulns/{i}")
    ev = [r for a in d.get("affected", []) for r in a.get("ranges", [])]
    print(i, json.dumps(ev)[:300], "|", " ".join((d.get("details") or "")[:220].split()))
