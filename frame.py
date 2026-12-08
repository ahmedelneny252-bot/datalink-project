"""
The stream format: how a compressed message is packed into bits.

One frame looks like this, all fields written back to back as bits:

    magic            32 bits   b"ICT1", so a wrong or damaged file is caught
    method            8 bits   1 = Huffman, 2 = LZW
    original length  32 bits   length of the message in bytes, before coding
    payload length   32 bits   number of payload bits after the header
    header            varies   method specific; the Huffman table lives here,
                               LZW has no header of its own
    payload           varies   the compressed bits

Every size the measurements report is the length of this whole frame, header
included.  That is the honest comparison, and it is what makes the Huffman
table visible in the numbers: on a short sentence the table is a large share
of the frame and can outweigh what the coding saves.
"""

MAGIC = b"ICT1"
METHOD_HUFFMAN = 1
METHOD_LZW = 2
METHOD_NAMES = {METHOD_HUFFMAN: "Huffman", METHOD_LZW: "LZW"}

# Largest message we are willing to reconstruct, as a guard against a corrupt
# header claiming a gigantic length and hanging the receiver.
MAX_MESSAGE_BYTES = 10 * 1024 * 1024


class FrameError(Exception):
    """Raised when a stream cannot be read: the receiver reports it cleanly."""


def pack(method, original_len, header_writer, payload_writer):
    """Build the frame.  Returns (frame_bytes, exact_bit_count)."""
    from bitio import BitWriter
    writer = BitWriter()
    writer.write_bytes(MAGIC)
    writer.write_bits(method, 8)
    writer.write_bits(original_len, 32)
    writer.write_bits(payload_writer.nbits, 32)
    writer.write_writer(header_writer)
    writer.write_writer(payload_writer)
    return writer.to_bytes(), writer.nbits


def unpack(data):
    """Read the frame header.  Returns (method, original_len, payload_len, reader).

    `reader` is positioned at the first bit after the fixed header, which is
    where the method specific header starts.
    """
    from bitio import BitReader
    if len(data) < 4:
        raise FrameError("file is too short to be a stream (%d bytes)" % len(data))
    if data[:4] != MAGIC:
        raise FrameError("bad magic number: this is not an ICT1 stream")
    reader = BitReader(data)
    reader.read_bits(32)                     # magic already checked
    method = reader.read_bits(8)
    if method not in METHOD_NAMES:
        raise FrameError("unknown coding method %d" % method)
    original_len = reader.read_bits(32)
    payload_len = reader.read_bits(32)
    if original_len > MAX_MESSAGE_BYTES:
        raise FrameError("header claims a %d byte message, which is over the "
                         "safety limit of %d bytes"
                         % (original_len, MAX_MESSAGE_BYTES))
    if payload_len > reader.remaining:
        raise FrameError("header claims %d payload bits but only %d bits are "
                         "left in the file (the stream is truncated)"
                         % (payload_len, reader.remaining))
    return method, original_len, payload_len, reader
