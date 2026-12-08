# DataLink - Compression & Transmission Simulator

A small communication system for the Information Coding & Theory course project:
a **transmitter** that compresses a sentence with Huffman coding and with LZW
coding, a **channel** that flips a set share of the bits on purpose, and a
**receiver** that decodes the stream and reports whether the sentence survived.

The coding, the channel and the receiver are plain Python 3 with no third-party
libraries. The Streamlit app is a front end on top of that same code, so a
number on the screen and a number in the report come from the same functions.

## Run it in two commands

The app:

```bash
pip install -r requirements.txt
streamlit run app.py
```

The command line version, which needs nothing but Python 3:

```bash
python3 run_measurements.py
```

## Two themes

The app carries two looks and a switch at the top right of the page flips
between them: **Light** (clean paper look, for showing the project) and
**Dark** (dark dashboard look). The switch is styling only. Every button, tab
and number runs the same code in both themes, and the choice stays while the
app is open.

The styling lives in `ui_theme.py` (colour tokens, the CSS that dresses
Streamlit's widgets, and the small helpers that build the headers, step cards,
tables and message panels) and `ui_fonts.py` (the typefaces, embedded so the
page looks the same on any machine).

## What is in the folder

| File | What it does |
| --- | --- |
| `app.py` | The Streamlit app: Home, Transmitter, Compression, Channel Simulation, Receiver, Results |
| `ui_theme.py` | Presentation only: the two themes, the CSS for the widgets, and the HTML blocks |
| `ui_fonts.py` | Presentation only: the embedded fonts |
| `transmitter.py` | Compresses a sentence and writes the bit stream (command line) |
| `channel.py` | Flips a set share of the bits in a stream file (command line) |
| `receiver.py` | Decodes a stream and reports the recovered sentence (command line) |
| `run_measurements.py` | Measures every test sentence and writes `results/measurements.csv` |
| `demo_distortion.py` | Original / received / error report, side by side; saves `results/demo_output.txt` |
| `tests_roundtrip.py` | Round-trip and corruption tests for both coders |
| `huffman.py` | Huffman coding: tree, canonical codes, table, decoder |
| `lzw.py` | LZW coding (the Welch variant): encoder and decoder |
| `bitio.py` | Bit-level reader and writer |
| `frame.py` | The stream format: header, method, lengths, payload |
| `sentences.py` | The test sentences, so every program measures the same texts |
| `results/` | The measurement CSV files and the saved demonstration output |

## The command line, step by step

Send a sentence, damage it, and read it back:

```bash
python3 transmitter.py --text "The quick brown fox jumps over the lazy dog." --out out/msg
python3 channel.py     --in out/msg.huffman.bin --out out/msg.huffman.rx.bin --error-rate 0.01 --seed 7
python3 receiver.py    --in out/msg.huffman.rx.bin --original out/msg.txt \
                       --log out/msg.huffman.rx.bin.channel.json
```

`transmitter.py` writes `out/msg.huffman.bin`, `out/msg.lzw.bin` and `out/msg.txt`
(the original, so the receiver has something to compare against). `--method
huffman` or `--method lzw` sends one coder only.

The measurements and the demonstration:

```bash
python3 run_measurements.py     # table of sizes in bits, writes results/measurements.csv
python3 demo_distortion.py      # original vs received, writes results/demo_output.txt
python3 tests_roundtrip.py      # 624 checks: both coders, every edge case
```

## How it works

### The stream format

Everything is written as one stream of bits, so a reported size is the exact
number of bits that would cross the channel:

```
magic "ICT1"      32 bits    catches a wrong or damaged file
method             8 bits    1 = Huffman, 2 = LZW
original length   32 bits    length of the message in bytes
payload length    32 bits    how many payload bits follow
header            varies     the Huffman code table; LZW has none
payload           varies     the coded message
```

The frame on disk is padded to a whole byte; the padding is reported separately,
so nothing is hidden inside a rounding step.

### Huffman coding

The transmitter counts how often each byte occurs, builds the Huffman tree, and
gives each byte a code whose length is inversely related to its frequency. The
receiver cannot rebuild the tree without the frequencies, so **the table travels
with the data**: two bytes per distinct character (the byte value and the length
of its code), which is 16 bits per symbol. Both sides then derive the actual
codes in the canonical order (shortest codes first, ties broken by byte value),
so the codes themselves are not sent. This overhead is counted in every size
this project reports, and on a short sentence it is larger than the saving: the
13-character sentence grows from 104 bits to 322 bits.

### LZW coding

LZW is the variant used here: the Welch (1984) refinement of LZ78. The
transmitter builds a dictionary of sequences as the data arrives and sends a
9-bit code for a sequence instead of the sequence itself; codes grow to 10, 11
and 12 bits as the dictionary fills, and a CLEAR code starts it again when all
4096 codes are used. **Nothing except the codes is transmitted**: both sides
start from the same 256 single-byte entries and add the same entries in the same
order, so there is no table to pay for. The decoder mirrors the dictionary
growth exactly, including the one-code lag, which is why it widens its codes one
step earlier than the encoder does.

### The channel

`channel.py` flips `round(error_rate × total_bits)` distinct bits chosen with a
seeded random generator, so `--seed 7` always produces the same damage and a
result in the report can be repeated. It also writes a small JSON log of the
flipped positions: that log is the only way to know how many bits changed, and a
real receiver would not have it.

### The receiver

The receiver never trusts the stream. The magic number, the method, both
lengths, the code table and every code are checked, decoding stops at the
declared length, and output is capped so a corrupt header cannot make it run
away. A damaged stream produces a report that says `FAILED` and why; it does not
produce a traceback. `tests_roundtrip.py` fuzzes the decoders with truncated,
corrupted and empty streams to keep it that way.

## Results

Measured on this machine, sizes in bits, header and table included:

| sentence | chars | before | Huffman | ratio | LZW | ratio |
| --- | --- | --- | --- | --- | --- | --- |
| short | 13 | 104 | 322 | 0.32x | 239 | 0.44x |
| medium | 44 | 352 | 785 | 0.45x | 509 | 0.69x |
| long | 886 | 7088 | 4317 | 1.64x | 4599 | 1.54x |
| repetitive | 340 | 2720 | 1914 | 1.42x | 1760 | 1.55x |
| arabic (extra) | 88 | 1304 | 1168 | 1.12x | 1031 | 1.26x |

Two things the numbers show. Short messages grow under both coders, because the
frame and the Huffman table cost more than the coding saves. And Huffman wins on
ordinary English, where character frequencies matter, while LZW wins on the
repetitive sentence, where repeated phrases can be replaced by references to
earlier copies.

## Notes

* Python 3.8 or newer. The core programs need only the standard library; the app
  needs `streamlit`, `matplotlib` and `pandas` (see `requirements.txt`).
* The channel is a simulated link over a file, which the brief allows.
* The demo and the app both call the same modules the command line uses, so the
  three programs and the interface cannot drift apart.
