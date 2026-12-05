"""Model of the AIS 31 GUI: loading, running and drawing, without Tk.

Nothing here imports tkinter or matplotlib.pyplot, so every function also runs
without a display (examples/gui_check.py uses this).
"""
import hashlib
import os
import time

import numpy as np

import ais31_online as O
import ais31_v3 as T

# Scenario I of AIS 31 v3.0 sec. 5.5.2, with the meaning of each parameter
SCHEME_FIELDS = [
    ("N", "basic tests per suite", int),
    ("k", "ER1b: consecutive values above xb", int),
    ("beta", "ER2: smoothing factor", float),
    ("t", "ER2: binary digits kept", int),
    ("xa", "ER1a: limit of one value", float),
    ("xb", "ER1b: limit of k values", float),
    ("u", "ER2: lower limit", float),
    ("v", "ER2: upper limit", float),
    ("xt", "ER3: limit over the suite", float),
]


def load_bits(path, fmt="msb", w=8):
    """0/1 array from a file. fmt: 'msb' or 'lsb' bytes, 'w' one sample of w bits per byte."""
    raw = np.fromfile(path, dtype=np.uint8)
    if fmt == "w" and w < 8:
        sh = np.arange(w - 1, -1, -1)
        return ((raw[:, None] >> sh) & 1).astype(np.int8).ravel()
    return np.unpackbits(raw, bitorder="little" if fmt == "lsb" else "big").astype(np.int8)


def run_tirn(bits):
    if bits.size < T.SUITE_BITS:
        return {"skipped": "T_irn needs %d bits, the file has %d" % (T.SUITE_BITS, bits.size)}
    ok, v = T.run_tirn("", bits, quiet=True)
    rows = [("T1 monobit", v["t1"], "%d..%d" % (T.T1_LO, T.T1_HI), T.T1_LO <= v["t1"] <= T.T1_HI),
            ("T2 poker", v["t2"], "%.2f < t < %.1f" % (T.T2_LO, T.T2_HI), T.T2_LO < v["t2"] < T.T2_HI),
            ("T3 MultiMMC", v["t3"], ">= %.2f" % T.PRED_MIN, v["t3"] >= T.PRED_MIN),
            ("T4 LZ78Y", v["t4"], ">= %.2f" % T.PRED_MIN, v["t4"] >= T.PRED_MIN)]
    return {"pass": bool(ok), "rows": [(n, float(x), r, bool(p)) for n, x, r, p in rows]}


