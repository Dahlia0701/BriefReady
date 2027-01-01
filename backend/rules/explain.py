import re

from ..models import Candidate, Item, Source
from . import lexicon as lx
from .checklist import checklist
from .judge import _anchor, _supported, find_concept, judge
from .matching import find_all, message_at
from .meaning import _blank, phrase_around, read_meaning

MEANING = {"plain": "Nothing around these words changes the meaning.",
           "doubt": "The client is not sure here.",
           "refused": "The client is saying no to this.",
           "lacks": "The client does not have this. That is not the same as not wanting it."}


def _windows(text: str, quote: str, stop: int | None) -> list[list[int]]:
    size, spots = len(quote), []
    for m in re.finditer(r"\S+", text):
        if stop is not None and m.start() >= stop:
            break
        spots.append([m.start(), min(len(text), m.start() + size)])
    return spots


def _cue(text: str, start: int, end: int, meaning: str) -> list[int] | None:
    patterns = {"doubt": (lx.DOUBT_BEFORE, lx.DOUBT_AFTER), "refused": (lx.NEG_BEFORE, lx.NEG_AFTER), "lacks": (lx.LACKS,)}
    clean = _blank(text[start:end])
    for pattern in patterns.get(meaning, ()):
        m = pattern.search(clean)
        if m:
            return [start + m.start(), start + m.end()]
    return None


def _step(name: str, ok: bool | None, text: str, spans=None, windows=None) -> dict:
    return {"name": name, "ok": ok, "text": text, "spans": [s for s in spans or [] if s], "windows": windows or []}


def trace(source: Source, quote: str, label: str, start: int | None = None, item: Item | None = None) -> dict:
    text = source.content
    spots = [(start, start + len(quote))] if start is not None else find_all(text, quote)
    if not spots:
        return {"text": text, "steps": [_step("Is the quote real?", False, f"\u201c{quote}\u201d is not in the message, so this point is thrown away.",
                                              windows=_windows(text, quote, None))], "status": "rejected", "excluded": False, "label": label}
    a, b = spots[0]
    steps = [_step("Is the quote real?", True, "Yes. These exact words are in the message.", [[a, b]], _windows(text, quote, a))]

    vague = item is not None and item.category == "vague"
    concept = item.concept if item else find_concept(label)
    if vague:
        steps.append(_step("Can everyone read it the same way?", False, item.reason, [[a, b]]))
    else:
        cand = Candidate(label=label, quote=quote, concept=concept, category=item.category if item else "other")
        if concept in lx.CONCEPTS:
            cand.category = lx.CONCEPTS[concept][1]
        fits = item is not None and item.code != "support" or _supported(cand, text[a:b])
        steps.append(_step("Does the quote match the label?", fits, f"The words {'do' if fits else 'do not'} mention \u201c{label}\u201d.", [[a, b]]))

        msg = message_at(source, a, b)
        base, limit = (msg.start, msg.end) if msg else (0, len(text))
        x, y = _anchor(text, a, b, concept)
        meaning = read_meaning(text[base:limit], x - base, y - base)
        pa, pb = phrase_around(text[base:limit], x - base, y - base)
        steps.append(_step("What does the sentence mean?", meaning in ("plain", "refused"), MEANING[meaning],
                           [[pa + base, pb + base], _cue(text, pa + base, pb + base, meaning)]))
        if msg:
            other = item.evidence[1] if item and len(item.evidence) > 1 and not msg.is_client else None
            said = "The client wrote this." if msg.is_client else "You wrote this, and the client answered." if other else "You wrote this, and the client has not agreed yet."
            steps.append(_step("Who said it?", msg.is_client or bool(other), said, [[msg.start, msg.end], [other.start, other.end] if other else None]))

    if item is None:
        cand = Candidate(label=label, quote=quote, concept=concept)
        item = judge(cand, source, set())
    if item.code.startswith("clash:"):
        steps.append(_step("Does it clash with another point?", False, item.reason))
    return {"text": text, "steps": steps, "status": item.status, "excluded": item.excluded, "label": item.label, "reason": item.reason}


def trace_item(items: list[Item], sources: list[Source], item_id: str, project_type: str) -> dict | None:
    item = next((i for i in items if i.id == item_id), None)
    if item is None:
        return None
    if item.status == "missing" or not item.evidence:
        text = sources[0].content if sources else ""
        if item.status == "missing":
            named = checklist(project_type).get(item.key)
            step = _step("Did the client mention this?", False, f"No words in the message settle \u201c{named[0] if named else item.label}\u201d. Our checklist asks for it on every project like this.",
                         windows=[[m.start(), m.end()] for m in re.finditer(r"\S+", text)])
        else:
            step = _step("Where did this come from?", None, "You added this yourself, so there is no client quote to check." if item.added_by_user or item.edited_by_user else item.reason)
        return {"text": text, "steps": [step], "status": item.status, "excluded": item.excluded, "label": item.label, "reason": item.reason}
    proof = item.evidence[0]
    source = next((s for s in sources if s.id == proof.source_id), None)
    if source is None or source.content[proof.start:proof.end] != proof.quote:
        return None
    return trace(source, proof.quote, item.label, proof.start, item)
