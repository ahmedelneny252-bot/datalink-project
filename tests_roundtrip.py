#!/usr/bin/env python3
"""
Round-trip tests for the two coders and the frame format.

Run them with:   python3 tests_roundtrip.py

Each test compresses a message, decodes it again and compares.  The messages
cover the cases that break a careless implementation: an empty message, one
repeated byte, text that is mostly one symbol, non-Latin text, raw binary
bytes, and long messages that fill and reset the LZW dictionary.
"""

import random
import sys

import channel
import frame
import huffman
import lzw
import receiver
import sentences
import transmitter


def roundtrip(text_or_bytes, method):
    """Compress and decompress; return the recovered bytes."""
    data = text_or_bytes.encode("utf-8") if isinstance(text_or_bytes, str) else text_or_bytes
    if method == frame.METHOD_HUFFMAN:
        header, payload, _ = huffman.encode(data)
    else:
        header, payload, _ = lzw.encode(data)
    stream, _ = frame.pack(method, len(data), header, payload)
    got_method, original_len, payload_len, reader = frame.unpack(stream)
    assert got_method == method, "method did not survive the frame"
    assert original_len == len(data), "length did not survive the frame"
    if method == frame.METHOD_HUFFMAN:
        decoded, _ = huffman.decode(reader, payload_len, original_len)
    else:
        decoded, _ = lzw.decode(reader, payload_len, original_len)
    return decoded


def fuzz_damaged_streams():
    """Corrupted streams must produce a report, never an exception.

    This is the rule the brief cares about: the receiver has to survive a
    damaged stream.  Each case below is decoded through receiver.decode_stream,
    which is the same function the command line and the app use.
    """
    checks = 0
    texts = [sentences.SHORT, sentences.MEDIUM, sentences.LONG,
             sentences.REPETITIVE, sentences.ARABIC]
    for text in texts:
        for method in (frame.METHOD_HUFFMAN, frame.METHOD_LZW):
            stream, _, _ = transmitter.compress(text, method)
            # Random bit flips from very light to half the stream.
            for rate in (0.0005, 0.001, 0.005, 0.01, 0.05, 0.2, 0.5):
                for seed in range(3):
                    damaged, _ = channel.flip_bits(stream, rate, seed)
                    report = receiver.decode_stream(damaged)
                    assert report["status"] in ("DECODED", "FAILED")
                    checks += 1
            # Structural damage: truncation, an empty file, a wrong magic
            # number, a missing tail, and a file of zero bytes.
            for bad in (stream[:10], b"", b"XXXX" + stream[4:], stream[:-5],
                        bytes(len(stream))):
                report = receiver.decode_stream(bad)
                assert report["status"] in ("DECODED", "FAILED")
                checks += 1
    print("%d damaged streams decoded without a crash" % checks)
    return checks


def channel_arithmetic():
    """The channel flips the number of bits it promises, and flipping twice
    restores the stream."""
    data = bytes(range(200))
    damaged, positions = channel.flip_bits(data, 0.01, seed=3)
    assert len(positions) == round(len(data) * 8 * 0.01)
    assert len(set(positions)) == len(positions), "a bit was flipped twice"
    restored, _ = channel.flip_bits(damaged, 0.01, seed=3)
    assert restored == data, "flipping the same positions twice did not restore"
    print("channel: %d bits flipped as requested, and the same seed restores them"
          % len(positions))


def main():
    random.seed(1234)
    cases = [
        ("empty", b""),
        ("one byte", b"a"),
        ("one repeated byte", b"a" * 500),
        ("short sentence", b"Hello, world!"),
        ("pangram", b"The quick brown fox jumps over the lazy dog."),
        ("repetitive", b"abcabcabcabcabcabcabcabcabcabc"),
        ("arabic", "نظرية المعلومات تدرس تخزين المعلومات ونقلها.".encode("utf-8")),
        ("utf-8 mixed", "café naïve ٤٢ °C — ok".encode("utf-8")),
        ("long repeated", (b"data compresses data; " * 400)),
        ("long random", bytes(random.randrange(256) for _ in range(20000))),
        ("small alphabet", bytes(random.choice(b"abcd") for _ in range(5000))),
        ("binary with zeros", bytes([0, 0, 0, 255, 0, 1, 2, 0]) * 50),
    ]
    # A few hundred random short messages, the fastest way to catch an
    # off-by-one in the LZW code width.
    for _ in range(300):
        length = random.randrange(0, 400)
        alphabet = random.choice([b"ab", b"abcde", bytes(range(256))])
        cases.append(("random %d" % length,
                      bytes(random.choice(alphabet) for _ in range(length))))

    failures = 0
    for name, data in cases:
        for method in (frame.METHOD_HUFFMAN, frame.METHOD_LZW):
            label = frame.METHOD_NAMES[method]
            try:
                decoded = roundtrip(data, method)
                ok = decoded == data
            except Exception as error:              # a crash is a failure too
                ok = False
                print("FAIL  %-22s %-8s raised %s: %s"
                      % (name, label, type(error).__name__, error))
                failures += 1
                continue
            if not ok:
                print("FAIL  %-22s %-8s %d bytes in, %d bytes out"
                      % (name, label, len(data), len(decoded)))
                failures += 1

    channel_arithmetic()
    fuzz_damaged_streams()

    total = len(cases) * 2
    print("%d checks, %d failures" % (total, failures))
    if failures == 0:
        print("All round-trip tests passed.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
