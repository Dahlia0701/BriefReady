from ..models import Source

FOLD = {"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": "-"}


def normalise(text: str) -> tuple[str, list[int]]:
    out, where, space = [], [], True
    for i, ch in enumerate(text):
        if ch.isspace():
            if not space:
                out.append(" "); where.append(i)
            space = True
            continue
        if ch in "\u200b\u200e\u200f\ufeff":
            continue
        space = False
        low = FOLD.get(ch, ch).lower()
        for c in low:
            out.append(c); where.append(i)
    return "".join(out), where


def find_all(text: str, quote: str) -> list[tuple[int, int]]:
    hay, where = normalise(text)
    needle = normalise(quote)[0].strip().strip("\"'").strip()
    if len(needle) < 2:
        return []
    found, at = [], hay.find(needle)
    while at != -1:
        stop = at + len(needle)
        clean_left = at == 0 or not (hay[at - 1].isalnum() and needle[0].isalnum())
        clean_right = stop == len(hay) or not (hay[stop].isalnum() and needle[-1].isalnum())
        if clean_left and clean_right:
            found.append((where[at], where[stop - 1] + 1))
        at = hay.find(needle, at + 1)
    return found


def message_at(source: Source, start: int, end: int):
    return next((m for m in source.messages if m.start <= start and end <= m.end), None)


def locate(source: Source, quote: str, used: set) -> tuple[int, int] | None:
    spots = find_all(source.content, quote)
    if source.messages:
        spots = [s for s in spots if message_at(source, *s)]
        spots.sort(key=lambda s: not message_at(source, *s).is_client)
    return next((s for s in spots if (source.id, *s) not in used), spots[0] if spots else None)
