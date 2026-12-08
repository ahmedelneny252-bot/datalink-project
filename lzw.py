"""
LZW coding (the Lempel-Ziv variant used here).

Which variant: LZW, the Welch (1984) refinement of LZ78.  The transmitter builds
a dictionary of byte sequences as it goes and sends a fixed-width *code* for
each sequence instead of the sequence itself.  Both sides start from the same
dictionary (the 256 single bytes) and both add the same entries in the same
order, so nothing except the codes has to be transmitted: no code table, unlike
Huffman.  Codes are 9 bits at the start and grow to 10, 11 and 12 bits as the
dictionary fills; when all 4096 codes are used the transmitter sends a CLEAR
code and both sides start the dictionary again.

Codes:
    0..255    a single byte value
    256       CLEAR   (start the dictionary again)
    257       END     (end of message)
    258..4095 dictionary entries built during the run
"""

from bitio import BitWriter

CLEAR = 256
END = 257
FIRST_FREE = 258
MIN_WIDTH = 9
MAX_WIDTH = 12
MAX_CODE = (1 << MAX_WIDTH) - 1


class LZWError(Exception):
    """Raised when an LZW stream cannot be decoded."""


def encode(data):
    """Compress `data` (bytes).  Returns (empty header, payload, info).

    The header writer is returned empty on purpose: it shows that LZW carries
    no table with the data.
    """
    payload = BitWriter()
    width = MIN_WIDTH
    dictionary = {}
    next_code = FIRST_FREE

    def emit(code):
        payload.write_bits(code, width)

    emit(CLEAR)

    if data:
        current = bytes([data[0]])
        for byte in data[1:]:
            candidate = current + bytes([byte])
            if candidate in dictionary:
                current = candidate
                continue
            emit(_code_of(current, dictionary))
            # Add the new sequence to the dictionary.
            if next_code <= MAX_CODE:
                dictionary[candidate] = next_code
                next_code += 1
                if width < MAX_WIDTH and next_code == (1 << width):
                    width += 1
                elif next_code > MAX_CODE:
                    # Dictionary is full: tell the receiver to start again.
                    emit(CLEAR)
                    dictionary = {}
                    next_code = FIRST_FREE
                    width = MIN_WIDTH
            current = bytes([byte])
        emit(_code_of(current, dictionary))

    emit(END)
    return BitWriter(), payload, {
        "dictionary_entries": next_code - FIRST_FREE,
        "final_width": width,
        "payload_bits": payload.nbits,
    }


def _code_of(sequence, dictionary):
    """Code for a sequence: the byte itself, or its dictionary entry."""
    if len(sequence) == 1:
        return sequence[0]
    return dictionary[sequence]


def decode(reader, payload_bits, original_len):
    """Decode an LZW payload.  Returns (bytes, info).

    The decoder mirrors the transmitter's dictionary growth exactly, including
    the one-code lag: it adds the entry for the previous code only after it has
    read the next one, so it widens one code earlier than the transmitter does.
    """
    out = bytearray()
    width = MIN_WIDTH
    dictionary = {}
    next_code = FIRST_FREE
    previous = None
    codes_read = 0
    start_pos = reader.pos

    # A damaged stream can expand without limit, so cap the output.
    limit = max(original_len * 4, 4096)

    def entry_of(code):
        if code < 256:
            return bytes([code])
        if code in dictionary:
            return dictionary[code]
        raise LZWError("code %d is not in the dictionary" % code)

    while True:
        if reader.pos - start_pos >= payload_bits:
            # No whole code left in the payload.
            break
        try:
            code = reader.read_bits(width)
        except EOFError:
            break
        codes_read += 1

        if code == CLEAR:
            dictionary = {}
            next_code = FIRST_FREE
            width = MIN_WIDTH
            previous = None
            continue
        if code == END:
            break

        if previous is None:
            # First code after a clear: it must be a single byte.
            if code > 255:
                raise LZWError("stream starts with dictionary code %d instead of "
                               "a single byte" % code)
            entry = bytes([code])
            out.extend(entry)
        else:
            if code < next_code and (code < 256 or code in dictionary):
                entry = entry_of(code)
            elif code == next_code:
                # The classic "code not yet in the dictionary" case.
                entry = entry_of(previous) + entry_of(previous)[:1]
            else:
                raise LZWError("code %d is ahead of the dictionary (next free "
                               "code is %d)" % (code, next_code))
            out.extend(entry)
            if next_code <= MAX_CODE:
                dictionary[next_code] = entry_of(previous) + entry[:1]
                next_code += 1
                if width < MAX_WIDTH and next_code == (1 << width) - 1:
                    width += 1

        previous = code

        if len(out) > limit:
            raise LZWError("decoded output passed %d bytes, which is far more "
                           "than the %d bytes the header promised"
                           % (limit, original_len))

    return bytes(out), {"codes_read": codes_read}
