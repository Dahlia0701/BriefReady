import re

from . import lexicon as lx

SENTENCE = re.compile(r"[.!?;\n]+(?=\s|$)|\n")
PIECE = re.compile(r",|\s+(?:but|however|though|although|lekin|magar)\s+|\s+(?:and|aur)\s+(?=(?:maybe|perhaps|we|i|please|also|no|not|don'?t|do not|if|possibly|shayad|the|it|you|(?:\w+ ){1,2}(?:is|are|will|should|must|needs?))\b)", re.I)


def _split(text: str, start: int, end: int, pattern: re.Pattern) -> list[tuple[int, int]]:
    parts, at = [], start
    for m in pattern.finditer(text, start, end):
        parts.append((at, m.start())); at = m.end()
    parts.append((at, end))
    return [p for p in parts if text[p[0]:p[1]].strip()]


def pieces_around(text: str, start: int):
    sentences = _split(text, 0, len(text), SENTENCE)
    sent = next((s for s in sentences if s[0] <= start < s[1]), (0, len(text)))
    pieces = _split(text, *sent, PIECE)
    index = next((i for i, p in enumerate(pieces) if p[0] <= start < p[1]), 0)
    return pieces, index


def _blank(text: str) -> str:
    text = text.replace("\u2019", "'")
    return lx.NEUTRAL.sub(lambda m: " " * len(m.group()), text)


def _read(before: str, after: str) -> str:
    before, after = _blank(before), _blank(after)
    if lx.LACKS.search(before) or lx.LACKS.match(after.strip()):
        return "lacks"
    if lx.DOUBT_BEFORE.search(before) or lx.DOUBT_AFTER.search(after):
        return "doubt"
    if lx.NEG_AFTER.search(after):
        return "refused"
    hits = list(lx.NEG_BEFORE.finditer(before))
    if hits:
        between = before[hits[-1].end():]
        if re.search(r"\band\b", between) and hits[-1].group().lower() in ("no", "without"):
            return "doubt"
        return "refused"
    return "plain"


def phrase_around(text: str, start: int, end: int) -> tuple[int, int]:
    pieces, i = pieces_around(text, start)
    a, b = pieces[i]
    first = i
    while first and len(text[a:start].split()) <= 3 and _read(text[a:start], text[end:b]) == "plain":
        first -= 1
        a = pieces[first][0]
    b = max(b, end)
    while a < b and text[a].isspace(): a += 1
    while b > a and text[b - 1].isspace(): b -= 1
    joined = re.match(r"(?:and|aur|but|or)\s+", text[a:start], re.I)
    if joined:
        a += joined.end()
    return (a, b) if b - a <= 140 else (start, end)


def read_meaning(text: str, start: int, end: int) -> str:
    pieces, i = pieces_around(text, start)
    a, b = pieces[i]
    result = _read(text[a:start], text[end:max(b, end)])
    if result != "plain" or i == 0:
        return result
    own = text[a:b]
    if len(own.split()) <= 6 and not lx.RESET.search(own):
        pa, pb = pieces[i - 1]
        previous = read_meaning(text, max(pa, pb - 1), pb)
        rest = text[a:pieces[-1][1]]
        if previous == "doubt":
            return "doubt"
        if previous == "refused":
            return "refused" if re.search(r"\b(?:or|nor)\b", rest, re.I) else "doubt"
    return "plain"
