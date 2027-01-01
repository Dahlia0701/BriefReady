import re

from ..models import Candidate, Evidence, Item, Source
from . import lexicon as lx
from .matching import locate, message_at
from .meaning import phrase_around, read_meaning

STOP = set("a an the and or for of to in on with my our your we i it is are be will need want please by at as this that you me us from have has can should would like make get do".split())

REASONS = {
    "stated": "The client said this directly.",
    "refused": "The client said they do not want this.",
    "agreed": "You suggested this and the client agreed.",
    "declined": "You suggested this and the client said no.",
    "doubt": "The client was not sure about this.",
    "lacks": "The client does not have this yet. Someone has to provide it.",
    "speaker": "You suggested this, but the client has not agreed yet.",
    "loose_date": "This is not an exact date.",
    "loose_amount": "This is not an exact number.",
    "support": "The quoted words do not clearly say this.",
    "unsure": "The message can be read in more than one way.",
}


def _words(text: str) -> set[str]:
    found = re.findall(r"[^\W_]+", text.lower())
    return {w[:5] if len(w) > 5 else w.rstrip("s") for w in found if w not in STOP}


def find_concept(text: str) -> str:
    hits = [(m.end() - m.start(), name) for name, c in lx.CONCEPTS.items() if (m := c[3].search(text))]
    return max(hits)[1] if hits else ""


def _anchor(text: str, start: int, end: int, concept: str) -> tuple[int, int]:
    if concept in lx.CONCEPTS:
        m = lx.CONCEPTS[concept][3].search(text, start, end)
        if m:
            return m.span()
    for pattern in (lx.DATE, lx.PAGES, lx.BUDGET):
        m = pattern.search(text, start, end)
        if m and m.end() > m.start():
            return m.span()
    return max(start, end - 1), end


def _supported(cand: Candidate, quote: str) -> bool:
    if cand.category == "date":
        return bool(lx.DATE.search(quote) or lx.DURATION.search(quote) or lx.LOOSE_DATE.search(quote) or lx.VAGUE["time"].search(quote))
    if cand.category == "budget":
        return bool(re.search(r"\d", quote) or lx.VAGUE["amount"].search(quote))
    if cand.concept in lx.CONCEPTS:
        return bool(lx.CONCEPTS[cand.concept][3].search(quote) or _words(cand.label) & _words(quote))
    if cand.category in ("responsibility", "style", "constraint"):
        return True
    return bool(_words(cand.label) & _words(quote))


def _tidy_label(cand: Candidate, quote: str) -> str:
    if cand.concept in lx.CONCEPTS and not _words(cand.label) <= _words(quote):
        return lx.CONCEPTS[cand.concept][0]
    if set(re.findall(r"\d+", cand.label)) - set(re.findall(r"\d+", quote)):
        return quote[:60]
    return cand.label[:120]


def _reply_after(source: Source, position: int):
    return next((m for m in source.messages if m.start >= position and m.is_client), None)


def _evidence(source: Source, start: int, end: int) -> Evidence:
    msg = message_at(source, start, end)
    return Evidence(source_id=source.id, quote=source.content[start:end], start=start, end=end,
                    speaker=msg.speaker if msg else "")


def judge(cand: Candidate, source: Source, used: set) -> Item | None:
    if cand.start is not None and source.content[cand.start:cand.end] == cand.quote:
        span = (cand.start, cand.end)
    else:
        span = locate(source, cand.quote, used)
    if span is None:
        return None
    start, end = span
    used.add((source.id, start, end))
    quote = source.content[start:end]
    msg = message_at(source, start, end) if source.messages else None
    if source.messages and msg is None:
        return None

    checked = cand.start is not None
    if not cand.concept and not checked:
        cand.concept = find_concept(cand.label)
    if cand.concept == "colours" and lx.COLOURS.search(quote):
        cand.concept, cand.key = "", "branding"
    if cand.concept in lx.CONCEPTS:
        _, category, key, _ = lx.CONCEPTS[cand.concept]
        cand.category, cand.key = category, cand.key or key

    item = Item(id="", label=_tidy_label(cand, quote), value=quote, category=cand.category, key=cand.key,
                concept=cand.concept, status="unclear", evidence=[_evidence(source, start, end)])

    def done(status, code, excluded=False, reason=""):
        item.status, item.code, item.excluded = status, code, excluded
        item.reason = reason or REASONS[code]
        return item

    base, limit = (msg.start, msg.end) if msg else (0, len(source.content))
    text = source.content[base:limit]
    a, b = _anchor(source.content, start, end, cand.concept)
    meaning = read_meaning(text, a - base, b - base)
    from_builder = bool(msg and not msg.is_client)
    if (meaning != "plain" or from_builder) and cand.category != "vague":
        pa, pb = phrase_around(text, a - base, b - base)
        pa, pb = min(pa + base, start), max(pb + base, end)
        quote = item.value = source.content[pa:pb]
        item.evidence = [_evidence(source, pa, pb)]

    if cand.category == "vague":
        group = cand.concept.removeprefix("vague_")
        item.label = f"{cand.label}: \u201c{quote}\u201d"
        return done("unclear", f"vague_{group}", reason=lx.VAGUE_WHY[group])

    if msg and not msg.is_client:
        reply = _reply_after(source, msg.end)
        words = source.content[reply.start:reply.end] if reply else ""
        yes, no = lx.AGREE.search(words), lx.REFUSE.search(words)
        if yes or no:
            line = re.match(r"[^\n.!?]*[.!?]?", words).group()
            shown = line if len(line) <= 80 else (yes or no).group()
            item.evidence.append(_evidence(source, reply.start, reply.start + len(shown)))
        if no:
            return done("confirmed", "declined", excluded=meaning != "refused")
        if yes and meaning != "lacks":
            return done("confirmed", "agreed", excluded=meaning == "refused")
        return done("unclear", "speaker")

    if meaning == "lacks":
        return done("unclear", "lacks")
    if meaning == "doubt":
        return done("unclear", "doubt")
    if not checked and not _supported(cand, quote):
        return done("unclear", "support")
    if meaning == "refused":
        return done("confirmed", "refused", excluded=True)
    if cand.category == "date" and not (lx.DATE.search(quote) or lx.DURATION.search(quote)):
        return done("unclear", "loose_date")
    if cand.concept == "page_count" and lx.LOOSE_AMOUNT.search(source.content[max(base, start - 20):start]):
        return done("unclear", "loose_amount")
    if cand.unsure or cand.concept == "colours":
        return done("unclear", "unsure")
    return done("confirmed", "stated")
