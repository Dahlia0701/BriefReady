import re

from ..ai import basic, gemini
from ..config import settings
from ..models import Analysis, Candidate, Evidence, Item, Reference, Source
from ..privacy.masking import mask
from . import contradictions, leftovers, questions
from . import lexicon as lx
from .checklist import CHECKLISTS, checklist
from .judge import REASONS, judge
from .matching import find_all


def guess_project_type(text: str) -> str:
    hits = [(m.start(), name) for name, pattern in lx.PROJECT_WORDS.items() if (m := pattern.search(text))]
    return min(hits)[1] if hits else "other"


def _client_text(source: Source) -> str:
    if not source.messages:
        return source.content
    return "\n".join(source.content[m.start:m.end] for m in source.messages if m.is_client)


def _overlap(a: Item, b: Item) -> bool:
    return any(x.source_id == y.source_id and x.start < y.end and y.start < x.end for x in a.evidence for y in b.evidence)


def _add(items: list[Item], new: Item) -> None:
    for old in items:
        vague = new.category == "vague" or old.category == "vague"
        if vague:
            if new.category == old.category and new.concept == old.concept and new.value.lower() == old.value.lower():
                return
            continue
        same_concept = new.concept and new.concept == old.concept and new.concept != "page_count"
        two_things = old.concept and new.concept and old.concept != new.concept
        same_place = _overlap(old, new) and not two_things and (old.key == new.key or old.category == new.category)
        same_value = not two_things and old.key == new.key and old.key and old.value.lower() == new.value.lower()
        if not (same_concept or same_place or same_value):
            continue
        if old.status == new.status and old.excluded == new.excluded:
            places = {(e.source_id, e.start) for e in old.evidence}
            if not same_place and old.code == new.code and (new.evidence[0].source_id, new.evidence[0].start) not in places and len(old.evidence) < 3:
                old.evidence.append(new.evidence[0])
            return
        if same_place:
            return
        if old.excluded != new.excluded and "confirmed" == old.status == new.status:
            continue
        if new.code == "speaker" or new.code == "support":
            return
        if old.code in ("speaker", "support"):
            items[items.index(old)] = new
            return
        if old.status == "confirmed":
            items[items.index(old)] = new
        return
    items.append(new)


def _number(items: list[Item]) -> None:
    top = max([int(m.group(1)) for i in items if (m := re.fullmatch(r"i(\d+)", i.id))], default=0)
    for item in items:
        if not item.id:
            top += 1
            item.id = f"i{top}"


def read_source(source: Source, project_type: str) -> tuple[list[Item], str, str, int, list[Evidence]]:
    items, used, rejected = [], set(), 0
    for cand in basic.extract(source, project_type) + basic.vague_words(source):
        item = judge(cand, source, used)
        if item:
            _add(items, item)

    left = leftovers.find(source, items)
    if settings.gemini_use == "always":
        question = source.content
    elif left:
        question = "\n".join(f"{e.speaker}: {e.quote}" if e.speaker else e.quote for e in left)
    else:
        return items, "basic", "", 0, []

    points, notice = gemini.extract(question, project_type)
    if points is None:
        return items, "basic", notice if left else "", 0, left
    for cand in points:
        cand.source_id = source.id
        item = judge(cand, source, used)
        if item is None:
            rejected += 1
        else:
            _add(items, item)
    return items, "ai", "", rejected, []


def reference_items(refs: list[Reference], sources: list[Source]) -> list[Item]:
    items = []
    for n, ref in enumerate(refs, 1):
        if ref.relevant is False:
            continue
        note, _ = mask(ref.note.strip())
        evidence = []
        if note:
            source = Source(id=f"img{n}", type="image", content=note, name=ref.name)
            sources.append(source)
            evidence = [Evidence(source_id=source.id, quote=note, start=0, end=len(note))]
        wants_motion = bool(lx.MOTION.search(note))
        motion = wants_motion and not ref.moves
        items.append(Item(
            id="", label="Animation from a still image" if motion else "Reference image", value=ref.name,
            category="reference", key="branding", status="unclear", evidence=evidence,
            code="ref_motion" if motion else "ref_image",
            reason="A still image cannot show how something moves." if motion
            else " ".join(["An image shows a look, but not which part the client wants.", ref.description]).strip()[:400]))
    return items


