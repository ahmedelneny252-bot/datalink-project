"""
Huffman coding: the transmitter side and the receiver side.

Idea (Huffman, 1952).  Count how often each byte value occurs in the message.
Build a binary tree bottom up: the two least frequent nodes become the children
of a new node whose frequency is their sum, and this repeats until one node is
left.  Reading the path to a leaf gives that byte's code, where a left edge is
0 and a right edge is 1.  Frequent bytes sit near the top and get short codes,
rare bytes sit deep and get long codes, and because every byte is a leaf no code
is a prefix of another, so the receiver can decode without separators.

What travels with the data: the code table.  The receiver cannot rebuild the
tree without the original frequencies, so the table is sent in the frame header
and counted in every size this project reports.  Only the *length* of each code
is sent, two bytes per distinct byte value, and both sides then derive the same
codes in the canonical order (shortest codes first, ties broken by byte value).
That is the usual way of doing it: the lengths alone fix the codes, so there is
no need to send the bits of each code as well.
"""

import heapq
from collections import Counter

from bitio import BitWriter


class HuffmanError(Exception):
    """Raised when a code table cannot be built or read."""


class _Node:
    """One node of the Huffman tree."""

    __slots__ = ("symbol", "freq", "left", "right")

    def __init__(self, symbol=None, freq=0, left=None, right=None):
        self.symbol = symbol      # a byte value on a leaf, None inside the tree
        self.freq = freq
        self.left = left
        self.right = right

    def is_leaf(self):
        return self.symbol is not None


def build_tree(frequencies):
    """Build the Huffman tree from a {byte: count} mapping.

    Ties are broken by insertion order (the counter in the heap tuples), so the
    same input always produces the same tree and the same numbers.
    """
    if not frequencies:
        raise HuffmanError("cannot build a tree for an empty message")

    heap = []
    order = 0
    for symbol in sorted(frequencies):
        heap.append((frequencies[symbol], order, _Node(symbol, frequencies[symbol])))
        order += 1
    heapq.heapify(heap)

    if len(heap) == 1:
        # One distinct byte in the whole message: give it the one-bit code 0.
        return heap[0][2]

    while len(heap) > 1:
        freq_a, _, node_a = heapq.heappop(heap)
        freq_b, _, node_b = heapq.heappop(heap)
        parent = _Node(None, freq_a + freq_b, node_a, node_b)
        heapq.heappush(heap, (parent.freq, order, parent))
        order += 1
    return heap[0][2]


def code_lengths(tree):
    """Walk the tree and return {byte: code length in bits} for every leaf."""
    lengths = {}

    def walk(node, depth):
        if node.is_leaf():
            lengths[node.symbol] = max(depth, 1)   # a lone symbol gets length 1
            return
        if node.left is not None:
            walk(node.left, depth + 1)
        if node.right is not None:
            walk(node.right, depth + 1)

    walk(tree, 0)
    return lengths


def canonical_codes(lengths):
    """Turn code lengths into actual bit strings, in the canonical order.

    Shortest codes come first; symbols with the same length keep byte order.
    Codes are handed out consecutively and shifted left when the length grows,
    which is the standard canonical construction (the same idea DEFLATE uses).
    The transmitter and the receiver run this same function, so both end up
    with identical codes without any of them being transmitted.
    """
    codes = {}
    ordered = sorted(lengths.items(), key=lambda item: (item[1], item[0]))
    code = 0
    previous_length = 0
    for symbol, length in ordered:
        if length <= 0 or length > 32:
            raise HuffmanError("code length %d is outside the valid range" % length)
        code <<= (length - previous_length)
        if code >= (1 << length):
            raise HuffmanError("code lengths do not form a valid prefix code")
        codes[symbol] = format(code, "0%db" % length)
        code += 1
        previous_length = length
    return codes


