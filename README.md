# AIS 31 v3.0 part of the unified TRNG test suite

This repository holds the AIS 31 part of the unified test suite described in

> T.-H. Tran and K.-H. Pham, "A Unified Randomness Test Suite for AIS 31, NIST SP 800-22,
> and SP 800-90B Verified Bit-Exactly Against the Reference Code," submitted to
> *Vietnam Journal of Computer Science*.

The full suite, which also covers NIST SP 800-22 and SP 800-90B, is available from the
authors on request.

## Contents

| File | Purpose |
|---|---|
| `ais31_v3.py` | Black-box test suite $T_{\mathrm{irn}}$ of AIS 31 v3.0: T1 monobit, T2 poker, T3 MultiMMC, T4 LZ78Y |
| `ais31_online.py` | Exact failure probabilities of the online test scheme of AIS 31 v3.0, Sec. 5.5 |
| `examples/reproduce_paper.py` | Reproduces every AIS 31 number of the paper from `data/` |
| `data/` | NIST sample files and the FPGA raw bits used in the paper |
| `examples/make_test_data.py` | Synthetic ideal, biased and Markov test files |
| `examples/selftest.py` | Self-test on synthetic data, no input file needed |

## Requirements

Python 3.10 or later, NumPy and SciPy:

```
pip install -r requirements.txt
```

## Reproducing the paper

The folder `data/` holds the files behind every AIS 31 number in the paper:

| File | Source | Bits per sample |
|---|---|---|
| `truerand_4bit.bin`, `truerand_8bit.bin`, `biased-random-bytes.bin`, `normal.bin` | `bin/` of the NIST SP 800-90B package, commit 68ed165 (<https://github.com/usnistgov/SP800-90B_EntropyAssessment>) | 4 or 8 |
| `fpga_ro_arty_a7.bin` | 2,160,000 raw bits of a ring-oscillator TRNG on an Arty A7 board, packed most significant bit first | 8 |

```
python examples/reproduce_paper.py      # about 2 min, ends with "all numbers agree with the paper"
```

The script checks the SHA-256 of each file, runs $T_{\mathrm{irn}}$ on all five files
(Table 5 and Sec. 5.2), and runs the AIS 31 online scheme of Sec. 5.5.2 on the FPGA file,
which raises an ER1a alarm in all 1086 basic tests. Single files can be run directly:

```
python ais31_v3.py data/truerand_4bit.bin -w 4
python ais31_v3.py data/fpga_ro_arty_a7.bin
```

The three NIST files with one bit per sample hold only $10^6$ bits, fewer than the
2,040,000 bits that $T_{\mathrm{irn}}$ needs, and are therefore not included. The NIST files are redistributed unchanged.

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
