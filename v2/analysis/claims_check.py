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

import numpy as np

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

    # ---- added in the fourth review round (2026-10-20) ----
    D = d
    prof = open(os.path.join(D, "provider_profile.txt")).read()
    pr = {(m.group(1), m.group(2)): [float(m.group(i)) for i in range(3, 7)] for m in re.finditer(
        r"^(srv|cli)\s+(\S+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)$", prof, re.M)}
    mc = [pr[(e, g)][1] for e in ("srv", "cli") for g in ("x25519_mlkem512", "x25519_hqc1")]
    check("provider method construction per endpoint, millions of instructions (Section 11.5)", "3.20-3.22",
          f"{min(mc):.2f}-{max(mc):.2f}")
    extra = [pr[(e, "x25519_mlkem512")][0] - pr[(e, "X25519MLKEM768")][0] for e in ("srv", "cli")]
    check("extra instructions per endpoint, provider ML-KEM-512 vs native hybrid (Section 11.5)", "3.8-4.1",
          f"{min(extra):.1f}-{max(extra):.1f}")
    kem = [pr[(e, "x25519_mlkem512")][2] for e in ("srv", "cli")]
    check("liboqs ML-KEM-512 operations per endpoint (Section 11.5)", "0.15-0.17", f"{min(kem):.2f}-{max(kem):.2f}")
    rc = {r["group"]: float(r["median_ms"]) / float(r["rtt_ms"]) for r in rows("quic_retryctl_stats.csv")
          if r["cond"] == "retryctl_rtt50_retry"}  # from the unrounded median
    check("Retry control: ML-KEM-512, x25519, ML-KEM-768, hybrid RTTs (Section 11.6)", "2.07/2.07/3.10/3.11",
          "/".join(f"{rc[g]:.2f}" for g in ("MLKEM512", "x25519", "MLKEM768", "X25519MLKEM768")))
    ir = [l.split(",") for l in open(os.path.join(D, "mceliece_decaps_ir.txt")) if l[0].isdigit()]
    irr = {(b_, s_): (int(n), float(i)) for b_, s_, n, _, i in ir}
    ratio = [irr[("016", s_)][0] / irr[("016-O3", s_)][0] for s_ in ("mceliece348864", "mceliece8192128")]
    check("McEliece decapsulation instructions, -O1 / -O3 (Section 11.1)", "1.2-1.3", rng(ratio))
    ipc1 = [irr[("016", s_)][1] for s_ in ("mceliece348864", "mceliece8192128")]
    ipc3 = [irr[("016-O3", s_)][1] for s_ in ("mceliece348864", "mceliece8192128")]
    check("McEliece decapsulation instructions per cycle, -O1 and -O3 (Section 11.1)", "1.0-1.6 / 3.0-3.5",
          f"{rng(ipc1)} / {rng(ipc3)}")
    mem = {r["build"]: r for r in csv.DictReader(l for l in open(os.path.join(D, "mem_016_rerun.csv"))
                                                if not l.startswith("#")) if "McEliece" in r["scheme"]}
    check("mceliece348864 -O3 peak memory total/stack, kB (Table 15)", "994/457",
          f"{int(mem['016-O3']['peak_total_B']) / 1000:.0f}/{int(mem['016-O3']['peak_stack_B']) / 1000:.0f}")
    ex = text("revision_extras.txt")
    ci = re.findall(r"95% CI \[([-+][\d.]+), ([-+][\d.]+)\]", ex)
    check("QUIC loss: mean-difference 95% intervals, hybrid and HQC-1 (Section 11.6)", "-27..+10 / -24..+13",
          " / ".join(f"{float(a_):.0f}..{float(b_):+.0f}" for a_, b_ in ci))
    w = re.findall(r"width (\d+)\) p95=(\d+)", ex)
    check("inter-network connect-time IQR widths and p95, ms (Section 11.7)", "39/74/50 and 207/502/384",
          "/".join(x[0] for x in w) + " and " + "/".join(x[1] for x in w))
    kg = [float(x) for x in re.findall(r"Classic-McEliece-(?:348864|8192128): ([\d.]+)", ex)]
    check("McEliece key generation, largest per-run p95 at categories 1 and 5 (Section 11.1)", "113 ms / 0.80 s",
          f"{max(kg[0], kg[2]):.0f} ms / {max(kg[1], kg[3]) / 1000:.2f} s")
    bsi = re.search(r"BSI new development, ciphertext budget below 768 B\s*feasible=(\[[^\]]*\])", proc_b)
    check("ciphertext budget under BSI advice: feasible families (Table 25)", "[]", bsi.group(1))
    lib_sec = block(ms.split("######## ")[2], "[4] survivors only", "[5] survivors only")
    lib_cross = [float(x) for x in re.findall(r"math=indicators\s+vector:([\d.]+)", lib_sec)][0]
    w0 = np.array([0, 0.346, 0, 0.154, 0.192, 0.308]); w0[1] *= 0.75; share = w0[1] / w0.sum()
    check("static key, liboqs: ciphertext share after -25% vs crossover (Section 12.3)", "28.4/27.9",
          f"{100 * share:.1f}/{100 * lib_cross:.1f}")
    ct = open(os.path.join(D, "ct_summary.txt")).read()

    def sites(build, scheme):
        m = re.search(rf"^{re.escape(build)}\s+{re.escape(scheme)}\s+errors=\s*\d+ distinct_sites=\s*\d+\n((?:      .*\n)*)", ct, re.M)
        return {tuple(l.split()) for l in m.group(1).splitlines()}
    sub = all(sites("016-O3", f"Classic-McEliece-{k}") <= sites("016", f"Classic-McEliece-{k}")
              for k in ("348864", "460896", "8192128"))
    new = {x for k in ("128", "192", "256") for x in sites("015-O3", f"HQC-{k}") - sites("015", f"HQC-{k}")}
    avx = {x[1] for k in ("1", "3", "5") for x in sites("016-hqcavx2", f"HQC-{k}")}
    check("constant-time screen: McEliece -O3 sites within -O1's; HQC -O3 new sites; AVX2 HQC sites (Section 11.1)",
          "True; single_bit_mask; vect_generate_random_support1",
          f"{sub}; {';'.join(sorted({x[1] for x in new}))}; {';'.join(sorted(avx))}")

    print(f"\n{sum(RESULTS)} of {len(RESULTS)} checks pass")
    return 0 if all(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
