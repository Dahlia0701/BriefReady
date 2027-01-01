import re

from ..models import Contradiction, Item

NUMBERS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten".split())} | {"single": 1}
BIG = {"shop", "payments", "login", "booking", "admin", "dashboard"}
NEEDS_LOGIN = {"dashboard"}


def _number(text: str) -> int | None:
    m = re.search(r"\d+", text)
    if m:
        return int(m.group())
    return next((NUMBERS[w] for w in re.findall(r"[a-z]+", text.lower()) if w in NUMBERS), None)


def _same_day(text: str) -> str:
    text = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", text.lower())
    return " ".join(sorted(w[:3] for w in re.findall(r"\d+|[a-z]+", text)
                           if w.isdigit() or w[:3] in "jan feb mar apr may jun jul aug sep oct nov dec".split()))


def find(items: list[Item]) -> list[Contradiction]:
    found = []
    live = [i for i in items if i.status != "missing"]
    wanted = {i.concept: i for i in live if i.concept in BIG and not i.excluded and i.status == "confirmed"}

    for concept in {i.concept for i in live if i.concept and not i.concept.startswith("vague")}:
        yes = [i for i in live if i.concept == concept and not i.excluded]
        no = [i for i in live if i.concept == concept and i.excluded]
        if yes and no:
            found.append(Contradiction(
                title=f"{yes[0].label}: wanted and not wanted",
                detail=f"One part says \u201c{yes[0].value}\u201d, another says it is not needed.",
                question=f"Do you want {yes[0].label.lower()} in this project or not? We found both in your message.",
                must_choose=True, item_ids=[i.id for i in yes + no]))

    counts = [i for i in live if i.concept == "page_count" and not i.excluded]
    if len({_number(i.value) for i in counts}) > 1:
        found.append(Contradiction(title="Two different page counts",
            detail=" and ".join(f"\u201c{i.value}\u201d" for i in counts[:3]),
            question="How many pages do you need? We found more than one number.", must_choose=True, item_ids=[i.id for i in counts]))
    dates = [i for i in live if i.category == "date" and i.status == "confirmed" and _same_day(i.value)]
    if len({_same_day(i.value) for i in dates}) > 1:
        found.append(Contradiction(title="Two different dates",
            detail=" and ".join(f"\u201c{i.value}\u201d" for i in dates[:3]),
            question="Which date is the final deadline? We found more than one.", must_choose=True, item_ids=[i.id for i in dates]))
    budgets = [i for i in live if i.category == "budget" and i.status == "confirmed"]
    if len({re.sub(r"[^\dkl]", "", i.value.lower()) for i in budgets}) > 1:
        found.append(Contradiction(title="Two different budgets",
            detail=" and ".join(f"\u201c{i.value}\u201d" for i in budgets[:3]),
            question="Which budget should we work with? We found more than one.", must_choose=True, item_ids=[i.id for i in budgets]))

    if counts and wanted and _number(counts[0].value) == 1:
        extra = list(wanted.values())
        names = ", ".join(i.label.lower() for i in extra)
        found.append(Contradiction(title="One page, but bigger features",
            detail=f"\u201c{counts[0].value}\u201d does not leave room for: {names}.",
            question=f"You asked for one page, but also for {names}. Should we add more pages for these?",
            item_ids=[counts[0].id] + [i.id for i in extra]))

    plain = [i for i in live if i.concept in ("vague_style", "vague_amount")
             and re.search(r"simple|basic|minimal|cheap|low", i.value, re.I)]
    if plain and len(wanted) >= 2:
        names = ", ".join(i.label.lower() for i in wanted.values())
        found.append(Contradiction(title="\u201c%s\u201d, but several large features" % plain[0].value,
            detail=f"The request also includes: {names}.",
            question=f"You said \u201c{plain[0].value}\u201d, but {names} take more work. Which of these matter most?",
            item_ids=[plain[0].id] + [i.id for i in wanted.values()]))

    no_login = [i for i in live if i.concept == "login" and i.excluded]
    needs = [i for i in live if i.concept in NEEDS_LOGIN and not i.excluded]
    if no_login and needs:
        found.append(Contradiction(title="No login, but a personal dashboard",
            detail="A dashboard for each customer usually needs a login.",
            question="You want a dashboard but no login. How should each customer reach their own page?",
            item_ids=[no_login[0].id, needs[0].id]))
    return found
