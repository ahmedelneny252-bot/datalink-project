#!/usr/bin/env python3
"""
Channel with deliberate distortion.

The channel is a simulated link: it reads the stream file the transmitter wrote,
flips a fixed share of its bits, and writes the damaged file for the receiver.
The share is set on the command line, so "one bit in a hundred" is
--error-rate 0.01.  Flipping is random but reproducible: the same --seed always
gives the same positions, so a result in the report can be run again.

The channel also writes a small JSON log of what it did (how many bits it
flipped and where).  That log is the ground truth for the receiver's "number of
bits changed" line; a real receiver would have no way of knowing it.

    python3 channel.py --in out/message.huffman.bin \
                       --out out/message.huffman.rx.bin \
                       --error-rate 0.01 --seed 7
"""

import argparse
import json
import os
import random
import sys


def flip_bits(data, error_rate, seed):
    """Flip round(error_rate * total_bits) distinct bits.  Returns (bytes, positions)."""
    total_bits = len(data) * 8
    if total_bits == 0 or error_rate <= 0:
        return data, []

    flips = int(round(total_bits * error_rate))
    flips = max(1, min(flips, total_bits))       # at least one, never more than all

    rng = random.Random(seed)
    positions = sorted(rng.sample(range(total_bits), flips))

    out = bytearray(data)
    for position in positions:
        byte_index, bit_index = divmod(position, 8)
        out[byte_index] ^= 1 << (7 - bit_index)   # most significant bit first
    return bytes(out), positions


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Flip a set share of the bits in a stream, as a noisy channel does.")
    parser.add_argument("--in", dest="input", required=True, help="stream file from the transmitter")
    parser.add_argument("--out", dest="output", required=True, help="where to write the damaged stream")
    parser.add_argument("--error-rate", type=float, default=0.01,
                        help="share of bits to flip, e.g. 0.01 is one in a hundred (default: 0.01)")
    parser.add_argument("--seed", type=int, default=7,
                        help="random seed, so a run can be repeated exactly (default: 7)")
    args = parser.parse_args(argv)

    if not 0.0 <= args.error_rate <= 1.0:
        parser.error("--error-rate must be between 0 and 1")

    with open(args.input, "rb") as handle:
        data = handle.read()

    damaged, positions = flip_bits(data, args.error_rate, args.seed)

    out_dir = os.path.dirname(os.path.abspath(args.output))
    os.makedirs(out_dir, exist_ok=True)
    with open(args.output, "wb") as handle:
        handle.write(damaged)

    log = {
        "input": args.input,
        "output": args.output,
        "total_bits": len(data) * 8,
        "requested_error_rate": args.error_rate,
        "bits_flipped": len(positions),
        "actual_error_rate": (len(positions) / (len(data) * 8)) if data else 0.0,
        "seed": args.seed,
        "positions": positions,
    }
    log_path = args.output + ".channel.json"
    with open(log_path, "w", encoding="utf-8") as handle:
        json.dump(log, handle, indent=2)

    print("Channel")
    print("  input        : %s (%d bytes, %d bits)"
          % (args.input, len(data), len(data) * 8))
    print("  error rate   : %.4f requested, %.4f actual"
          % (args.error_rate, log["actual_error_rate"]))
    print("  bits flipped : %d of %d" % (len(positions), len(data) * 8))
    print("  seed         : %d" % args.seed)
    print("  output       : %s" % args.output)
    print("  log          : %s" % log_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
