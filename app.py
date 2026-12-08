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

import base64
import io
import math
import os
import urllib.parse
from collections import Counter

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
# Tab 1: Home - one dashboard, every figure measured by the coders below
# --------------------------------------------------------------------------
HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS_DIR = os.path.join(HERE, "results")

RATES = (0.0, 0.001, 0.005, 0.01, 0.05)
DEFAULT_RATE = 0.01
DEFAULT_SEED = 7
WINDOW_BITS = 64

ICONS = {
    "grid": '<rect x="3" y="3" width="7" height="7" rx="1.6"/>'
            '<rect x="14" y="3" width="7" height="7" rx="1.6"/>'
            '<rect x="3" y="14" width="7" height="7" rx="1.6"/>'
            '<rect x="14" y="14" width="7" height="7" rx="1.6"/>',
    "send": '<path d="M4 12l16-8-6 16-3-6-7-2z"/>',
    "wave": '<path d="M3 12h2.5l2-6 3 12 3-9 2 3H21"/>',
    "split": '<path d="M6 4v5a4 4 0 004 4h7"/><path d="M14 10l3 3-3 3"/>'
             '<path d="M6 20v-5"/>',
    "check": '<circle cx="12" cy="12" r="8"/><path d="M8.5 12.6l2.4 2.4 4.6-5.1"/>',
    "sliders": '<path d="M4 7h9M19 7h1M4 17h4M14 17h6"/>'
               '<circle cx="15.5" cy="7" r="2"/><circle cx="10" cy="17" r="2"/>',
}


def shipped(name):
    """One of the CSV files written by run_measurements.py, as a DataFrame."""
    return pd.read_csv(os.path.join(RESULTS_DIR, name))


@st.cache_data(show_spinner=False)
def channel_sweep():
    """Every test sentence, both coders, every flip rate, decoded and compared."""
    rows = []
    for label, text in sentences.SENTENCES:
        data = text.encode("utf-8")
        for method in (frame.METHOD_HUFFMAN, frame.METHOD_LZW):
            stream, nbits, _ = transmitter.compress(text, method)
            for rate in RATES:
                damaged, positions = channel.flip_bits(stream, rate, DEFAULT_SEED)
                report = receiver.decode_stream(damaged)
                rows.append({
                    "sentence": label,
                    "method": frame.METHOD_NAMES[method],
                    "rate": rate,
                    "frame_bits": nbits,
                    "bits_flipped": len(positions),
                    "status": report["status"],
                    "reason": report["reason"] or "",
                    "matches": report["decoded"] == data,
                })
    return pd.DataFrame(rows)


def palette(theme):
    """The colours the dashboard draws with, taken from the theme."""
    chart = ui.CHART[theme]
    return {
        "a": chart["dash"][0],          # Huffman
        "b": chart["dash"][1],          # LZW
        "c": chart["dash"][2],          # channel
        "ok": chart["dash"][3],
        "bad": chart["dash"][4],
        "text": chart["text"],
        "muted": chart["muted"],
        "grid": chart["grid"],
        "surface": chart["axes"],
    }


def figure_uri(figure, dpi=200):
    buffer = io.BytesIO()
    figure.savefig(buffer, format="png", dpi=dpi, transparent=True, pad_inches=0)
    plt.close(figure)
    return ("data:image/png;base64,"
            + base64.b64encode(buffer.getvalue()).decode("ascii"))


def icon_uri(name, color, size=13):
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
           'viewBox="0 0 24 24" fill="none" stroke="%s" stroke-width="1.8" '
           'stroke-linecap="round" stroke-linejoin="round">%s</svg>'
           % (size, size, color, ICONS[name]))
    return "data:image/svg+xml;utf8," + urllib.parse.quote(svg)


def picture(desktop, phone):
    """Two renders of one chart: CSS shows the phone one below 560px."""
    return ('<div class="dl-shot desk" style="background-image:url(\'%s\')"></div>'
            '<div class="dl-shot phone" style="background-image:url(\'%s\')"></div>'
            % (desktop, phone))


