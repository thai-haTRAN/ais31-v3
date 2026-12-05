# AIS 31 v3.0 part of the unified TRNG test suite

This repository holds the AIS 31 part of the unified test suite described in

> T.-H. Tran and K.-H. Pham, "Unifying the NIST SP 800-22, SP 800-90B, and BSI AIS 31
> Test Suites: Practical Considerations for the Original Tools," submitted to
> *Vietnam Journal of Computer Science*.

The full suite, which also covers NIST SP 800-22 and SP 800-90B, is available from the
authors on request.

## Contents

| File | Purpose |
|---|---|
| `ais31_v3.py` | Black-box test suite $T_{\mathrm{irn}}$ of AIS 31 v3.0: T1 monobit, T2 poker, T3 MultiMMC, T4 LZ78Y |
| `ais31_online.py` | Exact failure probabilities of the online test scheme of AIS 31 v3.0, Sec. 5.5 |
| `ais31_gui.py`, `ais31_view.py` | Graphical interface: T_irn, the online scheme with editable parameters, plots and report |
| `examples/gui_check.py` | Headless check of the interface model |
| `examples/reproduce_paper.py` | Reproduces every AIS 31 number of the paper from `data/` |
| `data/` | NIST sample files and the FPGA raw bits used in the paper |
| `examples/compare_bsi_java.py` | Compares T1 and T2 with the Java test suite of BSI (needs Java and the BSI download) |
| `examples/make_test_data.py` | Synthetic ideal, biased and Markov test files |
| `examples/selftest.py` | Self-test on synthetic data, no input file needed |

## Requirements

Python 3.10 or later, NumPy and SciPy:

```
pip install -r requirements.txt
```

## Graphical interface

```
python ais31_gui.py [FILE]
```

Open a file, choose its format (bytes MSB or LSB first, or one W-bit sample per byte), and
press Run (F5). The Summary tab lists T1 to T4 of $T_{\mathrm{irn}}$ with their rules, the alarms
of rules ER1a, ER1b, ER2 and ER3 of the online scheme, and the exact probability of an alarm
by ER1 or ER2 per suite for an iid source with the measured P(1) and for an ideal source. The
Plots tab shows each $T_{\mathrm{irn}}$ value inside its pass region, the poker values of the
basic tests against `xa` and `xb`, the history value of rule ER2 against `[u, v]`, and the
distribution of the poker values against the exact one. The parameters of the online scheme
start at Scenario I and can be changed; Recompute online (F6) reruns only the online part on
the loaded bits. Reports (Markdown) and plots (PNG) can be saved. The interface needs Tk,
which ships with the python.org installers for Windows and macOS. `examples/gui_check.py`
checks the model behind it without a display.

## Reproducing the paper

The folder `data/` holds the files behind every AIS 31 number in the paper:

| File | Source | Bits per sample |
|---|---|---|
| `truerand_4bit.bin`, `truerand_8bit.bin`, `biased-random-bytes.bin`, `normal.bin` | `bin/` of the NIST SP 800-90B package, commit 68ed165 (<https://github.com/usnistgov/SP800-90B_EntropyAssessment>) | 4 or 8 |
| `fpga_ro_arty_a7.bin` | 2,160,000 raw bits of a ring-oscillator TRNG on an Arty A7 board, packed most significant bit first | 8 |

```
python examples/reproduce_paper.py      # 3 to 5 min, ends with "all numbers agree with the paper"
```

The script checks the SHA-256 of each file, runs $T_{\mathrm{irn}}$ on all five files
(Table 5 and Sec. 5.2), and runs the AIS 31 online scheme of Sec. 5.5.2 on the FPGA file,
which raises an ER1a alarm in all 1086 basic tests. It also repeats the checks of Sec. 4.1: the exact poker
distribution, and the exact alarm probabilities of Scenario I against Table 12 of AIS 31. Single files can be run directly:

```
python ais31_v3.py data/truerand_4bit.bin -w 4
python ais31_v3.py data/fpga_ro_arty_a7.bin
```

The three NIST files with one bit per sample hold only $10^6$ bits, fewer than the
2,040,000 bits that $T_{\mathrm{irn}}$ needs, and are therefore not included. The NIST files are redistributed unchanged.

### Comparison with the BSI Java code

BSI distributes a Java test suite for the earlier version of AIS 31, whose monobit and poker
tests are T1 and T2 of $T_{\mathrm{irn}}$. The BSI code is not redistributed here. Download
`AIS_31_testsuit.zip` from BSI (a copy is kept at
<https://github.com/mjosaarinen/ais31-testsuite-v1.0>), unpack `Evaluator.java`, and run

```
python examples/compare_bsi_java.py PATH/TO/Evaluator.java
```

The script copies `test1()` and `test2()` from that file without change and runs them on all
1508 blocks of 20,000 bits in `data/`. The T1 counts and all verdicts are identical, and the T2
values agree to within 7.3e-12.

## Synthetic data

`examples/selftest.py` checks the code on synthetic data with a fixed seed, and
`examples/make_test_data.py` writes the same data to `synthetic/`:

```
python examples/selftest.py                  # about 1.5 min, prints "all checks passed"
python examples/make_test_data.py            # synthetic/ideal.bin, biased.bin, markov.bin
python ais31_v3.py synthetic/ideal.bin       # T_irn PASSED
python ais31_v3.py synthetic/biased.bin      # T1 fails, P(1) = 0.53
python ais31_v3.py synthetic/markov.bin      # T2, T3 and T4 fail, P(repeat) = 0.53
```

## Usage

Run $T_{\mathrm{irn}}$ on a binary file of at least 2,040,000 bits:

```
python ais31_v3.py yourfile.bin        # bytes, most significant bit first
python ais31_v3.py yourfile.bin --lsb  # bytes, least significant bit first
```

Exact distribution and moments of the poker test value for $m$ bits with $P(1)=p$:

```python
import ais31_online as A
c, prob, tail = A.poker_pmf(1024, 0.5)   # values, probabilities, P(C > max)
mean, sd = A.poker_moments(1024, 0.5)
```

`run_scheme()` runs the online scheme on a bit array and counts the alarms of each rule.
`suite_alarm()` returns the probability of a noise alarm by rules ER1a, ER1b, or ER2
within one online test suite; `er3_alarm()` estimates rule ER3 by simulation.

## Reference

BSI, *AIS 20/31: A proposal for: Functionality classes for random number generators*,
Version 3.0, 2024.

## License

MIT, see `LICENSE`.