def poker_values(bits, m):
    """Poker test value C of every basic test of m bits."""
    nb = bits.size // m
    b = bits[:nb * m].astype(np.int64).reshape(nb, m // 4, 4)
    w = 8 * b[..., 0] + 4 * b[..., 1] + 2 * b[..., 2] + b[..., 3]
    f = np.apply_along_axis(np.bincount, 1, w, minlength=16)
    n = m // 4
    return 16.0 / n * (f * f).sum(axis=1) - n


def smoothed(c, S):
    """History value h of rule ER2 along the values c, restarted at 15 like a new suite."""
    h, out = 15.0, np.empty(c.size)
    for i, x in enumerate(c):
        h = float(O._round((1 - S["beta"]) * h + S["beta"] * x, S["t"], "half_even"))
        out[i] = h
    return out


_PMF = {}


def poker_pmf_cached(m, p):
    key = (m, round(p, 4))
    if key not in _PMF:
        _PMF[key] = O.poker_pmf(m, key[1])
    return _PMF[key]


def run_online(bits, S, exact=True, log=print):
    al, suites, tests = O.run_scheme(bits, S)
    c = poker_values(bits, S["m"])
    res = {"alarms": al, "suites": suites, "tests": tests, "scheme": dict(S),
           "c": c, "h": smoothed(c[:S["N"]], S)}
    if exact:
        p1 = float(bits.mean())
        for key, p in (("p_alarm_measured", p1), ("p_alarm_ideal", 0.5)):
            log("exact alarm probability for P(1) = %.4f ..." % p)
            cc, pr, tail = poker_pmf_cached(S["m"], p)
            res[key] = O.suite_alarm(cc, pr, tail, S["N"], S["k"], S["beta"], S["t"],
                                     S["xa"], S["xb"], S["u"], S["v"])
        res["pmf"] = poker_pmf_cached(S["m"], p1)
    return res


def run(path, fmt="msb", w=8, S=None, exact=True, log=print):
    S = dict(O.SCENARIO_I, **(S or {}))
    t0 = time.perf_counter()
    bits = load_bits(path, fmt, w)
    with open(path, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    res = {"meta": {"file": os.path.basename(path), "sha256": sha, "bits": int(bits.size),
                    "p1": float(bits.mean()), "format": fmt if fmt != "w" else "%d-bit samples" % w}}
    log("T_irn ...")
    res["tirn"] = run_tirn(bits)
    log("online scheme ...")
    res["online"] = run_online(bits, S, exact, log)
    res["seconds"] = time.perf_counter() - t0
    return res, bits


def summary(res):
    """Rows (part, item, value, rule, verdict) for the summary table."""
    rows = []
    t = res["tirn"]
    if "skipped" in t:
        rows.append(("T_irn", "", "", t["skipped"], "not run"))
    else:
        for n, x, r, p in t["rows"]:
            rows.append(("T_irn", n, "%d" % x if n.startswith("T1") else "%.4f" % x if n.startswith("T2") else "%.5f" % x,
                         r, "Pass" if p else "Fail"))
    o = res["online"]
    for k, v in o["alarms"].items():
        rows.append(("Online", "AIS 31 " + k, "%d" % v, "%d suites, %d basic tests" % (o["suites"], o["tests"]),
                     "Pass" if v == 0 else "Alarm"))
    if "p_alarm_measured" in o:
        rows.append(("Online", "P(alarm by ER1, ER2) per suite", "%.3g" % o["p_alarm_measured"],
                     "iid source, P(1) = %.4f" % res["meta"]["p1"], ""))
        rows.append(("Online", "P(alarm by ER1, ER2) per suite", "%.3g" % o["p_alarm_ideal"],
                     "ideal source, P(1) = 0.5", ""))
    return rows


def report_md(res):
    m = res["meta"]
    out = ["# AIS 31 v3.0 report", "",
           "| | |", "| --- | --- |",
           "| file | %s |" % m["file"], "| sha256 | %s |" % m["sha256"],
           "| bits | %d |" % m["bits"], "| format | %s |" % m["format"],
           "| P(1) | %.6f |" % m["p1"], "",
           "| Part | Item | Value | Rule | Verdict |", "| --- | --- | --- | --- | --- |"]
    out += ["| %s | %s | %s | %s | %s |" % r for r in summary(res)]
    S = res["online"]["scheme"]
    out += ["", "Online scheme parameters: " + ", ".join("%s = %s" % (k, S[k]) for k in ["m"] + [f[0] for f in SCHEME_FIELDS]),
            "", "Passing these tests is a sanity check, not evidence of entropy (AIS 31 par. 889, 906)."]
    return "\n".join(out) + "\n"


def ve(fig, res, n_show=2000):
    """Four panels: T_irn against its rules, poker values, history h, histogram of C."""
    fig.clear()
    ax = fig.subplots(2, 2)
    if not res:
        for a in ax.ravel():
            a.set_axis_off()
        ax[0, 0].text(0, 0.5, "Open a file and press Run (F5).", fontsize=12)
        return
    # (1) T_irn: position of each value inside its pass interval
    a = ax[0, 0]
    t = res["tirn"]
    if "skipped" in t:
        a.text(0.5, 0.5, t["skipped"], ha="center", va="center", wrap=True)
        a.set_axis_off()
    else:
        lim = {"T1": (T.T1_LO, T.T1_HI), "T2": (T.T2_LO, T.T2_HI), "T3": (T.PRED_MIN, 1.0), "T4": (T.PRED_MIN, 1.0)}
        names, pos, ok = [], [], []
        for n, x, r, p in t["rows"]:
            lo, hi = lim[n[:2]]
            names.append(n)
            pos.append(np.clip((x - lo) / (hi - lo), -0.5, 1.5))
            ok.append(p)
        y = np.arange(len(names))[::-1]
        a.axvspan(0, 1, color="0.9", zorder=0, label="pass region")
        a.barh(y, pos, color=["0.3" if k else "#b00020" for k in ok], height=0.5)
        a.set_yticks(y)
        a.set_yticklabels(names)
        a.set_xlim(-0.5, 1.5)
        a.set_xticks([0, 1])
        a.set_xticklabels(["lower limit", "upper limit"])
        a.set_title("T_irn: value inside its pass region")
    # (2) poker values of the basic tests
    o, S = res["online"], res["online"]["scheme"]
    c = o["c"][:n_show]
    a = ax[0, 1]
    a.plot(np.arange(c.size), c, ".", ms=2, color="0.3")
    a.axhline(S["xa"], color="#b00020", lw=1, label="xa (ER1a)")
    a.axhline(S["xb"], color="#b00020", lw=1, ls="--", label="xb (ER1b)")
    a.set_xlabel("basic test")
    a.set_ylabel("poker value C")
    a.set_title("Poker values of the first %d basic tests" % c.size)
    a.legend(loc="best", fontsize="small")
    # (3) smoothed history of rule ER2
    a = ax[1, 0]
    h = o["h"]
    a.plot(np.arange(h.size), h, color="0.3", lw=1)
    a.axhspan(S["u"], S["v"], color="0.9", zorder=0, label="[u, v]")
    a.set_xlabel("basic test in the first suite")
    a.set_ylabel("history value h")
    a.set_title("Rule ER2")
    a.legend(loc="best", fontsize="small")
    # (4) histogram of C against the exact pmf for the measured P(1)
    a = ax[1, 1]
    allc = o["c"]
    hi = max(60.0, np.percentile(allc, 99.5))
    bins = np.arange(0, hi + 2, 2)
    a.hist(allc, bins=bins, density=True, color="0.75", label="data")
    if "pmf" in o:
        cc, pr, _ = o["pmf"]
        dens = np.bincount(np.clip(np.digitize(cc, bins) - 1, 0, bins.size - 2), weights=pr,
                           minlength=bins.size - 1) / 2.0
        a.step(bins[:-1], dens, where="post", color="k", lw=1, label="exact, iid with P(1)")
    a.axvline(S["xa"], color="#b00020", lw=1)
    a.set_xlabel("poker value C")
    a.set_ylabel("density")
    a.set_title("Distribution of C")
    a.legend(loc="best", fontsize="small")
    fig.tight_layout()