def spark_uri(values, color, width=0.90, height=0.27):
    """A small trend line for a KPI card."""
    figure, axis = plt.subplots(figsize=(width, height))
    xs = list(range(len(values)))
    axis.plot(xs, values, color=color, linewidth=1.4, solid_capstyle="round")
    axis.fill_between(xs, values, min(values), color=color, alpha=0.20, linewidth=0)
    axis.set_axis_off()
    axis.margins(x=0.05, y=0.28)
    figure.subplots_adjust(left=0, right=1, bottom=0, top=1)
    return figure_uri(figure)


def _frame(axis, pal, labels=None, label_size=6.4, grid_axis="y"):
    for side in ("top", "right"):
        axis.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        axis.spines[side].set_color(pal["grid"])
    axis.grid(axis=grid_axis, color=pal["grid"], linewidth=0.6)
    axis.set_axisbelow(True)
    axis.tick_params(colors=pal["muted"], labelsize=label_size, length=2)
    if labels is not None:
        axis.set_xticks(list(range(len(labels))))
        axis.set_xticklabels(labels)


def trend_uri(xs, series, colors, pal, compact=False):
    """Two series over a shared x axis, with the break-even line at 1.0."""
    if compact:
        figure, axis = plt.subplots(figsize=(3.72, 1.24), dpi=100)
        size, step = 7.4, 2
    else:
        figure, axis = plt.subplots(figsize=(5.0, 1.42))
        size, step = 6.4, 1
    low = min(min(values) for values in series)
    for values, color in zip(series, colors):
        axis.plot(xs, values, color=color, linewidth=1.6, marker="o",
                  markersize=2.2, markeredgewidth=0)
        axis.fill_between(xs, values, low, color=color, alpha=0.12, linewidth=0)
    axis.axhline(1.0, color=pal["muted"], linewidth=0.8,
                 linestyle=(0, (4, 3)), alpha=0.85)
    shown = list(range(0, len(xs), step))
    if shown[-1] != len(xs) - 1:
        shown.append(len(xs) - 1)
    axis.set_xticks([xs[index] for index in shown])
    axis.set_xticklabels(["{:,}".format(int(xs[index])) for index in shown])
    _frame(axis, pal, label_size=size)
    axis.margins(x=0.02, y=0.16)
    figure.subplots_adjust(left=0.085, right=0.995, bottom=0.19, top=0.97)
    return figure_uri(figure)


def donut_uri(parts, colors, center, caption, pal, compact=False):
    if compact:
        figure, axis = plt.subplots(figsize=(1.64, 1.02), dpi=100)
        big, small, width = 11.5, 5.6, 0.30
    else:
        figure, axis = plt.subplots(figsize=(2.45, 1.30))
        big, small, width = 15, 5.8, 0.30
    axis.pie(parts, colors=colors, startangle=90, counterclock=False,
             wedgeprops=dict(width=width, edgecolor=pal["surface"], linewidth=1.6))
    axis.text(0, 0.12, center, ha="center", va="center", fontsize=big,
              fontweight="bold", color=pal["text"])
    axis.text(0, -0.20, caption, ha="center", va="center", fontsize=small,
              color=pal["muted"])
    axis.set_aspect("equal")
    figure.subplots_adjust(left=0.02, right=0.98, bottom=0.02, top=0.98)
    return figure_uri(figure)


def radar_uri(labels, series, colors, pal, compact=False):
    if compact:
        figure = plt.figure(figsize=(1.64, 1.20), dpi=100)
        size, margin = 5.8, (0.15, 0.85, 0.12, 0.87)
    else:
        figure = plt.figure(figsize=(2.52, 1.58))
        size, margin = 5.8, (0.15, 0.85, 0.13, 0.86)
    angles = [index / float(len(labels)) * 2 * math.pi
              for index in range(len(labels))]
    closed = angles + angles[:1]
    top = max(max(values) for values in series) * 1.15
    axis = figure.add_subplot(111, polar=True)
    axis.set_theta_offset(math.pi / 2)
    axis.set_theta_direction(-1)
    axis.set_xticks(angles)
    axis.set_xticklabels(labels, fontsize=size, color=pal["muted"])
    axis.tick_params(axis="x", pad=0)
    axis.set_yticklabels([])
    axis.set_ylim(0, top)
    axis.grid(color=pal["grid"], linewidth=0.6)
    axis.spines["polar"].set_color(pal["grid"])
    for values, color in zip(series, colors):
        data = list(values) + [values[0]]
        axis.plot(closed, data, color=color, linewidth=1.4)
        axis.fill(closed, data, color=color, alpha=0.16)
    left, right, bottom, upper = margin
    figure.subplots_adjust(left=left, right=right, bottom=bottom, top=upper)
    return figure_uri(figure)


