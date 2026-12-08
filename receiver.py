#!/usr/bin/env python3
"""
Receiver: decode the stream and report what came out of the channel.

    python3 receiver.py --in out/message.huffman.rx.bin --original out/message.txt \
                        --log out/message.huffman.rx.bin.channel.json

The report always has the same shape: the recovered sentence, how many bits the
channel changed, and whether the text matches the original.  A damaged stream
is a normal outcome here, not a crash: every decode step is guarded, so the
worst case is a report that says FAILED and why.

Exit codes: 0 = decoded (whether or not the text survived), 2 = the stream
could not be decoded at all.
"""

import argparse
import json
import os
import sys

import frame
import huffman
import lzw

# Bits changed from the original stream, if the receiver is told where to look.
# In a real link the receiver would not know; the channel log stands in for the
# measurement equipment.


def read_channel_log(path):
    """Read the channel's log of flipped bit positions."""
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def describe(data):
    """Turn decoded bytes into a printable sentence, never raising."""
    text = data.decode("utf-8", errors="replace")
    return text


def first_difference(a, b):
    """Index of the first byte where two byte strings differ, or None."""
    for index in range(min(len(a), len(b))):
        if a[index] != b[index]:
            return index
    if len(a) != len(b):
        return min(len(a), len(b))
    return None


def decode_stream(data):
    """Decode a stream file.  Returns a report dict; never raises."""
    report = {
        "status": "FAILED",
        "method": None,
        "decoded": b"",
        "reason": None,
        "original_len": None,
    }
    try:
        method, original_len, payload_len, reader = frame.unpack(data)
        report["method"] = frame.METHOD_NAMES[method]
        report["original_len"] = original_len

        if method == frame.METHOD_HUFFMAN:
            decoded, info = huffman.decode(reader, payload_len, original_len)
        else:
            decoded, info = lzw.decode(reader, payload_len, original_len)

        report["status"] = "DECODED"
        report["decoded"] = decoded
        report["info"] = info
    except frame.FrameError as error:
        report["reason"] = "frame: %s" % error
    except (huffman.HuffmanError, lzw.LZWError) as error:
        report["reason"] = "%s: %s" % (type(error).__name__, error)
    except EOFError as error:
        report["reason"] = "stream ended early (%s)" % error
    except Exception as error:                      # last line of defence
        report["reason"] = "unexpected %s: %s" % (type(error).__name__, error)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Decode a stream and report whether the sentence survived.")
    parser.add_argument("--in", dest="input", required=True, help="stream file to decode")
    parser.add_argument("--original", help="the original text file, to compare against")
    parser.add_argument("--log", help="the channel log, to report how many bits changed")
    args = parser.parse_args(argv)

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass

    print("Receiver")
    if not os.path.exists(args.input):
        print("  stream       : %s (missing)" % args.input)
        print("  status       : FAILED")
        print("  reason       : the stream file does not exist")
        return 2

    with open(args.input, "rb") as handle:
        data = handle.read()

    print("  stream       : %s (%d bytes, %d bits)"
          % (args.input, len(data), len(data) * 8))

    report = decode_stream(data)
    print("  method       : %s" % (report["method"] or "unknown"))
    print("  status       : %s" % report["status"])
    if report["reason"]:
        print("  reason       : %s" % report["reason"])

    decoded = report["decoded"]
    text = describe(decoded)
    print("  recovered    : %r" % text)
    if report["original_len"] is not None:
        print("  bytes out    : %d (header said %d)"
              % (len(decoded), report["original_len"]))

    if args.log and os.path.exists(args.log):
        try:
            log = read_channel_log(args.log)
            print("  bits changed : %d of %d (channel log; %.4f of the stream)"
                  % (log["bits_flipped"], log["total_bits"],
                     log["actual_error_rate"]))
        except (OSError, ValueError, KeyError) as error:
            print("  bits changed : unknown (channel log unreadable: %s)" % error)
    else:
        print("  bits changed : unknown (no channel log given)")

    if args.original:
        with open(args.original, "r", encoding="utf-8") as handle:
            original_text = handle.read()
        original = original_text.encode("utf-8")
        same = decoded == original
        print("  matches      : %s" % ("YES - the sentence survived" if same
                                       else "NO - the sentence was damaged"))
        if not same:
            position = first_difference(decoded, original)
            print("  first diff   : at byte %d of %d" % (position, len(original)))
            print("  expected     : %r" % original_text)
    else:
        print("  matches      : unknown (no original text given)")

    return 0 if report["status"] == "DECODED" else 2


if __name__ == "__main__":
    sys.exit(main())
