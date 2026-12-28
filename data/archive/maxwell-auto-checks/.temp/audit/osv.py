import json, sys, urllib.request
IDS = """CVE-2026-4539 PYSEC-2024-277 PYSEC-2025-183 CVE-2026-1839 PYSEC-2025-211 PYSEC-2025-212 PYSEC-2025-213 PYSEC-2025-214 PYSEC-2025-215 PYSEC-2025-216 PYSEC-2025-217 PYSEC-2025-218 CVE-2026-4372 PYSEC-2026-2290 CVE-2026-9856 PYSEC-2026-4174 PYSEC-2025-189 PYSEC-2025-190 PYSEC-2025-191 PYSEC-2025-192 PYSEC-2025-193 PYSEC-2025-194 PYSEC-2025-195 PYSEC-2025-196 PYSEC-2025-197 PYSEC-2025-210 PYSEC-2026-139 CVE-2025-3000 CVE-2026-114612 CVE-2026-137940 CVE-2026-145808""".split()
for i in IDS:
    try:
        d = json.load(urllib.request.urlopen(f"https://api.osv.dev/v1/vulns/{i}", timeout=30))
    except Exception as e:
        print(i, "ERR", e); continue
    rows = []
    for a in d.get("affected", []):
        name = a.get("package", {}).get("name", "?")
        if a.get("package", {}).get("ecosystem") != "PyPI": continue
        ev = [f"{k}={v}" for r in a.get("ranges", []) if r["type"] == "ECOSYSTEM" for e in r["events"] for k, v in e.items()]
        rows.append(f"{name}:{','.join(ev) or 'versions=' + str(len(a.get('versions', [])))}")
    print(i, "WITHDRAWN=" + d["withdrawn"][:10] if d.get("withdrawn") else "live", "|", " ; ".join(sorted(set(rows)))[:260], "|", ",".join(x for x in d.get("aliases", []) if x.startswith(("CVE", "PYSEC", "GHSA")))[:120])
