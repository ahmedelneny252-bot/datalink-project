"""
The test sentences, kept in one place so the runner, the demo and the app all
measure the same texts.

Four required kinds: short, medium, long, and one with heavy repetition.  The
Arabic sentence is an extra test: the coders work on bytes, and a UTF-8 Arabic
character is two bytes, which is worth seeing in the numbers.
"""

SHORT = "Hello, world!"

MEDIUM = "The quick brown fox jumps over the lazy dog."

LONG = (
    "Information theory studies the quantification, storage and communication of "
    "information. A source coder removes redundancy from the message before transmission, "
    "while a channel coder adds controlled redundancy so that the receiver can detect and "
    "correct the damage that the channel introduces on the way. The two jobs pull in "
    "opposite directions, and that tension is the heart of the subject: the source coder "
    "tries to make the message as short as it can be, and the channel coder has to give "
    "some of that length back as structure the receiver can check. A compressor therefore "
    "makes a channel's errors worse, because the redundancy it removes was the very thing "
    "that would have let the receiver notice that something had gone wrong. This project "
    "measures both halves of that statement: how much shorter the message becomes, and "
    "what happens to it when the shortened message is damaged."
)

REPETITIVE = (
    "The signal is compressed before it is sent, and the compressed signal is smaller than "
    "the signal that was compressed. The receiver takes the compressed signal and "
    "decompresses it, and the decompressed signal is the signal that was compressed before "
    "it was sent. Compression makes the signal smaller; decompression makes it the signal "
    "again."
)

ARABIC = (
    "نظرية المعلومات تدرس تخزين المعلومات ونقلها، والضغط يزيل التكرار من الرسالة قبل الإرسال."
)

SENTENCES = [
    ("short", SHORT),
    ("medium", MEDIUM),
    ("long", LONG),
    ("repetitive", REPETITIVE),
    ("arabic (extra)", ARABIC),
]


def truncate_at_word(text, limit):
    """Cut `text` to at most `limit` characters, ending at a word boundary."""
    if len(text) <= limit:
        return text
    cut = text[:limit]
    space = cut.rfind(" ")
    return cut[:space] if space > limit // 2 else cut
