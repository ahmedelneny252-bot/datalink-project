#!/usr/bin/env python3
"""
Measurements: compress several sentences and report the sizes in bits.

    python3 run_measurements.py

For every sentence the runner sends it through the transmitter with both coders
and prints: the size before coding, the size after Huffman, the size after LZW
(all in bits, header and table included), the compression ratios, and the
Shannon entropy of the text as a reference point.  The same numbers are written
to results/measurements.csv.
"""

import csv
import os
import sys

import frame
import huffman
import lzw
import transmitter

from sentences import SENTENCES, LONG, truncate_at_word

CSV_PATH = os.path.join("results", "measurements.csv")


def measure(text):
    """Run both coders on one sentence and collect the numbers."""
    row = {"text": text}
    data = text.encode("utf-8")
    row["chars"] = len(text)
    row["bytes"] = len(data)
    row["original_bits"] = len(data) * 8

    for method in (frame.METHOD_HUFFMAN, frame.METHOD_LZW):
        name = frame.METHOD_NAMES[method].lower()
        stream, nbits, info = transmitter.compress(text, method)
        # Check the coder before believing its size.
        method_read, original_len, payload_len, reader = frame.unpack(stream)
        if method == frame.METHOD_HUFFMAN:
            decoded, _ = huffman.decode(reader, payload_len, original_len)
        else:
            decoded, _ = lzw.decode(reader, payload_len, original_len)
        if decoded != data:
            raise SystemExit("round-trip failed for %r with %s" % (text, name))
        row[name + "_bits"] = nbits
        row[name + "_header_bits"] = info["header_bits"]
        row[name + "_payload_bits"] = info["payload_bits"]
        row[name + "_ratio"] = row["original_bits"] / nbits
        row[name + "_file_bytes"] = info["file_bytes"]

    from collections import Counter
    row["entropy"] = huffman.entropy(Counter(data))
    row["huffman_avg_code_len"] = _average_code_length(text)
    return row


def _average_code_length(text):
    """Mean Huffman code length in bits per byte, for comparison with entropy."""
    from collections import Counter
    data = text.encode("utf-8")
    frequencies = Counter(data)
    tree = huffman.build_tree(frequencies)
    lengths = huffman.code_lengths(tree)
    total = sum(frequencies.values())
    return sum(lengths[s] * frequencies[s] for s in frequencies) / total


def print_table(rows):
    header = ("%-14s %6s %6s %11s %11s %8s %11s %8s %10s"
              % ("sentence", "chars", "bytes", "orig bits", "huffman bits",
                 "ratio", "LZW bits", "ratio", "entropy"))
    print(header)
    print("-" * len(header))
    for row in rows:
        print("%-14s %6d %6d %11d %11d %7.2fx %11d %7.2fx %9.3f"
              % (row["label"], row["chars"], row["bytes"], row["original_bits"],
                 row["huffman_bits"], row["huffman_ratio"],
                 row["lzw_bits"], row["lzw_ratio"], row["entropy"]))
    print("-" * len(header))


def print_breakdown(rows):
    """Where the bits went: header (the Huffman table) versus payload."""
    header = ("%-14s %14s %16s %14s %16s"
              % ("sentence", "huffman table", "huffman payload",
                 "LZW header", "LZW payload"))
    print(header)
    print("-" * len(header))
    for row in rows:
        print("%-14s %14d %16d %14d %16d"
              % (row["label"], row["huffman_header_bits"],
                 row["huffman_payload_bits"], row["lzw_header_bits"],
                 row["lzw_payload_bits"]))
    print("-" * len(header))


SWEEP_LENGTHS = [25, 50, 100, 200, 400, 800, 1200]
SWEEP_CSV = os.path.join("results", "length_sweep.csv")


def sweep():
    """The same text cut to different lengths: how the ratios move with length."""
    rows = []
    for limit in SWEEP_LENGTHS:
        text = truncate_at_word(LONG, limit)
        row = measure(text)
        row["label"] = "%d chars" % len(text)
        row["limit"] = limit
        rows.append(row)

    print()
    print("The same passage, cut to different lengths (sizes in bits)")
    print()
    header = ("%-10s %10s %12s %8s %12s %8s"
              % ("length", "orig bits", "huffman", "ratio", "LZW", "ratio"))
    print(header)
    print("-" * len(header))
    for row in rows:
        print("%-10s %10d %12d %7.2fx %12d %7.2fx"
              % (row["label"], row["original_bits"], row["huffman_bits"],
                 row["huffman_ratio"], row["lzw_bits"], row["lzw_ratio"]))
    print("-" * len(header))
    print("Header and table are included, which is why very short texts grow.")

    with open(SWEEP_CSV, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=[
            "limit", "chars", "bytes", "original_bits", "huffman_bits",
            "huffman_header_bits", "huffman_payload_bits", "huffman_ratio",
            "lzw_bits", "lzw_payload_bits", "lzw_ratio", "entropy"],
            extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    print("CSV written to %s" % SWEEP_CSV)
    return rows


def main():
    rows = []
    for label, text in SENTENCES:
        row = measure(text)
        row["label"] = label
        rows.append(row)

    print("Compression measurements, sizes in bits (table and header included)")
    print()
    print_table(rows)
    print()
    print("Where the bits went")
    print()
    print_breakdown(rows)
    print()
    print("entropy is the Shannon entropy of the sentence in bits per byte;")
    print("the Huffman average code length is the mean bits per byte the coder used.")
    print()
    print("%-14s %10s %12s %10s" % ("sentence", "entropy", "huffman avg", "overhead"))
    print("-" * 48)
    for row in rows:
        print("%-14s %10.3f %12.3f %10.3f"
              % (row["label"], row["entropy"], row["huffman_avg_code_len"],
                 row["huffman_avg_code_len"] - row["entropy"]))

    os.makedirs("results", exist_ok=True)
    fields = ["label", "chars", "bytes", "original_bits",
              "huffman_bits", "huffman_header_bits", "huffman_payload_bits",
              "huffman_ratio", "huffman_file_bytes",
              "lzw_bits", "lzw_header_bits", "lzw_payload_bits", "lzw_ratio",
              "lzw_file_bytes", "entropy", "huffman_avg_code_len"]
    with open(CSV_PATH, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)

    print()
    print("Every sentence decoded back to the original before its size was used.")
    print("CSV written to %s" % CSV_PATH)

    sweep()
    return 0


if __name__ == "__main__":
    sys.exit(main())
