"""
DataLink - Compression & Transmission Simulator
===============================================

A Streamlit front end for the transmitter, the channel and the receiver in this
folder.  Nothing here re-implements the coding: the app calls the same modules
the command line programs use, so a number on the screen and a number in the
report come from the same code.

Run it with:

    streamlit run app.py

Six tabs follow the path a message takes: Home, Transmitter, Compression,
Channel Simulation, Receiver, Results.

The look lives in ui_theme.py, which holds two themes (light and dark).  The
switch at the top right of the page changes the colours and fonts only: every
button, tab and number keeps working exactly as before.
"""

import io

import matplotlib
matplotlib.use("Agg")            # no display needed, the app draws to an image
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

import channel
import frame
import huffman
import lzw
import receiver
import sentences
import transmitter
import ui_theme as ui

APP_TITLE = "DataLink - Compression & Transmission Simulator"

st.set_page_config(page_title=APP_TITLE, page_icon="📶", layout="wide")


def code(text):
    """Inline monospace word for the HTML blocks."""
    return "<code>%s</code>" % ui.esc(text)


# --------------------------------------------------------------------------
# State: the message, the compressed streams, the damaged streams and the
# decoded reports all live in the session so the tabs can share them.
# --------------------------------------------------------------------------
def init_state():
    st.session_state.setdefault("message", sentences.MEDIUM)
    st.session_state.setdefault("compressed", {})
    st.session_state.setdefault("damaged", {})
    st.session_state.setdefault("reports", {})
    st.session_state.setdefault("results", None)


def compress_message(text):
    """Compress the current message with both coders."""
    compressed = {}
    for method in (frame.METHOD_HUFFMAN, frame.METHOD_LZW):
        stream, nbits, info = transmitter.compress(text, method)
        compressed[frame.METHOD_NAMES[method]] = {
            "stream": stream, "nbits": nbits, "info": info
        }
    st.session_state["compressed"] = compressed
    st.session_state["damaged"] = {}          # a new message invalidates the rest
    st.session_state["reports"] = {}


def send_through_channel(error_rate, seed):
    """Flip bits in every compressed stream."""
    damaged = {}
    for name, entry in st.session_state["compressed"].items():
        bad, positions = channel.flip_bits(entry["stream"], error_rate, seed)
        damaged[name] = {"bytes": bad, "positions": positions,
                         "rate": error_rate, "seed": seed,
                         "total_bits": len(entry["stream"]) * 8}
    st.session_state["damaged"] = damaged
    st.session_state["reports"] = {}


def decode_damaged():
    """Decode every damaged stream and keep the receiver's report."""
    reports = {}
    for name, entry in st.session_state["damaged"].items():
        reports[name] = receiver.decode_stream(entry["bytes"])
    st.session_state["reports"] = reports


def show(html_block):
    st.markdown(html_block, unsafe_allow_html=True)


# --------------------------------------------------------------------------
# Tab 1: Home
# --------------------------------------------------------------------------
def tab_home():
    show(ui.hero(
        "Information coding and theory - course project",
        "DataLink",
        "A sentence is compressed, sent over a channel that damages it on "
        "purpose, and decoded by a receiver that has to say whether it survived.",
        ["Huffman coding", "LZW coding", "Bit flip channel", "Error report"],
    ))

    col1, col2, col3 = st.columns(3)
    col1.metric("Coding methods", "Huffman, LZW")
    col2.metric("Test sentences", "4 + Arabic")
    col3.metric("Default channel", "1 bit in 100")

    show(ui.section("What the app does", "Five steps, one after the other"))
    show(ui.steps([
        ("Transmitter",
         ui.esc("Type a sentence or load a ") + code(".txt") + ui.esc(" file.")),
        ("Compression",
         ui.esc("The sentence is coded twice, once with Huffman coding and once "
                "with LZW coding, and both sizes are reported in bits.")),
        ("Channel simulation",
         ui.esc("A share of the bits is flipped on the way, for example one bit "
                "in a hundred.")),
        ("Receiver",
         ui.esc("The damaged stream is decoded and the app shows the recovered "
                "sentence next to the original, with an error report.")),
        ("Results",
         ui.esc("The measurements over several sentences and several flip rates, "
                "as a table and as charts.")),
    ]))

    show(ui.section("Two things worth knowing before you read the numbers"))
    show(ui.notes([
        ("The Huffman table travels with the data.",
         ui.esc("The receiver cannot rebuild the code without it, so the table is "
                "sent in the stream header and counted in every compressed size "
                "shown here. On a short sentence the table is often bigger than the "
                "saving, and the message grows. LZW needs no table at all: both "
                "sides build the same dictionary as the data arrives.")),
        ("Compression removes the redundancy that would have exposed damage.",
         ui.esc("A single flipped bit can change the length of a code, and then "
                "every character after it is read from the wrong place. The "
                "receiver reports a damaged stream as a clean failure rather than "
                "crashing.")),
    ]))


