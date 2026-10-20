#!/usr/bin/env python3
"""Supplementary statistics quoted in the manuscript that no other script
prints.

    python3 -I revision_extras.py <data_dir>

1. QUIC under 1% loss: mean handshake time of the hybrid and of optimized
   HQC-1 against x25519, with 95% percentile-bootstrap intervals of the
   difference of means (independent resampling, 20,000 resamples, fixed seed).
2. Inter-network paths: spread of the per-trial TCP connection time (the
   client's connect() in the TLS runs), which includes queueing.
3. Classic McEliece key generation: largest per-run 95th percentile, per
   build and category.
"""
import csv
import glob
import os
import sys

import numpy as np

d = sys.argv[1]


def rows(path):
    return [r for r in csv.DictReader(l for l in open(path) if not l.startswith("#"))
            if r.get("group") != "group"]


print("== QUIC, 50 ms RTT and 1% loss: mean handshake time and difference from x25519")
q = [r for r in rows(os.path.join(d, "quic_main.csv")) if r["cond"] == "rtt50_loss1"]
cell = lambda g, i: np.array([float(r["hs_us"]) / 1000 for r in q if r["group"] == g and r["impl"] == i])
base = cell("x25519", "016")
rng = np.random.default_rng(20260615)
print(f"x25519 n={len(base)} mean={base.mean():.1f} ms")
for g, i, lab in (("X25519MLKEM768", "016", "hybrid"), ("hqc1", "016-hqcavx2", "optimized HQC-1")):
    x = cell(g, i)
    bm = base[rng.integers(0, len(base), (20000, len(base)))].mean(axis=1)
    xm = x[rng.integers(0, len(x), (20000, len(x)))].mean(axis=1)
    lo, hi = np.percentile(xm - bm, [2.5, 97.5])
    print(f"{lab}: n={len(x)} mean={x.mean():.1f} ms diff={x.mean() - base.mean():+.1f} ms "
          f"95% CI [{lo:+.1f}, {hi:+.1f}]")

print("\n== Inter-network paths: per-trial TCP connection time (ms), TLS runs")
for p in ("frankfurt", "iowa", "mumbai"):
    v = np.array([float(r["tcp_us"]) / 1000 for r in rows(os.path.join(d, "wan", f"tls_{p}.csv"))])
    q1, med, q3, p95 = np.percentile(v, [25, 50, 75, 95])
    print(f"{p}: n={len(v)} median={med:.1f} IQR={q1:.1f}-{q3:.1f} (width {q3 - q1:.0f}) p95={p95:.0f}")

print("\n== Classic McEliece key generation: largest per-run 95th percentile (ms)")
for pat, lab in (("cpu_016_r*.csv", "-O1"), ("cpu_016O3_r*.csv", "-O3")):
    for s in ("Classic-McEliece-348864", "Classic-McEliece-8192128"):
        v = [float(r["p95_us"]) / 1000 for f in sorted(glob.glob(os.path.join(d, pat)))
             for r in csv.DictReader(l for l in open(f) if not l.startswith("#"))
             if r["scheme"] == s and r["op"] == "keygen"]
        print(f"{lab} {s}: {max(v):.1f}")
