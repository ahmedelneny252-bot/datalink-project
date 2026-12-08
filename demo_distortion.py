#!/usr/bin/env python3
"""
The distortion demonstration: original sentence, received sentence, error report.

    python3 demo_distortion.py

Part 1 flips a single bit in each coded stream, which is the smallest possible
disturbance, and shows what the receiver gets back.  Part 2 repeats the run at
several error rates on the long sentence and prints a summary table.  Part 3
runs the three command line programs exactly as the README says and prints
their real output.  Everything is saved to results/demo_output.txt.
"""

import os
import subprocess
import sys

import channel
import frame
import receiver
import sentences
import transmitter

RATES = [0.001, 0.005, 0.01, 0.05]
SEED = 7

LINES = []


def emit(line=""):
    """Print a line and keep it for the saved output file."""
    print(line)
    LINES.append(line)


def run_once(text, method, error_rate, seed=SEED):
    """Transmit, damage and receive one message.  Returns a result dict."""
    stream, nbits, _ = transmitter.compress(text, method)
    damaged, positions = channel.flip_bits(stream, error_rate, seed)
    report = receiver.decode_stream(damaged)
    decoded = report["decoded"]
    original = text.encode("utf-8")
    return {
        "method": frame.METHOD_NAMES[method],
        "bits": nbits,
        "flips": len(positions),
        "status": report["status"],
        "reason": report["reason"],
        "received": decoded.decode("utf-8", errors="replace"),
        "matches": decoded == original,
        "decoded_bytes": len(decoded),
        "original_bytes": len(original),
        "first_diff": receiver.first_difference(decoded, original),
        "rate": error_rate,
    }


def show(result, text):
    """Print the side-by-side view for one damaged stream."""
    emit("  original : %r" % text)
    emit("  received : %r" % result["received"])
    emit("  stream   : %d bits, %d flipped (1 in %.0f)"
         % (result["bits"], result["flips"],
            (result["bits"] / result["flips"]) if result["flips"] else 0))
    emit("  status   : %s" % result["status"])
    if result["reason"]:
        emit("  reason   : %s" % result["reason"])
    emit("  bytes out: %d of %d" % (result["decoded_bytes"],
                                    result["original_bytes"]))
    if result["first_diff"] is not None:
        emit("  first    : first wrong byte at position %d" % result["first_diff"])
    emit("  matches  : %s" % ("YES - sentence survived" if result["matches"]
                              else "NO - sentence damaged"))


def main():
    emit("Distortion demonstration")
    emit("=" * 78)
    emit()
    emit("Part 1: one bit flipped in the whole stream")
    emit("-" * 78)
    for method in (frame.METHOD_HUFFMAN, frame.METHOD_LZW):
        _, nbits, _ = transmitter.compress(sentences.MEDIUM, method)
        one_bit = 1.0 / nbits          # a rate that rounds to exactly one flip
        result = run_once(sentences.MEDIUM, method, one_bit)
        emit()
        emit("%s coding" % frame.METHOD_NAMES[method])
        show(result, sentences.MEDIUM)

    emit()
    emit("Part 2: the long sentence at several error rates")
    emit("-" * 78)
    header = ("%-8s %8s %8s %10s %9s %8s %12s"
              % ("method", "rate", "flips", "status", "matches", "bytes",
                 "first diff"))
    emit(header)
    emit("-" * len(header))
    for method in (frame.METHOD_HUFFMAN, frame.METHOD_LZW):
        for rate in RATES:
            result = run_once(sentences.LONG, method, rate)
            emit("%-8s %8s %8d %10s %9s %8s %12s"
                 % (result["method"], "1 in %d" % round(1 / rate), result["flips"],
                    result["status"], "yes" if result["matches"] else "no",
                    "%d/%d" % (result["decoded_bytes"], result["original_bytes"]),
                    "-" if result["first_diff"] is None else result["first_diff"]))
    emit("-" * len(header))

    emit()
    emit("Part 3: the three programs, run as the README says")
    emit("-" * 78)
    emit("A message goes through transmitter.py, channel.py and receiver.py, and")
    emit("their own output is printed below without editing.")
    emit()
    os.makedirs("out", exist_ok=True)
    steps = [
        [sys.executable, "transmitter.py", "--text", sentences.LONG,
         "--method", "huffman", "--out", "out/demo"],
        [sys.executable, "channel.py", "--in", "out/demo.huffman.bin",
         "--out", "out/demo.huffman.rx.bin", "--error-rate", "0.01", "--seed", "7"],
        [sys.executable, "receiver.py", "--in", "out/demo.huffman.rx.bin",
         "--original", "out/demo.txt",
         "--log", "out/demo.huffman.rx.bin.channel.json"],
    ]
    for step in steps:
        completed = subprocess.run(step, capture_output=True, text=True)
        for line in (completed.stdout + completed.stderr).rstrip("\n").split("\n"):
            emit(line)
        emit()

    os.makedirs("results", exist_ok=True)
    path = os.path.join("results", "demo_output.txt")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(LINES) + "\n")
    print("Saved to %s" % path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