def bars_uri(labels, series, colors, pal, compact=False):
    """Grouped bars: one group per label, one bar per series."""
    if compact:
        figure, axis = plt.subplots(figsize=(1.64, 0.98), dpi=100)
        size = 5.0
    else:
        figure, axis = plt.subplots(figsize=(3.30, 1.02))
        size = 6.2
    positions = list(range(len(labels)))
    width = 0.34
    for index, (values, color) in enumerate(zip(series, colors)):
        offset = (index - (len(series) - 1) / 2.0) * width
        axis.bar([p + offset for p in positions], values, width * 0.86,
                 color=color, linewidth=0, alpha=0.95)
    _frame(axis, pal, labels, label_size=size)
    axis.margins(x=0.07, y=0.16)
    figure.subplots_adjust(left=0.105, right=0.99, bottom=0.20, top=0.96)
    return figure_uri(figure)


def wave_uri(counts, bar_color, line_color, pal, compact=False):
    """Bits flipped in each window along the frame, with the running trend."""
    if compact:
        figure, axis = plt.subplots(figsize=(1.64, 0.98), dpi=100)
        size = 6.0
    else:
        figure, axis = plt.subplots(figsize=(3.30, 1.02))
        size = 6.2
    xs = list(range(len(counts)))
    axis.bar(xs, counts, width=0.66, color=bar_color, linewidth=0, alpha=0.5)
    window = max(2, len(counts) // 6)
    smooth = []
    for index in range(len(counts)):
        low = max(0, index - window // 2)
        chunk = counts[low:low + window]
        smooth.append(sum(chunk) / float(len(chunk)))
    axis.plot(xs, smooth, color=line_color, linewidth=1.4)
    _frame(axis, pal, label_size=size)
    axis.set_xticks([])
    axis.margins(x=0.01, y=0.18)
    figure.subplots_adjust(left=0.085, right=0.995, bottom=0.10, top=0.96)
    return figure_uri(figure)


def short_label(label):
    """The sentence labels, cut to what fits around the radar."""
    return label.replace(" (extra)", "").replace("repetitive", "repeat")


def home_data():
    """Every figure the Home dashboard shows, measured by the coders."""
    message = st.session_state["message"]
    data = message.encode("utf-8")
    original_bits = len(data) * 8

    coded = {}
    for method in (frame.METHOD_HUFFMAN, frame.METHOD_LZW):
        stream, nbits, info = transmitter.compress(message, method)
        coded[frame.METHOD_NAMES[method]] = {
            "stream": stream, "nbits": nbits, "info": info}

    frequencies = Counter(data)
    entropy = huffman.entropy(frequencies) if data else 0.0
    if data:
        lengths = huffman.code_lengths(huffman.build_tree(frequencies))
        average_length = sum(lengths[byte] * count
                             for byte, count in frequencies.items()) / len(data)
    else:
        average_length = 0.0

    huffman_stream = coded["Huffman"]["stream"]
    flips_by_rate = []
    for rate in RATES:
        _, positions = channel.flip_bits(huffman_stream, rate, DEFAULT_SEED)
        flips_by_rate.append(len(positions))

    _, positions = channel.flip_bits(huffman_stream, DEFAULT_RATE, DEFAULT_SEED)
    windows = max(1, (len(huffman_stream) * 8 + WINDOW_BITS - 1) // WINDOW_BITS)
    window_counts = [0] * windows
    for position in positions:
        window_counts[position // WINDOW_BITS] += 1

    sizes = shipped("measurements.csv")
    sweep = channel_sweep()
    decoded = sweep["status"] == "DECODED"
    frame_errors = sweep["reason"].str.startswith("frame:")

    return {
        "chars": len(message),
        "bytes": len(data),
        "original_bits": original_bits,
        "coded": coded,
        "entropy": entropy,
        "average_length": average_length,
        "flips_by_rate": flips_by_rate,
        "flips_now": len(positions),
        "window_counts": window_counts,
        "sizes": sizes,
        "labels": [short_label(label) for label, _ in sentences.SENTENCES],
        "runs": int(len(sweep)),
        "intact": int((decoded & sweep["matches"]).sum()),
        "wrong": int((decoded & ~sweep["matches"]).sum()),
        "rejected_header": int((~decoded & frame_errors).sum()),
        "rejected_payload": int((~decoded & ~frame_errors).sum()),
    }


def _kpi(icon, label, value, unit, foot, spark):
    unit_html = ('<span class="dl-kpi-unit">%s</span>' % ui.esc(unit)) if unit else ""
    return (
        '<div class="dl-kpi">'
        '<div class="dl-kpi-top">'
        '<span class="dl-kpi-ico"><img src="%s" width="11" height="11" alt=""></span>'
        '<span class="dl-kpi-label">%s</span></div>'
        '<div class="dl-kpi-row"><div class="dl-kpi-value">%s%s</div>'
        '<img class="dl-spark" src="%s" alt=""></div>'
        '<div class="dl-kpi-foot">%s</div>'
        '</div>'
    ) % (icon, ui.esc(label), ui.esc(value), unit_html, spark, foot)


def _legend(items):
    return "".join('<span class="dl-lg"><i style="background:%s"></i>%s</span>'
                   % (color, ui.esc(label)) for label, color in items)


def _panel(title, subtitle, body, legend=""):
    return (
        '<div class="dl-dp">'
        '<div class="dl-dp-head"><div><div class="dl-dp-title">%s</div>'
        '<div class="dl-dp-sub">%s</div></div>'
        '<div class="dl-legend">%s</div></div>'
        '%s</div>'
    ) % (ui.esc(title), subtitle, legend, body)


def home_html(data, theme):
    pal = palette(theme)
    tokens = ui.TOKENS[theme]
    sizes = data["sizes"]
    coded = data["coded"]
    huffman, lzw = coded["Huffman"], coded["LZW"]

    huffman_bits = sizes["huffman_bits"].tolist()
    lzw_bits = sizes["lzw_bits"].tolist()
    huffman_ratio = sizes["huffman_ratio"].tolist()
    lzw_ratio = sizes["lzw_ratio"].tolist()
    labels = data["labels"]
    ratios = huffman_ratio + lzw_ratio

    # --- KPI cards ---------------------------------------------------------
    kpis = "".join([
        _kpi(icon_uri("send", tokens["accent"]), "Huffman coded",
             "{:,}".format(huffman["nbits"]), "bits",
             "vs {:,} raw &middot; ratio <b>{:.2f}x</b> &middot; table {:,} b"
             .format(data["original_bits"], huffman["info"]["ratio"],
                     huffman["info"]["header_bits"]),
             spark_uri(huffman_bits, pal["a"])),
        _kpi(icon_uri("wave", tokens["accent"]), "LZW coded",
             "{:,}".format(lzw["nbits"]), "bits",
             "vs {:,} raw &middot; ratio <b>{:.2f}x</b> &middot; no table sent"
             .format(data["original_bits"], lzw["info"]["ratio"]),
             spark_uri(lzw_bits, pal["b"])),
        _kpi(icon_uri("split", tokens["accent"]), "Bits flipped",
             "{:,}".format(data["flips_now"]), "",
             "1 in 100 &middot; seed {:,} &middot; frame of {:,} bits"
             .format(DEFAULT_SEED, huffman["nbits"]),
             spark_uri(data["flips_by_rate"], pal["c"])),
        _kpi(icon_uri("check", tokens["accent"]), "Source entropy",
             "{:.2f}".format(data["entropy"]), "b/byte",
             "Huffman averages <b>{:.2f}</b> bits per byte here"
             .format(data["average_length"]),
             spark_uri(sizes["entropy"].tolist(), pal["ok"])),
    ])

    # --- row two -----------------------------------------------------------
    sweep_table = shipped("length_sweep.csv")
    trend_x = sweep_table["chars"].tolist()
    trend_series = [sweep_table["huffman_ratio"].tolist(),
                    sweep_table["lzw_ratio"].tolist()]
    trend = picture(trend_uri(trend_x, trend_series, [pal["a"], pal["b"]], pal),
                    trend_uri(trend_x, trend_series, [pal["a"], pal["b"]], pal,
                              compact=True))
    trend_panel = _panel(
        "Compression ratio vs length",
        "long passage cut to {:,} to {:,} chars &middot; 1.0 is break even"
        .format(int(sweep_table["chars"].min()), int(sweep_table["chars"].max())),
        '<div class="dl-plot dl-plot-lg">%s</div>' % trend,
        _legend([("Huffman", pal["a"]), ("LZW", pal["b"])]))

    intact_pct = 100.0 * data["intact"] / data["runs"]
    donut_parts = [data["intact"], data["wrong"],
                   data["rejected_header"] + data["rejected_payload"]]
    donut_colors = [pal["ok"], pal["c"], pal["bad"]]
    donut_center = "{:.0f}%".format(intact_pct)
    donut = picture(
        donut_uri(donut_parts, donut_colors, donut_center, "INTACT RUNS", pal),
        donut_uri(donut_parts, donut_colors, donut_center, "INTACT RUNS", pal,
                  compact=True))
    donut_panel = _panel(
        "Receiver outcome",
        "{:,} runs &middot; 5 sentences, 2 coders, 5 rates".format(data["runs"]),
        '<div class="dl-plot dl-plot-lg">%s</div>'
        '<div class="dl-donut-legend">'
        '<div class="dl-dl"><b><i style="background:%s"></i>Intact</b><span>%d</span></div>'
        '<div class="dl-dl"><b><i style="background:%s"></i>Wrong</b><span>%d</span></div>'
        '<div class="dl-dl"><b><i style="background:%s"></i>Rejected</b><span>%d</span></div>'
        '</div>' % (donut, pal["ok"], data["intact"], pal["c"], data["wrong"],
                    pal["bad"], data["rejected_header"] + data["rejected_payload"]))

    radar = picture(
        radar_uri(labels, [huffman_ratio, lzw_ratio], [pal["a"], pal["b"]], pal),
        radar_uri(labels, [huffman_ratio, lzw_ratio], [pal["a"], pal["b"]], pal,
                  compact=True))
    radar_panel = _panel(
        "Ratio by sentence",
        "outer edge {:.2f}x".format(max(ratios)),
        '<div class="dl-plot dl-plot-lg">%s</div>' % radar,
        _legend([("Huffman", pal["a"]), ("LZW", pal["b"])]))

    # --- row three ---------------------------------------------------------
    bars = picture(
        bars_uri(labels, [huffman_bits, lzw_bits], [pal["a"], pal["b"]], pal),
        bars_uri(labels, [huffman_bits, lzw_bits], [pal["a"], pal["b"]], pal,
                 compact=True))
    bars_panel = _panel(
        "Coded size per sentence",
        "whole frame in bits, table included",
        '<div class="dl-plot dl-plot-sm">%s</div>' % bars,
        _legend([("Huffman", pal["a"]), ("LZW", pal["b"])]))

    wave = picture(
        wave_uri(data["window_counts"], pal["b"], pal["a"], pal),
        wave_uri(data["window_counts"], pal["b"], pal["a"], pal, compact=True))
    wave_panel = _panel(
        "Damage along the frame",
        "flips per {}-bit window, Huffman frame, 1 in 100".format(WINDOW_BITS),
        '<div class="dl-plot dl-plot-sm">%s</div>' % wave,
        _legend([("flips", pal["b"]), ("trend", pal["a"])]))

    rows = [
        ("Intact", data["intact"], pal["ok"]),
        ("Decoded, wrong bytes", data["wrong"], pal["c"]),
        ("Rejected: header check", data["rejected_header"], pal["bad"]),
        ("Rejected: payload", data["rejected_payload"], pal["muted"]),
    ]
    row_html = []
    for label, count, color in rows:
        width = 100.0 * count / data["runs"]
        row_html.append(
            '<div class="dl-rrow"><div class="dl-rtop">'
            '<span class="dl-rlabel">%s</span>'
            '<span class="dl-rvalue">%d</span></div>'
            '<div class="dl-bar"><span style="width:%.1f%%;background:%s"></span></div>'
            '</div>' % (ui.esc(label), count, width, color))
    list_panel = _panel(
        "Receiver report",
        "counts out of {:,} runs".format(data["runs"]),
        '<div class="dl-rows">%s</div>' % "".join(row_html))

    # --- footer ------------------------------------------------------------
    steps_html = "".join(
        '<div class="dl-fstep"><b>%02d</b><span>%s</span><em>%s</em></div>'
        % (index, ui.esc(title), ui.esc(body))
        for index, (title, body) in enumerate([
            ("Transmitter", "type a sentence or load a .txt"),
            ("Compression", "Huffman and LZW, sizes in bits"),
            ("Channel", "a share of the bits is flipped"),
            ("Receiver", "decode, compare, report"),
            ("Results", "the whole sweep, as charts"),
        ], start=1))

    footer = (
        '<div class="dl-dash-foot">'
        '<div class="dl-flow"><div class="dl-flow-title">How a message travels</div>'
        '<div class="dl-flow-steps">%s</div></div>'
        '<div class="dl-dash-note">'
        '<div class="t">The Huffman table travels with the data</div>'
        '<div class="b">It is sent in every frame header, 16 bits per distinct '
        'character, and counted in every size above. On a short sentence the table is '
        'bigger than the saving, so the message grows. LZW sends no table at all.</div>'
        '<div class="t" style="margin-top:8px">Compression hides the damage</div>'
        '<div class="b">A flipped bit inside a variable length code moves the reader, '
        'so a damaged stream fails a header or payload check instead of decoding to '
        'something plausible.</div></div>'
        '</div>' % steps_html)

    rail_icons = "".join(
        '<div class="dl-rail-btn%s"><img src="%s" width="14" height="14" alt=""></div>'
        % (" on" if name == "grid" else "",
           icon_uri(name, tokens["accent"] if name == "grid" else tokens["muted"]))
        for name in ("grid", "send", "wave", "split", "check"))

    return (
        '<div class="dl-dash">'
        '<div class="dl-dash-band">'
        '<div><div class="dl-dash-title">DataLink analytics</div>'
        '<div class="dl-dash-sub">Compressed, sent over a channel that damages it on '
        'purpose, decoded by a receiver that reports what survived. Every figure '
        'below is measured by this app.</div></div>'
        '<div class="dl-dash-chips">'
        '<span class="dl-dash-chip live"><span class="dl-dot"></span>%s runs measured</span>'
        '<span class="dl-dash-chip">%s chars &middot; %s bytes</span>'
        '<span class="dl-dash-chip">1 in 100</span>'
        '</div></div>'
        '<div class="dl-dash-body">'
        '<div class="dl-rail">%s<div class="dl-rail-gap"></div>'
        '<div class="dl-rail-btn"><img src="%s" width="14" height="14" alt=""></div></div>'
        '<div class="dl-dash-main">'
        '<div class="dl-kpis">%s</div>'
        '<div class="dl-dash-row">%s%s%s</div>'
        '<div class="dl-dash-row3">%s%s%s</div>'
        '%s'
        '</div></div></div>'
    ) % ("{:,}".format(data["runs"]), "{:,}".format(data["chars"]),
         "{:,}".format(data["bytes"]), rail_icons,
         icon_uri("sliders", tokens["muted"]), kpis,
         trend_panel, donut_panel, radar_panel,
         bars_panel, wave_panel, list_panel, footer)


def tab_home(theme):
    show(home_html(home_data(), theme))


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
        tab_home(theme)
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