def encode(data):
    """Compress `data` (bytes).

    Returns (header_writer, payload_writer, info).  The header writer holds the
    code table (symbol and code length for each distinct byte); the payload
    writer holds the coded message.  `info` carries the numbers the report needs.
    """
    if not data:
        return BitWriter(), BitWriter(), {
            "symbols": 0, "table_bits": 0, "payload_bits": 0, "avg_code_len": 0.0,
            "entropy": 0.0,
        }

    frequencies = Counter(data)
    tree = build_tree(frequencies)
    lengths = code_lengths(tree)
    codes = canonical_codes(lengths)

    header = BitWriter()
    header.write_bits(len(codes), 16)          # how many table entries follow
    for symbol in sorted(codes):
        header.write_bits(symbol, 8)           # the byte value
        header.write_bits(lengths[symbol], 8)  # how many bits its code has

    payload = BitWriter()
    for byte in data:
        for bit in codes[byte]:
            payload.write_bit(1 if bit == "1" else 0)

    total_symbols = sum(frequencies.values())
    avg_len = sum(lengths[s] * frequencies[s] for s in frequencies) / total_symbols
    return header, payload, {
        "symbols": len(codes),
        "table_bits": header.nbits,
        "payload_bits": payload.nbits,
        "avg_code_len": avg_len,
        "entropy": entropy(frequencies),
    }


def entropy(frequencies):
    """Shannon entropy of the byte frequencies, in bits per byte."""
    import math
    total = sum(frequencies.values())
    if total == 0:
        return 0.0
    result = 0.0
    for count in frequencies.values():
        p = count / total
        result -= p * math.log2(p)
    return result


def read_table(reader):
    """Read the code lengths from the frame header and rebuild the codes.

    Returns (children, symbols) where children[node][bit] is the next node and
    symbols[node] is the byte value at a leaf (-1 inside the tree).  Everything
    is validated, because on a damaged stream the table itself can be garbage.
    """
    try:
        count = reader.read_bits(16)
    except EOFError:
        raise HuffmanError("stream ended inside the code table")

    if count == 0 or count > 256:
        raise HuffmanError("code table claims %d symbols, which is impossible" % count)

    lengths = {}
    try:
        for _ in range(count):
            symbol = reader.read_bits(8)
            length = reader.read_bits(8)
            if symbol in lengths:
                raise HuffmanError("code table lists byte %d twice" % symbol)
            lengths[symbol] = length
    except EOFError:
        raise HuffmanError("stream ended inside the code table")

    codes = canonical_codes(lengths)

    # Turn the codes into a trie the decoder can walk bit by bit.
    children = [[-1, -1]]
    symbols = [-1]
    for symbol, code in codes.items():
        node = 0
        for character in code:
            bit = 1 if character == "1" else 0
            nxt = children[node][bit]
            if nxt == -1:
                if symbols[node] != -1:
                    raise HuffmanError("code table is invalid: one code is a "
                                       "prefix of another")
                children.append([-1, -1])
                symbols.append(-1)
                nxt = len(children) - 1
                children[node][bit] = nxt
            node = nxt
        if symbols[node] != -1 or children[node] != [-1, -1]:
            raise HuffmanError("code table is invalid: duplicate code")
        symbols[node] = symbol

    return children, symbols


def decode(reader, payload_bits, original_len):
    """Decode the payload.  Returns (bytes, info).

    `reader` is positioned at the first payload bit.  Decoding stops when
    `original_len` bytes have been produced or the payload bits run out,
    whichever comes first, so a damaged stream still yields a report.
    """
    if original_len == 0 and payload_bits == 0:
        return b"", {"table_nodes": 0, "payload_bits_read": 0}

    children, symbols = read_table(reader)

    out = bytearray()
    node = 0
    bits_used = 0
    while bits_used < payload_bits and len(out) < original_len:
        try:
            bit = reader.read_bit()
        except EOFError:
            break
        bits_used += 1
        node = children[node][bit]
        if node == -1:
            raise HuffmanError("payload does not match the code table "
                               "(hit a gap in the tree after %d bits)" % bits_used)
        if symbols[node] != -1:
            out.append(symbols[node])
            node = 0

    return bytes(out), {"table_nodes": len(children), "payload_bits_read": bits_used}