def finalise(a: Analysis) -> Analysis:
    rules = checklist(a.project_type)
    for i in a.items:
        if i.code.startswith("clash:") and i.status == "unclear":
            i.status, i.code = "confirmed", i.code.removeprefix("clash:")
            i.reason = REASONS.get(i.code, "This is settled.")
    a.items = [i for i in a.items if i.status != "missing" or i.added_by_user or i.edited_by_user]
    settled = {i.key for i in a.items if i.key}

    pages = [i for i in a.items if i.key == "pages" and not i.excluded]
    if len(pages) == 1 and pages[0].concept in lx.CONCEPTS and not pages[0].added_by_user:
        settled.discard("pages")

    for key, (label, question, why, _) in rules.items():
        if key in settled or key in a.dismissed:
            continue
        value = ""
        if key == "pages" and pages:
            label = "Full page list"
            value = f"You mentioned a {pages[0].label.lower()}. Which other pages do you need?"
        a.items.append(Item(id="", label=label, value=value, category="missing", key=key, status="missing", code="missing", reason=why))
    _number(a.items)
    places = {(e.source_id, e.start, e.end) for i in a.items for e in i.evidence}
    a.leftovers = [e for e in a.leftovers if (e.source_id, e.start, e.end) not in places]
    if not a.leftovers:
        a.notice = a.notice.replace(gemini.FALLBACK_NOTICE, "").strip()
    a.contradictions = contradictions.find(a.items)
    clashing = {n for c in a.contradictions if c.must_choose for n in c.item_ids}
    for i in a.items:
        if i.id in clashing and i.status == "confirmed":
            i.status, i.code, i.reason = "unclear", f"clash:{i.code}"[:30], "Another part of the message says something different."
    a.questions = questions.build(a.items, a.contradictions, a.project_type)
    order = {"confirmed": 0, "unclear": 1, "missing": 2}
    place = {s.id: n for n, s in enumerate(a.sources)}
    a.items.sort(key=lambda i: (order[i.status], *((place.get(i.evidence[0].source_id, 99), i.evidence[0].start) if i.evidence else (99, 0))))
    return a


def make_title(text: str, project_type: str) -> str:
    names = {"website": "Website", "app": "App", "design": "Design", "video": "Video", "event": "Event", "other": "Project"}
    m = re.search(r"\bfor (?:my|our|a|an|the) ((?:[\w'&-]+ ){0,2}?[\w'&-]+?)(?=[\s,.;!?]*(?:[,.;!?\n]|$)|\s(?:and|with|by|before|in|on|that|which|to|we|i)\b)", text, re.I)
    return f"{names.get(project_type, 'Project')} for {m.group(1).lower()}" if m else f"{names.get(project_type, 'Project')} brief"


def analyse(sources: list[Source], refs: list[Reference], project_type: str = "") -> Analysis:
    main = sources[0]
    text = _client_text(main)
    if project_type not in CHECKLISTS:
        project_type = guess_project_type(text)
    items, mode, notice, rejected, left = read_source(main, project_type)
    items += reference_items(refs, sources)
    return finalise(Analysis(title=make_title(text, project_type), project_type=project_type, mode=mode,
                             notice=notice, sources=sources, items=items, rejected=rejected, leftovers=left))


NUMBERED = re.compile(r"^\s*(?:q)?(\d{1,2})\s*[).:-]\s+(\S.*)$", re.I | re.M)


VAGUE_FOR = {"branding": "style", "deadline": "time", "budget": "amount", "pages": "extent", "features": "extent"}


