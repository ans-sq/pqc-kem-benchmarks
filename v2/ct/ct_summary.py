"""Summarize valgrind constant-time runs: distinct suspected secret-dependent
sites (error kind, innermost function) per build and scheme."""
import glob, os, sys, collections
import xml.etree.ElementTree as ET
d = sys.argv[1]
res = {}
for f in sorted(glob.glob(os.path.join(d, "xml", "*.xml"))):
    b, k = os.path.basename(f)[:-4].split("__")
    try:
        root = ET.parse(f).getroot()
    except ET.ParseError:
        print("unfinished", f); continue
    sites = collections.Counter()
    for e in root.findall("error"):
        kind = e.findtext("kind")
        fr = [x.findtext("fn") or "?" for x in e.find("stack").findall("frame")]
        site = next((x for x in fr if x and not x.startswith(("__", "_dl", "memcpy", "memcmp", "memset"))), fr[0])
        sites[(kind, site)] += int(e.findtext("count") or 1) if e.find("count") is not None else 1
    ok = "PASSED" in open(os.path.join(d, "log", f"{b}_{k}.out")).read() or "succeeded" in open(os.path.join(d, "log", f"{b}_{k}.out")).read().lower()
    res[(b, k)] = sites
    print(f"{b:12s} {k:26s} errors={sum(len([1]) for _ in root.findall('error')):4d} distinct_sites={len(sites):3d}")
    for (kind, site), n in sorted(sites.items()):
        print(f"      {kind:22s} {site}")
