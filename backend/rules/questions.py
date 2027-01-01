from ..models import Contradiction, Item, Question
from .checklist import checklist

SHOWN = 5


def _for_unclear(item: Item) -> tuple[str, str, int]:
    said = f"You wrote \u201c{item.value}\u201d. "
    if item.code == "speaker":
        return f"I suggested \u201c{item.value}\u201d. Would you like this included?", "It was our idea, so we should not build it without a yes.", 84
    if item.code == "doubt":
        return said + f"Should this be part of this version, or left for later?", "Adding it halfway through can move the date and the price.", 78
    if item.code == "lacks":
        return said + "Should we create this for you, or will you send it later?", "Work can stop if nobody has planned to provide it.", 86
    if item.code == "vague_time" or item.code == "loose_date":
        return said + "What exact date do you need this by?", "Without an exact date, we cannot plan the work.", 90
    if item.code == "loose_amount":
        return said + "What exact number should we plan for?", "The number of pages changes both the price and the time.", 88
    if item.code == "vague_amount":
        return said + "What budget range do you have in mind?", "The budget decides which features are realistic.", 72
    if item.code == "vague_extent":
        return said + "Can you list exactly what this includes?", "Anything not listed may be left out, or done for free.", 83
    return said + "Can you explain this in a little more detail?", "We could build the wrong thing if we guess.", 65


def build(items: list[Item], clashes: list[Contradiction], project_type: str) -> list[Question]:
    asks: list[tuple[int, str, str, str]] = []
    for c in clashes:
        asks.append((110, c.item_ids[0], c.question, "These two points do not fit together, so one of them must change."))
    in_clash = {i for c in clashes for i in c.item_ids}

    styles = [i for i in items if i.code == "vague_style" and i.status == "unclear"]
    if styles:
        words = list(dict.fromkeys(f"\u201c{i.value.lower()}\u201d" for i in styles))[:4]
        joined = " and ".join([", ".join(words[:-1]), words[-1]] if len(words) > 1 else words)
        asks.append((70, styles[0].id, f"You wrote {joined}. Can you share 2 or 3 examples you like?",
                     "Design work may need to be redone if we guess your style."))
    references = [i for i in items if i.category == "reference" and i.status == "unclear"]
    for i in references:
        asks.append((82, i.id, _reference_question(i), i.reason))

    rules = checklist(project_type)
    for i in items:
        if i.status == "missing" and i.key in rules:
            _, question, why, priority = rules[i.key]
            asks.append((priority, i.id, i.value or question, why))
        elif i.status == "unclear" and i.code != "vague_style" and i.category != "reference" and i.id not in in_clash:
            question, why, priority = _for_unclear(i)
            asks.append((priority, i.id, question, why))

    seen, result = set(), []
    for priority, item_id, question, why in sorted(asks, key=lambda a: -a[0]):
        if question not in seen:
            seen.add(question)
            result.append(Question(id=f"q{len(result) + 1}", item_id=item_id, question=question, reason=why, priority=priority))
    return result[:20]


def _reference_question(item: Item) -> str:
    if item.code == "ref_motion":
        return "You sent a still image and mentioned movement. Can you send a screen recording or link, or tell us what should move?"
    return f"You sent the image \u201c{item.value}\u201d. Which part do you like: the colours, the layout or something else?"
