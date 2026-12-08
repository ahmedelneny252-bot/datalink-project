#!/usr/bin/env python3
"""
Transmitter: compress a sentence and write the bit stream.

    python3 transmitter.py --text "Hello, world!" --out out/msg

Writes one stream file per coding method (msg.huffman.bin, msg.lzw.bin) and a
copy of the original sentence (msg.txt) so the receiver has something to
compare against.  The size of every stream is printed in bits.
"""

import argparse
import os
import sys

import frame
import huffman
import lzw


def compress(text, method):
    """Compress `text` with one method.

    Returns (stream bytes, exact bit count, info dict).
    """
    data = text.encode("utf-8")
    if method == frame.METHOD_HUFFMAN:
        header, payload, info = huffman.encode(data)
    elif method == frame.METHOD_LZW:
        header, payload, info = lzw.encode(data)
    else:
        raise ValueError("unknown method %r" % (method,))

    stream, nbits = frame.pack(method, len(data), header, payload)
    info["total_bits"] = nbits
    info["header_bits"] = header.nbits
    info["payload_bits"] = payload.nbits
    info["file_bytes"] = len(stream)
    info["padding_bits"] = (-nbits) % 8
    info["original_bits"] = len(data) * 8
    info["original_bytes"] = len(data)
    info["ratio"] = info["original_bits"] / nbits if nbits else 0.0
    return stream, nbits, info


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Compress a sentence with Huffman coding and/or LZW "
                    "coding and write the bit stream.")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--text", help="the sentence to send")
    source.add_argument("--file", help="a text file to send instead")
    parser.add_argument("--method", choices=["huffman", "lzw", "both"],
                        default="both", help="which coder to use (default: both)")
    parser.add_argument("--out", default="out/message",
                        help="output path prefix (default: out/message)")
    args = parser.parse_args(argv)

    if args.text is not None:
        text = args.text
    else:
        with open(args.file, "r", encoding="utf-8") as handle:
            text = handle.read()

    methods = [frame.METHOD_HUFFMAN, frame.METHOD_LZW]
    if args.method == "huffman":
        methods = [frame.METHOD_HUFFMAN]
    elif args.method == "lzw":
        methods = [frame.METHOD_LZW]

    out_dir = os.path.dirname(os.path.abspath(args.out))
    os.makedirs(out_dir, exist_ok=True)

    with open(args.out + ".txt", "w", encoding="utf-8") as handle:
        handle.write(text)

    original_bits = len(text.encode("utf-8")) * 8
    print("Transmitter")
    print("  message      : %r" % text)
    print("  bytes        : %d   bits before coding: %d"
          % (len(text.encode("utf-8")), original_bits))
    print()
    print("  %-8s %10s %10s %10s %8s   %s"
          % ("method", "total bits", "table bits", "payload", "ratio", "file"))
    for method in methods:
        stream, nbits, info = compress(text, method)
        path = "%s.%s.bin" % (args.out, frame.METHOD_NAMES[method].lower())
        with open(path, "wb") as handle:
            handle.write(stream)
        print("  %-8s %10d %10d %10d %7.3fx   %s (%d bytes, %d pad bits)"
              % (frame.METHOD_NAMES[method], nbits, info["header_bits"],
                 info["payload_bits"], info["ratio"], path, len(stream),
                 info["padding_bits"]))
    print()
    print("  original text saved to %s.txt" % args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
