#!/usr/bin/env python3
"""Check the manuscript's headline numbers against the analysis outputs.

    python3 -I claims_check.py <data_dir>

Each check recomputes a number quoted in the abstract, the introduction,
the novelty table, the framework, or the conclusion from the files that
analyze_all.sh writes to <data_dir>/analysis, rounds it as the manuscript
does, and compares it with the quoted value. Prints one line per check and
exits non-zero if any check fails.
"""
import csv
import os
import re
import sys

A = None
RESULTS = []


def text(name):
    return open(os.path.join(A, name)).read()


def rows(name):
    return list(csv.DictReader(l for l in open(os.path.join(A, name)) if not l.startswith("#") and l.strip()))


def floats(pattern, s, group=1):
    return [float(m.group(group)) for m in re.finditer(pattern, s)]


def check(claim, quoted, value):
    ok = quoted == value
    RESULTS.append(ok)
    print(f"{'ok  ' if ok else 'FAIL'} {claim}: quoted {quoted}, outputs give {value}")


def rng(v, nd=1):
    return f"{min(v):.{nd}f}-{max(v):.{nd}f}"


def block(s, start, end=None):
    i = s.index(start)
    j = s.index(end, i + len(start)) if end and end in s[i + len(start):] else len(s)
    return s[i:j]


