"""Headless check of the GUI model (ais31_view.py), no display needed.

    python examples/gui_check.py [OUT_DIR]

1. ais31_view.py imports neither tkinter nor matplotlib.pyplot.
2. On the FPGA file of the paper, the summary shows T1 = 10008 (pass), T2 to T4
   fail, and an ER1a alarm in all 1086 basic tests; the plots are written to OUT_DIR.
3. Changing a scheme parameter (xa = 6000) removes the ER1a alarms.
"""
import os
import re
import sys

import matplotlib
matplotlib.use("Agg")
from matplotlib.figure import Figure  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import ais31_online as O  # noqa: E402
import ais31_view as V  # noqa: E402


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    src = open(os.path.join(HERE, "..", "ais31_view.py"), encoding="utf-8").read()
    ok = not re.search(r"^\s*(import|from)\s+(tkinter|matplotlib\.pyplot)", src, re.M)
    print("no tkinter / pyplot in ais31_view.py:", "ok" if ok else "FAILED")
    path = os.path.join(HERE, "..", "data", "fpga_ro_arty_a7.bin")
    res, bits = V.run(path, exact=False, log=lambda s: None)
    rows = {r[1]: r for r in V.summary(res)}
    good = (rows["T1 monobit"][2] == "10008" and rows["T1 monobit"][4] == "Pass"
            and all(rows[k][4] == "Fail" for k in ("T2 poker", "T3 MultiMMC", "T4 LZ78Y"))
            and rows["AIS 31 ER1a"][2] == "1086")
    print("FPGA file, summary as in the paper:", "ok" if good else "FAILED")
    ok &= good
    fig = Figure(figsize=(12.0, 7.0), dpi=100)
    V.ve(fig, res)
    fig.savefig(os.path.join(out, "gui_check_fpga.png"))
    S = dict(O.SCENARIO_I, xa=6000.0)
    res["online"] = V.run_online(bits, S, exact=False, log=lambda s: None)
    good = res["online"]["alarms"]["ER1a"] == 0
    print("xa = 6000 removes the ER1a alarms:", "ok" if good else "FAILED",
          res["online"]["alarms"])
    ok &= good
    open(os.path.join(out, "gui_check_fpga.md"), "w").write(V.report_md(res))
    print("---- %s" % ("all checks passed" if ok else "SOME CHECKS FAILED"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
