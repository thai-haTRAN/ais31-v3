"""Self-test of the public AIS 31 code on synthetic data. No input file needed.

Usage:  python examples/selftest.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import ais31_online as A  # noqa: E402
import ais31_v3 as T  # noqa: E402
from make_test_data import N_BITS, SEED  # noqa: E402


def check(name, ok):
    print("  %-52s %s" % (name, "ok" if ok else "FAILED"))
    return ok


def main():
    rng = np.random.default_rng(SEED)
    ideal = (rng.random(N_BITS) < 0.5).astype(np.int8)
    biased = (rng.random(N_BITS) < 0.53).astype(np.int8)
    markov = (np.cumsum(rng.random(N_BITS) >= 0.53) % 2).astype(np.int8)

    res = []
    ok, _ = T.run_tirn("ideal", ideal, quiet=True)
    res.append(check("T_irn passes ideal bits", ok))
    ok, v = T.run_tirn("biased", biased, quiet=True)
    res.append(check("T_irn fails biased bits, P(1) = 0.53", not ok))
    ok, v = T.run_tirn("markov", markov, quiet=True)
    res.append(check("T_irn fails Markov bits, P(repeat) = 0.53",
                     not ok and v["t3"] < T.PRED_MIN and v["t4"] < T.PRED_MIN))

    c, prob, tail = A.poker_pmf(1024, 0.5)
    res.append(check("poker pmf sums to 1", abs(prob.sum() + tail - 1) < 1e-12))
    mean, sd = A.poker_moments(1024, 0.5)
    m2 = (prob * c).sum()
    s2 = np.sqrt((prob * (c - m2) ** 2).sum())
    res.append(check("poker moments agree with the pmf",
                     abs(mean - m2) < 1e-9 and abs(sd - s2) < 1e-9))

    print("  ---- %s" % ("all checks passed" if all(res) else "SOME CHECKS FAILED"))
    sys.exit(0 if all(res) else 1)


if __name__ == "__main__":
    main()
