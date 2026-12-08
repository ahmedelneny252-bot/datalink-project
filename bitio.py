"""
Bit-level input and output.

Everything the transmitter sends -- the frame header, the Huffman code table
and the compressed payload -- is written as one continuous stream of bits.
That is deliberate: the size we report in the measurements is then the exact
number of bits that would cross the channel, with no hidden rounding to whole
bytes.  (The file on disk is padded to a whole number of bytes, and the number
of padding bits is reported separately.)

Bits are written most-significant-bit first inside each byte, which is the
same order the receiver reads them back, so a stream is a plain left-to-right
reading of the bits.
"""


class BitWriter:
    """Collects bits and turns them into bytes."""

    def __init__(self):
        self._bits = []          # each element is 0 or 1

    def write_bit(self, bit):
        """Append a single bit (0 or 1)."""
        self._bits.append(1 if bit else 0)

    def write_bits(self, value, count):
        """Append `count` bits of `value`, most significant bit first."""
        if count < 0:
            raise ValueError("bit count cannot be negative")
        if count == 0:
            if value != 0:
                raise ValueError("cannot write a non-zero value in zero bits")
        elif value < 0 or value >= (1 << count):
            raise ValueError("value %d does not fit in %d bits" % (value, count))
        for shift in range(count - 1, -1, -1):
            self._bits.append((value >> shift) & 1)

    def write_bytes(self, data):
        """Append a bytes object, eight bits per byte."""
        for byte in data:
            self.write_bits(byte, 8)

    def write_writer(self, other):
        """Append everything another BitWriter has collected."""
        self._bits.extend(other._bits)

    @property
    def nbits(self):
        """Number of bits written so far -- the true size of the stream."""
        return len(self._bits)

    def to_bytes(self):
        """Pack the bits into bytes, padding the last byte with zero bits."""
        out = bytearray()
        for i in range(0, len(self._bits), 8):
            chunk = self._bits[i:i + 8]
            byte = 0
            for bit in chunk:
                byte = (byte << 1) | bit
            byte <<= (8 - len(chunk))       # zero padding at the end
            out.append(byte)
        return bytes(out)

    @property
    def padding_bits(self):
        """How many zero bits were added to reach a whole byte."""
        return (-len(self._bits)) % 8


class BitReader:
    """Reads bits back out of a bytes object, most significant bit first."""

    def __init__(self, data, nbits=None):
        self._data = data
        if nbits is None:
            self._nbits = len(data) * 8
        else:
            # Never claim more bits than the file actually holds.
            self._nbits = min(nbits, len(data) * 8)
        self.pos = 0

    def read_bit(self):
        """Read one bit.  Raises EOFError if the stream is exhausted."""
        if self.pos >= self._nbits:
            raise EOFError("stream ended early")
        byte = self._data[self.pos >> 3]
        bit = (byte >> (7 - (self.pos & 7))) & 1
        self.pos += 1
        return bit

    def read_bits(self, count):
        """Read `count` bits as an integer.  Raises EOFError if too short."""
        if self.pos + count > self._nbits:
            raise EOFError("stream ended early: wanted %d bits, %d left"
                           % (count, self._nbits - self.pos))
        value = 0
        for _ in range(count):
            value = (value << 1) | self.read_bit()
        return value

    def read_bytes(self, count):
        """Read `count` whole bytes."""
        out = bytearray()
        for _ in range(count):
            out.append(self.read_bits(8))
        return bytes(out)

    @property
    def remaining(self):
        return self._nbits - self.pos

    def sub_reader(self, count):
        """Return a reader limited to the next `count` bits, and skip them."""
        if self.pos + count > self._nbits:
            raise EOFError("stream ended early: wanted %d bits, %d left"
                           % (count, self._nbits - self.pos))
        start = self.pos
        self.pos += count
        return BitReader(self._data, self._nbits), start
