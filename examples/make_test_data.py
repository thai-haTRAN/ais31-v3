"""Write three synthetic test files for ais31_v3.py, 2,040,000 bits each.

ideal.bin   independent bits with P(1) = 0.5      -> T_irn should pass
biased.bin  independent bits with P(1) = 0.53     -> T1 monobit should fail
markov.bin  P(next = previous) = 0.53             -> T3 and T4 should fail

Usage:  python examples/make_test_data.py [OUTPUT_DIR]
"""
import os
import sys

import numpy as np

N_BITS = 2_040_000
SEED = 20261204


def write(path, bits):
    np.packbits(bits.astype(np.uint8), bitorder="big").tofile(path)
    print("  %-12s %d bit, P(1) = %.4f" % (os.path.basename(path), bits.size,
                                           bits.mean()))


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "synthetic"
    os.makedirs(out, exist_ok=True)
    rng = np.random.default_rng(SEED)
    write(os.path.join(out, "ideal.bin"), rng.random(N_BITS) < 0.5)
    write(os.path.join(out, "biased.bin"), rng.random(N_BITS) < 0.53)
    flip = rng.random(N_BITS) >= 0.53
    write(os.path.join(out, "markov.bin"), np.cumsum(flip) % 2)


if __name__ == "__main__":
    main()