def main(d):
    global A
    A = os.path.join(d, "analysis")
    cpu = text("cpu.txt")
    dec = block(cpu, "== HQC decomposition", "== Classic McEliece")
    check("HQC -O0 factor on Intel (abstract, Table 14)", "4.4-4.6", rng(floats(r"-O0 x\s*([\d.]+)", dec)))
    check("optimized-implementation factor (Section 11.1)", "41-95", rng(floats(r"SIMD x\s*([\d.]+)", dec), 0))
    tot = [float(m.group(1)) / float(m.group(2)) for m in
           re.finditer(r"0\.15\(-O0\)\s+([\d.]+) \|.*?AVX2\s+([\d.]+) \|\|", dec)]
    check("total HQC gap, one harness (Section 11.1)", "196-369", rng(tot, 0))
    mce = block(cpu, "== Classic McEliece", "== Ratios")
    check("McEliece -O1 decapsulation factor on Intel (novelty table)", "2.3-4.7",
          rng(floats(r"decaps -O1\s+[\d.]+\s+-O3\s+[\d.]+\s+x\s*([\d.]+)", mce)))
    rat = block(cpu, "== Ratios", "== Stability")
    check("optimized HQC-1 online cost vs ML-KEM-512 (novelty table)", "7.1",
          f"{floats(r'HQC-1 AVX2\s+keygen x\s*[\d.]+ encaps x\s*[\d.]+ decaps x\s*[\d.]+ online x\s*([\d.]+)', rat)[0]:.1f}")
    st = re.search(r"largest spread: build factors ([\d.]+)%, cross-family online ratios ([\d.]+)%", cpu)
    check("between-repetition spread of build factors (Section 11.1)", "0.8", st.group(1))
    check("between-repetition spread of cross-family ratios (Section 11.1)", "7.7", st.group(2))

    xp = text("xplat.txt")
    o0 = floats(r"HQC -O0 factor \(0\.15 ref, all ops/cats\): ([\d.]+)-([\d.]+)", xp) + \
        floats(r"HQC -O0 factor \(0\.15 ref, all ops/cats\): ([\d.]+)-([\d.]+)", xp, 2)
    check("HQC -O0 factor across Intel, AMD, Arm (abstract)", "2.6-4.6", rng(o0))
    row = [l for l in text("xplat_table.tex").splitlines() if l.startswith("McEliece decaps")][0]
    check("McEliece -O1 decapsulation factor on AMD (abstract: 'barely'; Table 16)", "1.1-1.2",
          row.split("&")[2].strip().replace("--", "-"))

    eq = text("equiv_robustness.csv")
    m = re.search(r"# comparisons: (\d+); equivalence decisions changed by visit resampling: (\d+)", eq)
    check("equivalence comparisons and decisions changed by visit resampling (Section 10.6)", "116/0",
          f"{m.group(1)}/{m.group(2)}")
    check("median lag-1 autocorrelation (Section 10.6)", "-0.05",
          f"{float(re.search(r'median ([-+][\d.]+)', eq).group(1)):.2f}")
    b = floats(r"largest \|90% bound\| \(either bootstrap\) ([\d.]+) ms", eq)
    check("largest ML-KEM 90% bound, single certificate / chains (Section 10.6, conclusion)", "0.39/0.57",
          f"{b[0]:.2f}/{b[1]:.2f}")
    check("optimized HQC non-equivalent only below this margin (Section 10.6)", "1.98",
          f"{floats(r'single certificate: smallest lower 90% bound ([\d.]+) ms', eq)[0]:.2f}")

    pv = {(r["cond"], r["impl"], r["group"]): float(r["diff_ms"]) for r in rows("tls_provider.csv") if r["diff_ms"]}
    check("provider ML-KEM-512 minus native x25519, 10/50 ms RTT (Table 21)", "+2.35/+2.40",
          f"{pv[('prov_rtt10', '016', 'x25519_mlkem512')]:+.2f}/{pv[('prov_rtt50', '016', 'x25519_mlkem512')]:+.2f}")
    hq = [pv[(c, "016-hqcavx2", "x25519_hqc1")] - pv[(c, "016", "x25519_mlkem512")] for c in ("prov_rtt10", "prov_rtt50")]
    check("optimized HQC-1 minus ML-KEM-512 on the same provider path (abstract, novelty table)", "+0.08 to +0.11",
          f"{min(hq):+.2f} to {max(hq):+.2f}")
    pa = floats(r"TLS prov_rtt50 provider ML-KEM-512 vs x25519\s+\+([\d.]+) ms", xp)
    check("provider-path cost on AMD and Arm servers (novelty table)", "1.05-1.24", rng(pa[1:], 2))

    tr = {(r["cond"], r["set"]): float(r["median_rtts"]) for r in rows("transport_latency_stats.csv")}
    check("ephemeral McEliece-348864 on loopback, RTTs (novelty table)", "6.0-6.1",
          rng([tr[(c, "mceliece348864")] for c in ("rtt10", "rtt50", "rtt100")]))
    wan = [float(r["median_rtts"]) for p in ("frankfurt", "iowa", "mumbai")
           for r in rows(f"wan_transport_{p}.csv") if r["set"] == "mceliece348864"]
    check("ephemeral McEliece-348864 over the Internet, RTTs (novelty table)", "6.7-7.6", rng(wan))

    mv = text("mcdm_v2.txt")
    best = block(mv, "######## CPU inputs: best available code", "######## CPU inputs: liboqs")
    libo = block(mv, "######## CPU inputs: liboqs")
    proc_b, proc_l = block(best, "[9] Constraint-first"), block(libo, "[9] Constraint-first")
    sk = re.search(r"Static key, no binding budget.*?\[indicator encodings\] vector\s+\{'ML-KEM': ([\d.]+), 'McEliece': ([\d.]+)\}",
                   proc_b, re.S)
    check("static key on the survivors, ML-KEM vs McEliece (Table 26)", "0.387/0.613",
          f"{float(sk.group(1)):.3f}/{float(sk.group(2)):.3f}")
    lead = [int(re.search(r"Static key, no binding budget.*?'McEliece': (\d+)", p, re.S).group(1)) for p in (proc_b, proc_l)]
    # 24 variants per implementation choice = 3 maturity x 2 confidence encodings x 4 normalizations;
    # the three maturity encodings coincide on the two survivors (5 vs 2)
    check("static key: McEliece leads in distinct variants (Table 26)", "10 of 16", f"{sum(lead) // 3} of 16")
    for lab, key in (("global index", "Global (no constraint)"), ("constrained device", "Constrained device")):
        n = [int(re.search(re.escape(key) + r".*?\{'ML-KEM': (\d+)\}", p, re.S).group(1)) for p in (proc_b, proc_l)]
        check(f"{lab}: ML-KEM leads in distinct variants (Table 26)", "16 of 16", f"{sum(n) // 3} of 16")
    dg = [float(x) for p in (proc_b, proc_l) for x in
          re.findall(r"Global \(no constraint\).*?Dirichlet leader share=\{'ML-KEM': ([\d.]+)", p, re.S)]
    check("global and constrained device: ML-KEM share of sampled weights (Table 26)", "84-87",
          f"{100 * min(dg):.0f}-{100 * max(dg):.0f}")
    ds = [float(x) for p in (proc_b, proc_l) for x in
          re.findall(r"Static key, no binding budget.*?Dirichlet leader share=\{'ML-KEM': ([\d.]+)", p, re.S)]
    check("static key: ML-KEM share of sampled weights (Table 26)", "63-70", f"{100 * min(ds):.0f}-{100 * max(ds):.0f}")
    four = re.search(r"-- vector.*?Static-key: ML-KEM=([\d.]+)\(1\).*?McEliece=([\d.]+)\(3\)", best, re.S)
    check("static key over all four families (Section 12.3, Table A.1)", "0.871/0.716", f"{four.group(1)}/{four.group(2)}")
    crit = [len(re.findall(r"ML-KEM=[\d.]+\(1\)", block(p, "[4c] CRITIC", "[5] Rank"))) for p in (best, libo)]
    check("CRITIC weights: ML-KEM first (Appendix A)", "36+36 of 72", f"{crit[0]}+{crit[1]} of 72")
    once = [len(re.findall(r"only online .*McEliece=[\d.]+\(1\)", block(p, "[4b] Correlated", "[4c] CRITIC"))) for p in (best, libo)]
    check("only online cost kept: McEliece first, best/liboqs (Appendix A)", "5/4", f"{once[0]}/{once[1]}")
    dir4 = [float(x) for p in (best, libo) for x in re.findall(r"ML-KEM=([\d.]+)%  NTRU=0\.0%  HQC=0\.0%", block(p, "[7] 20,000", "[8] Pareto"))]
    check("four families: ML-KEM share of sampled weights (Appendix A)", "97.2-99.4", rng(dir4))

    ms = text("mcdm_static.txt")
    cr = []
    for part in ms.split("######## ")[1:]:
        sec = block(part, "[4] survivors only", "[5] survivors only")
        for line in sec.splitlines():
            if "math=indicators" in line:
                cr += [float(x) for x in re.findall(r":([\d.]+)", line)]
    check("static-key crossover on the survivors, evidence-based (abstract-level claim 25-52%)", "25-52",
          f"{100 * min(cr):.0f}-{100 * max(cr):.0f}")
    ce = []
    for part in ms.split("######## ")[1:]:
        sec = block(part, "[4] survivors only", "[5] survivors only")
        for line in sec.splitlines():
            if "math=expert" in line:
                # min-max is reported separately (McEliece leads even at zero weight)
                ce += [float(x) for x in re.findall(r"(?<![a-z])(?:vector|max|log-vector):([\d.]+)", line)]
    check("static-key crossover on the survivors, expert confidence score (Section 12.4)", "18-39",
          f"{100 * min(ce):.0f}-{100 * max(ce):.0f}")

    print(f"\n{sum(RESULTS)} of {len(RESULTS)} checks pass")
    return 0 if all(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