# --------------------------------------------------------------------------
# Tab 2: Transmitter
# --------------------------------------------------------------------------
def tab_transmitter():
    show(ui.page_head("Step 1 of 5", "Transmitter",
                      "Type the sentence to send, or load a text file."))

    with st.container(border=True):
        text = st.text_area("Message", value=st.session_state["message"],
                            height=140, key="message_box",
                            help="The sentence that will be compressed and sent.")
        uploaded = st.file_uploader("...or load a .txt file", type=["txt"],
                                    key="uploader")
        if uploaded is not None:
            raw = uploaded.read()
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                st.error("That file is not UTF-8 text, so it cannot be sent as a sentence.")
                text = st.session_state["message"]

        if st.button("Load message into the transmitter", key="load_message",
                     type="primary"):
            st.session_state["message"] = text
            st.session_state["compressed"] = {}
            st.session_state["damaged"] = {}
            st.session_state["reports"] = {}
            st.success("Message loaded. Now open the Compression tab.")

    message = st.session_state["message"]
    data = message.encode("utf-8")

    show(ui.section("Current message", "What the coders will work on"))
    with st.container(border=True):
        show(ui.panel(message or "(empty)", "Message", ("in the app", "plain")))
        col1, col2, col3 = st.columns(3)
        col1.metric("Characters", len(message))
        col2.metric("Bytes (UTF-8)", len(data))
        col3.metric("Bits before coding", len(data) * 8)


# --------------------------------------------------------------------------
# Tab 3: Compression
# --------------------------------------------------------------------------
def tab_compression():
    show(ui.page_head("Step 2 of 5", "Compression",
                      "The same sentence is coded twice, once with Huffman and "
                      "once with LZW, and both sizes are reported in bits."))
    message = st.session_state["message"]

    with st.container(key="action-compress"):
        pressed = st.button("Compress with Huffman and LZW", key="do_compress",
                            type="primary")
    if pressed:
        if not message:
            st.warning("The message is empty. Load a sentence in the Transmitter tab.")
        else:
            compress_message(message)

    compressed = st.session_state["compressed"]
    if not compressed:
        st.info("Press the button to compress the current message.")
        return

    original_bits = len(message.encode("utf-8")) * 8
    columns = st.columns(len(compressed) + 1)
    columns[0].metric("Before coding", "%d bits" % original_bits)
    for index, (name, entry) in enumerate(compressed.items(), start=1):
        difference = entry["nbits"] - original_bits
        columns[index].metric(
            "%s coded" % name, "%d bits" % entry["nbits"],
            "%+d bits (%.2fx)" % (difference, entry["info"]["ratio"]),
            delta_color="inverse")   # fewer bits is better, so red means it grew

    rows = []
    for name, entry in compressed.items():
        info = entry["info"]
        rows.append({
            "method": name,
            "total bits": entry["nbits"],
            "table / header bits": info["header_bits"],
            "payload bits": info["payload_bits"],
            "ratio": round(info["ratio"], 3),
            "file bytes": info["file_bytes"],
            "padding bits": info["padding_bits"],
        })
    show(ui.section("Sizes"))
    show(ui.table(pd.DataFrame(rows)))
    st.caption("Every size is the whole frame: magic, lengths, the coding table "
               "and the payload.")

    data = message.encode("utf-8")
    if data:
        frequencies = {byte: data.count(byte) for byte in set(data)}
        tree = huffman.build_tree(frequencies)
        lengths = huffman.code_lengths(tree)
        codes = huffman.canonical_codes(lengths)
        table = [{
            "byte": byte,
            "character": repr(bytes([byte]).decode("utf-8", errors="replace")),
            "frequency": frequencies[byte],
            "code": codes[byte],
            "bits": lengths[byte],
        } for byte in sorted(codes, key=lambda b: (lengths[b], b))]
        show(ui.section("The Huffman code table"))
        show(ui.table(pd.DataFrame(table)))
        st.caption("This table is what travels in the header: one byte for the "
                   "symbol and one byte for the code length, so 16 bits per "
                   "distinct character. Both sides derive the codes from the "
                   "lengths, which is why the codes themselves are not sent.")

    show(ui.section("Streams", "Download a coded stream"))
    stream_columns = st.columns(len(compressed))
    for column, (name, entry) in zip(stream_columns, compressed.items()):
        column.download_button("Download the %s stream" % name,
                               data=entry["stream"],
                               file_name="message.%s.bin" % name.lower(),
                               mime="application/octet-stream",
                               key="download_%s" % name)