def merge_reply(a: Analysis, reply: str) -> tuple[Analysis, list[dict]]:
    n = sum(s.type == "reply" for s in a.sources) + 1
    source = Source(id=f"r{n}", type="reply", content=mask(reply)[0], name=f"Client reply {n}")
    a.sources.append(source)
    changes, answered = [], []
    by_id = {i.id: i for i in a.items}

    def record(kind, label, before, item):
        changes.append({"kind": kind, "label": label, "before": before, "after": item.status,
                        "excluded": item.excluded, "quote": item.evidence[-1].quote})

    for m in NUMBERED.finditer(source.content):
        index = int(m.group(1)) - 1
        if not 0 <= index < len(a.questions):
            continue
        target = by_id.get(a.questions[index].item_id)
        if not target:
            continue
        start, end = m.start(2), m.start(2) + len(m.group(2).rstrip())
        answer = source.content[start:end]
        evidence = Evidence(source_id=source.id, quote=answer, start=start, end=end)
        before = target.status
        about = {w for w in re.findall(r"[a-z]{4,}", target.label.lower())}
        if target.code in ("speaker", "doubt") and not (lx.AGREE.search(answer) or lx.REFUSE.search(answer)
                                                         or about & set(re.findall(r"[a-z]{4,}", answer.lower()))):
            continue
        yes, no = lx.AGREE.search(answer), lx.REFUSE.search(answer)
        shaky = lx.DOUBT_BEFORE.search(answer) or (target.key in VAGUE_FOR and lx.VAGUE[VAGUE_FOR[target.key]].search(answer))
        loose = target.key == "deadline" and not (lx.DATE.search(answer) or lx.DURATION.search(answer))
        if shaky or loose:
            target.status, target.reason, target.code = "unclear", "The answer is still not exact.", "vague_answer"
        elif target.code == "ref_motion" and yes and len(answer.split()) < 3:
            continue
        else:
            target.status, target.code = "confirmed", "answered"
            target.excluded = bool(no and not yes and before == "unclear")
            target.reason = "The client answered this in their reply."
        if before == "missing" or target.category in ("vague", "reference") or not (yes or no) or target.code == "vague_answer":
            target.value = answer
            target.label = target.label.split(":")[0] if target.category == "vague" else target.label
        if target.category in ("vague", "missing"):
            target.category = {"deadline": "date", "budget": "budget", "branding": "style", "content_owner": "responsibility"}.get(target.key, "constraint")
            target.concept = ""
        target.evidence = (target.evidence + [evidence])[-5:]
        answered.append((start, end))
        clash = next((c for c in a.contradictions if c.must_choose and target.id in c.item_ids), None)
        if clash and target.status == "confirmed":
            a.items = [i for i in a.items if i is target or i.id not in clash.item_ids]
        if target.category == "style" and target.status == "confirmed":
            a.items = [i for i in a.items if i is target or i.code != "vague_style"]
        record("answered", target.label, before, target)

    new_items, mode, notice, rejected, left = read_source(source, a.project_type)
    a.leftovers += [e for e in left if not any(s < e.end and e.start < t for s, t in answered)]
    a.rejected += rejected
    a.notice = notice or a.notice
    for new in new_items:
        if any(s <= new.evidence[0].start < e for s, e in answered):
            continue
        same = next((i for i in a.items if i.status != "confirmed" and not i.added_by_user
                     and ((new.concept and i.concept == new.concept) or (new.key and i.key == new.key and i.category in ("missing", "vague", "date", "budget")))), None)
        if same and new.status == "confirmed":
            before, new.id = same.status, same.id
            new.evidence = (same.evidence + new.evidence)[-5:]
            a.items[a.items.index(same)] = new
            a.items = [i for i in a.items if i is new or not (i.code.startswith("clash:") and (i.key, i.concept) == (new.key, new.concept))]
            if new.key in ("deadline", "budget"):
                a.items = [i for i in a.items if i is new or not (i.key == new.key and i.category == "vague")]
            record("updated", new.label, before, new)
        elif not any((new.concept and i.concept == new.concept and i.excluded == new.excluded and i.status == new.status)
                     or (i.value.lower() == new.value.lower() and i.key == new.key) for i in a.items):
            a.items.append(new)
            _number(a.items)
            record("added", new.label, "", new)
    if a.brief_text:
        a.brief_text = ""
    return finalise(a), changes


def evidence_is_real(a: Analysis) -> bool:
    sources = {s.id: s for s in a.sources}
    for item in a.items:
        if item.status == "confirmed" and not item.evidence and not (item.added_by_user or item.edited_by_user):
            return False
        for e in item.evidence:
            if e.source_id not in sources or sources[e.source_id].content[e.start:e.end] != e.quote:
                return False
    return True
