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

## Requirements

Python 3.10 or later, NumPy and SciPy:

```
pip install -r requirements.txt
```

## Usage

Run $T_{\mathrm{irn}}$ on a binary file of at least 2,040,000 bits:

```
python ais31_v3.py data.bin            # bytes, most significant bit first
python ais31_v3.py data.bin --lsb      # bytes, least significant bit first
```

Exact distribution and moments of the poker test value for $m$ bits with $P(1)=p$:

```python
import ais31_online as A
pmf = A.poker_pmf(1024, 0.5)
mean, sd = A.poker_moments(1024, 0.5)
```

`suite_alarm()` returns the probability of a noise alarm by rules ER1a, ER1b, or ER2
within one online test suite; `er3_alarm()` estimates rule ER3 by simulation.

## Reference

BSI, *AIS 20/31: A proposal for: Functionality classes for random number generators*,
Version 3.0, 2024.

## License

MIT, see `LICENSE`.