# --------------------------------------------------------------------------
# Tab 4: Channel
# --------------------------------------------------------------------------
def tab_channel():
    show(ui.page_head("Step 3 of 5", "Channel simulation",
                      "A share of the bits is flipped on the way to the receiver."))
    if not st.session_state["compressed"]:
        st.info("Compress the message first, in the Compression tab.")
        return

    with st.container(border=True):
        rate = st.slider("Share of bits flipped", min_value=0.0, max_value=0.10,
                         value=0.01, step=0.001, format="%.3f",
                         key="rate_slider",
                         help="0.01 flips one bit in a hundred.")
        seed = st.number_input("Random seed", min_value=0, max_value=99999, value=7,
                               step=1, key="seed_box",
                               help="The same seed always flips the same bits, so a "
                                    "result can be repeated.")

        if rate > 0:
            st.write("That is about **1 bit in %d**." % round(1 / rate))
        else:
            st.write("A rate of zero leaves the stream untouched.")
        st.caption("Try 0.001 (one bit in a thousand): the stream still decodes but "
                   "the text comes back wrong. At 0.01 (one in a hundred) the header "
                   "itself is usually hit, and the receiver reports a clean failure.")

        if st.button("Send through the channel", key="do_send", type="primary"):
            send_through_channel(rate, int(seed))

    damaged = st.session_state["damaged"]
    if not damaged:
        st.info("Press the button to damage the compressed streams.")
        return

    rows = []
    for name, entry in damaged.items():
        rows.append({
            "method": name,
            "stream bits": entry["total_bits"],
            "bits flipped": len(entry["positions"]),
            "actual rate": round(len(entry["positions"]) / entry["total_bits"], 5)
            if entry["total_bits"] else 0.0,
        })
    show(ui.section("What came out of the channel"))
    show(ui.table(pd.DataFrame(rows)))
    st.caption("The damaged streams are ready. Open the Receiver tab.")


