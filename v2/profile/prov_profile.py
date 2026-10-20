#!/usr/bin/env python3
"""Per-handshake instruction counts of the TLS endpoints (callgrind), native
X25519MLKEM768 against the oqs-provider hybrids x25519_mlkem512 and
x25519_hqc1 (optimized HQC), with oqs-provider loaded on both sides in every
cell. Each cell was profiled for 10 and 40 handshakes; the difference over 30
removes start-up. Instruction counts do not depend on the clock.

    python3 -I prov_profile.py <dir with the *.cg files from cg.sh, cg_hqc.sh>
"""
import os
import re
import subprocess
import sys


def incl(path):
    out = subprocess.run(["callgrind_annotate", "--inclusive=yes", "--threshold=100", path],
                         capture_output=True, text=True, check=True).stdout
    d = {}
    for line in out.splitlines():
        m = re.match(r"\s*([\d,]+) \([^)]*\)\s+(\S.*)", line)
        if m:
            d[m.group(2).strip().split(" [")[0].split(":")[-1]] = int(m.group(1).replace(",", ""))
    return d


def per_hs(d, side, group):
    a, b = incl(os.path.join(d, f"{side}_{group}_40.cg")), incl(os.path.join(d, f"{side}_{group}_10.cg"))
    return {k: (a.get(k, 0) - b.get(k, 0)) / 30 for k in a}


def kem_ops(p):
    pat = re.compile(r"^(OQS_KEM_(ml_kem_512|hqc_1)_(keypair|encaps|decaps)|ml_kem_(gen|encapsulate|decapsulate))$")
    return sum(v for k, v in p.items() if pat.match(k))


d = sys.argv[1]
print("per handshake, millions of instructions")
print(f"{'side':6s} {'group':16s} {'total':>7s} {'method construction':>20s} {'KEM operations':>15s} {'X25519 pub-from-priv':>21s}")
for side in ("srv", "cli"):
    for g in ("X25519MLKEM768", "x25519_mlkem512", "x25519_hqc1"):
        p = per_hs(d, side, g)
        print(f"{side:6s} {g:16s} {p['PROGRAM TOTALS'] / 1e6:7.2f} {p.get('ossl_method_construct', 0) / 1e6:20.2f} "
              f"{kem_ops(p) / 1e6:15.2f} {p.get('ossl_x25519_public_from_private', 0) / 1e6:21.2f}")
