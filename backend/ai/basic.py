import re

from ..models import Candidate, Source
from ..rules import lexicon as lx
from ..rules.checklist import KEY_WORDS, checklist

WANT = re.compile(
    r"\b(?:need|want|require|include|add|looking for|make|build|create|design|should have|must have)\s+"
    r"(?:(?:a|an|the|some|my|our|us|me|to|also|one)\s+){0,3}([a-z][\w'/-]*(?: [\w'/-]+){0,4}?)"
    r"(?=\s*(?:[,.;:!?\n]|$)|\s(?:and|but|with|for|so|that|which|by|before|in|on|to|if|like|where|from)\b)", re.I)
FILLER = re.compile(r"^(?:it|this|that|something|someone|somebody|you|your|help|things?|stuff|more|them|one|to|in|with|for|and|of|is|be|get|have|know|see|like|look(?:ing)?|very|really|good|great|new|project|work|done|quote|price|changes?|all|sure|time|money|any|a|an|the)$", re.I)
MONEY_CONTEXT = re.compile(r"\b(?:budget|pay|spend|max(?:imum)?|under|within|upto|up to|afford|cost)\b", re.I)


def _spans(source: Source) -> list[tuple[int, int]]:
    if source.messages:
        return [(m.start, m.end) for m in source.messages]
    return [(0, len(source.content))]


def extract(source: Source, project_type: str) -> list[Candidate]:
    found: list[Candidate] = []
    text = source.content

    for left, right in _spans(source):
        taken: list[tuple[int, int]] = []

        def take(m, label, category, key="", concept="", group=0, block=True):
            a, b = m.span(group)
            while a < b and text[a].isspace(): a += 1
            while a < b and (text[b - 1].isspace() or text[b - 1] in ",;"): b -= 1
            if a >= b or any(a < y and x < b for x, y in taken):
                return
            if block:
                taken.append((a, b))
            found.append(Candidate(label=label, quote=text[a:b], category=category, key=key,
                                   concept=concept, source_id=source.id, start=a, end=b))

        for m in lx.BUDGET.finditer(text, left, right):
            if MONEY_CONTEXT.search(text[max(left, m.start() - 40):min(right, m.end() + 20)]):
                take(m, "Budget", "budget", "budget")
        for pattern in (lx.DATE, lx.DURATION, lx.LOOSE_DATE):
            for m in pattern.finditer(text, left, right):
                take(m, "Deadline", "date", "deadline")
        for m in lx.PAGES.finditer(text, left, right):
            take(m, "Number of pages", "constraint", "pages", "page_count")
        for m in lx.CLIENT_GIVES.finditer(text, left, right):
            take(m, "Client provides content", "responsibility", "content_owner")
        for m in lx.BUILDER_GIVES.finditer(text, left, right):
            take(m, "We provide content", "responsibility", "content_owner")
        for key in checklist(project_type):
            if key in KEY_WORDS:
                for m in KEY_WORDS[key].finditer(text, left, right):
                    take(m, checklist(project_type)[key][0], "constraint", key, block=False)
        for m in lx.COLOURS.finditer(text, left, right):
            take(m, "Colours", "style", "branding")

        hits = [(m, name) for name, c in lx.CONCEPTS.items() for m in c[3].finditer(text, left, right)]
        for m, name in sorted(hits, key=lambda h: h[0].start() - h[0].end()):
            label, category, key, _ = lx.CONCEPTS[name]
            take(m, label, category, key, name)

        for m in WANT.finditer(text, left, right):
            words = [w for w in m.group(1).split() if not FILLER.match(w)]
            rest = " ".join(words)
            for pattern in lx.VAGUE.values():
                rest = pattern.sub("", rest)
            if len(rest.strip()) >= 4:
                take(m, m.group(1).strip().capitalize()[:60], "feature", "features", group=1)
    if any(c.label == "Colours" and not c.concept for c in found):
        found = [c for c in found if c.concept != "colours"]
    return found


def vague_words(source: Source) -> list[Candidate]:
    keys = {"style": "branding", "time": "deadline", "amount": "budget", "extent": ""}
    labels = {"style": "Style", "time": "Timing", "amount": "Budget", "extent": "What is included"}
    found = []
    for left, right in _spans(source):
        for group, pattern in lx.VAGUE.items():
            for m in pattern.finditer(source.content, left, right):
                found.append(Candidate(label=labels[group], quote=m.group(), category="vague", key=keys[group],
                                       concept=f"vague_{group}", source_id=source.id, start=m.start(), end=m.end()))
    return found