# --------------------------------------------------------------------------
# Tab 5: Receiver
# --------------------------------------------------------------------------
def tab_receiver():
    show(ui.page_head("Step 4 of 5", "Receiver",
                      "The damaged stream is decoded and shown next to the "
                      "original, with an error report."))
    if not st.session_state["damaged"]:
        st.info("Send the message through the channel first.")
        return

    with st.container(key="action-decode"):
        pressed = st.button("Decode the received stream", key="do_decode",
                            type="primary")
    if pressed:
        decode_damaged()

    reports = st.session_state["reports"]
    if not reports:
        st.info("Press the button to decode what came through.")
        return

    original = st.session_state["message"]
    original_bytes = original.encode("utf-8")

    for name, report in reports.items():
        decoded = report["decoded"]
        entry = st.session_state["damaged"][name]
        received_text = decoded.decode("utf-8", errors="replace")
        intact = report["status"] == "DECODED" and decoded == original_bytes

        show(ui.section("%s stream" % name))
        with st.container(border=True):
            left, right = st.columns(2, gap="large")
            with left:
                show(ui.panel(original, "Original", ("sent", "plain")))
            with right:
                show(ui.panel(received_text if received_text else "(nothing decoded)",
                              "Received",
                              ("intact", "ok") if intact else ("damaged", "bad"),
                              tone="dl-panel-ok" if intact else "dl-panel-bad"))

            col1, col2, col3 = st.columns(3)
            col1.metric("Bits changed", len(entry["positions"]))
            col2.metric("Decoded", report["status"])
            col3.metric("Matches original", "YES" if decoded == original_bytes else "NO")

            if report["status"] == "DECODED":
                if decoded == original_bytes:
                    st.success("The sentence came through intact.")
                else:
                    position = receiver.first_difference(decoded, original_bytes)
                    st.error("The sentence was damaged. %d of %d bytes came back, and "
                             "the first wrong byte is at position %d."
                             % (len(decoded), len(original_bytes), position))
            else:
                st.error("The stream could not be decoded: %s" % report["reason"])
                st.caption("This is the clean failure the receiver is supposed to "
                           "report: no exception escaped, and the reason is recorded.")

            with st.expander("Full receiver report"):
                st.write({
                    "method": report["method"],
                    "status": report["status"],
                    "reason": report["reason"],
                    "bytes decoded": len(decoded),
                    "bytes expected": report["original_len"],
                    "bits flipped by the channel": len(entry["positions"]),
                    "error rate": entry["rate"],
                    "seed": entry["seed"],
                })


# --------------------------------------------------------------------------
# Tab 6: Results
# --------------------------------------------------------------------------
def results_table():
    """Sizes for every test sentence, from the real coders."""
    rows = []
    for label, text in sentences.SENTENCES:
        data = text.encode("utf-8")
        row = {"sentence": label, "chars": len(text), "bytes": len(data),
               "before (bits)": len(data) * 8}
        for method in (frame.METHOD_HUFFMAN, frame.METHOD_LZW):
            _, nbits, info = transmitter.compress(text, method)
            name = frame.METHOD_NAMES[method]
            row["%s (bits)" % name] = nbits
            row["%s ratio" % name] = round(len(data) * 8 / nbits, 2)
            row["%s table (bits)" % name] = info["header_bits"]
        rows.append(row)
    return pd.DataFrame(rows)


def outcome_table(rates=(0.0, 0.001, 0.005, 0.01, 0.05)):
    """What the receiver gets back at each flip rate."""
    rows = []
    for label, text in sentences.SENTENCES:
        for method in (frame.METHOD_HUFFMAN, frame.METHOD_LZW):
            name = frame.METHOD_NAMES[method]
            stream, nbits, _ = transmitter.compress(text, method)
            for rate in rates:
                damaged, positions = channel.flip_bits(stream, rate, seed=7)
                report = receiver.decode_stream(damaged)
                rows.append({
                    "sentence": label,
                    "method": name,
                    "flip rate": "1 in %d" % round(1 / rate) if rate else "none",
                    "bits flipped": len(positions),
                    "status": report["status"],
                    "matches": report["decoded"] == text.encode("utf-8"),
                })
    return pd.DataFrame(rows)


def ratio_by_length(lengths=(25, 50, 100, 200, 400, 800, 1200)):
    """Compression ratio of the same passage cut to different lengths."""
    xs, huffman, lzw = [], [], []
    for limit in lengths:
        text = sentences.truncate_at_word(sentences.LONG, limit)
        bits = len(text.encode("utf-8")) * 8
        xs.append(len(text))
        for method, bucket in ((frame.METHOD_HUFFMAN, huffman),
                               (frame.METHOD_LZW, lzw)):
            _, nbits, _ = transmitter.compress(text, method)
            bucket.append(bits / nbits)
    return xs, huffman, lzw


def chart_setup(theme):
    """Theme the figures and hand back the series colours."""
    style = ui.chart_style(theme)
    series = style.pop("series")
    plt.rcParams.update(style)
    return series


def tab_results(theme):
    show(ui.page_head("Step 5 of 5", "Results",
                      "The measurements over the standard sentences, produced by "
                      "the same coders the other tabs use."))

    with st.container(key="action-results"):
        pressed = st.button("Run the measurements", key="do_results",
                            type="primary")
    if pressed:
        st.session_state["results"] = {
            "sizes": results_table(),
            "outcomes": outcome_table(),
        }

    results = st.session_state["results"]
    if not results:
        st.info("Press the button to run the measurements.")
        return

    sizes = results["sizes"]
    outcomes = results["outcomes"]
    series = chart_setup(theme)

    show(ui.section("Size before and after coding"))
    show(ui.table(sizes))

    figure, axis = plt.subplots(figsize=(9, 3.6))
    positions = range(len(sizes))
    width = 0.27
    axis.bar([p - width for p in positions], sizes["before (bits)"], width,
             label="before coding", color=series[0])
    axis.bar(list(positions), sizes["Huffman (bits)"], width, label="Huffman",
             color=series[1])
    axis.bar([p + width for p in positions], sizes["LZW (bits)"], width, label="LZW",
             color=series[2])
    axis.set_xticks(list(positions))
    axis.set_xticklabels(sizes["sentence"], fontsize=8)
    axis.set_ylabel("bits")
    axis.set_title("Bits before and after coding (header and table included)",
                   loc="left")
    axis.legend(fontsize=8)
    axis.set_axisbelow(True)
    figure.tight_layout()
    st.pyplot(figure)
    plt.close(figure)

    show(ui.section("The same passage cut shorter",
                    "Ratio against length, 1.0 means no change"))
    figure, axis = plt.subplots(figsize=(9, 3.2))
    lengths, huffman_ratios, lzw_ratios = ratio_by_length()
    axis.plot(lengths, huffman_ratios, marker="o", label="Huffman", color=series[1])
    axis.plot(lengths, lzw_ratios, marker="o", label="LZW", color=series[2])
    axis.axhline(1.0, color=series[0], linewidth=1, linestyle="--")
    axis.set_xlabel("message length (characters)")
    axis.set_ylabel("compression ratio")
    axis.set_title("The same passage cut shorter: ratio against length",
                   loc="left")
    axis.legend(fontsize=8)
    axis.set_axisbelow(True)
    figure.tight_layout()
    st.pyplot(figure)
    plt.close(figure)

    show(ui.section("What the channel does"))
    show(ui.table(outcomes))

    figure, axis = plt.subplots(figsize=(9, 3.6))
    for index, method in enumerate(("Huffman", "LZW"), start=1):
        subset = outcomes[(outcomes["method"] == method) &
                          (outcomes["sentence"] == "long")]
        axis.plot(subset["bits flipped"], subset["matches"].astype(int),
                  marker="o", label=method, color=series[index])
    axis.set_xlabel("bits flipped in the stream")
    axis.set_ylabel("sentence survived (1 = yes)")
    axis.set_title("The long sentence: does it survive at each flip rate?",
                   loc="left")
    axis.set_yticks([0, 1])
    axis.legend(fontsize=8)
    axis.set_axisbelow(True)
    figure.tight_layout()
    st.pyplot(figure)
    plt.close(figure)

    st.download_button("Download the table as CSV",
                       data=sizes.to_csv(index=False).encode("utf-8"),
                       file_name="datalink_measurements.csv",
                       mime="text/csv",
                       key="download_csv")


# --------------------------------------------------------------------------
def main():
    init_state()

    theme = st.session_state.get("dl_theme")
    if theme not in ui.TOKENS:
        theme = ui.LIGHT
    show(ui.css(theme))

    with st.container(key="dl_topbar"):
        left, right = st.columns([3, 1], vertical_alignment="center")
        with left:
            show(ui.brand())
        with right:
            with st.container(key="dl_theme_switch"):
                choice = st.pills("Theme", [ui.LIGHT, ui.DARK], default=theme,
                                  key="dl_theme", label_visibility="collapsed")
    theme = choice or theme

    tabs = st.tabs(["Home", "1. Transmitter", "2. Compression",
                    "3. Channel Simulation", "4. Receiver", "5. Results"])
    with tabs[0]:
        tab_home()
    with tabs[1]:
        tab_transmitter()
    with tabs[2]:
        tab_compression()
    with tabs[3]:
        tab_channel()
    with tabs[4]:
        tab_receiver()
    with tabs[5]:
        tab_results(theme)


main()
