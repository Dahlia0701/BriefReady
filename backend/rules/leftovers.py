import re

from ..models import Evidence, Item, Source
from . import lexicon as lx
from .meaning import SENTENCE, _split

SMALL = set("""a an the this that these those it its is are was be been am do does did have has had i we you he she they me us him them my our your their
to of for in on at by with from and or but so if as then than also just only very really please can could will would should shall may might must
need want like looking look make build create get give let know tell help start work working thing things something anything someone new good great
hi hello hey dear sir madam bhai bhaiya thanks thank regards best morning afternoon evening team ok okay yes no sure welcome soon asap call mail email phone
what when where who how much cost price quote charge charges send share see talk discuss meet hope well doing name contact message reply back
project website site app logo design page pages online business company shop store cafe classes ke ki ka ko hai hain chahiye mujhe hume ek aur bhi se me mein main keep there here now not don't
part total actually again finish finished launch deadline date done ready live time today tomorrow yesterday before after hurry someone banani banana banao liye tak wala wali karo kar do""".split())


def _left_words(text: str, spans: list[tuple[int, int]], start: int, end: int) -> int:
    n = 0
    for m in re.finditer(r"[^\W_][\w'’-]*", text[start:end]):
        a, b = start + m.start(), start + m.end()
        word = re.sub(r"'(?:d|ll|re|s|ve|m)$", "", m.group().lower().replace("’", "'"))
        used = any(x < b and a < y for x, y in spans)
        n += not used and word not in SMALL and word not in ("phone", "email") and not word.isdigit() and len(word) > 2
    return n


def find(source: Source, items: list[Item], least: int = 2) -> list[Evidence]:
    spans = [(e.start, e.end) for i in items for e in i.evidence if e.source_id == source.id]
    areas = [(m.start, m.end) for m in source.messages if m.is_client] if source.messages else [(0, len(source.content))]
    found = []
    for left, right in areas:
        for a, b in _split(source.content, left, right, SENTENCE):
            while a < b and source.content[a].isspace(): a += 1
            while b > a and source.content[b - 1].isspace(): b -= 1
            sentence = source.content[a:b]
            background = [(a + m.start(), a + m.end()) for m in re.finditer(r"\b(?:for|i (?:run|have|own)|we (?:run|have|own|are)|i am|i'm) (?:my|our|a|an|the)\b[^,.;]*?(?=\bwith\b|\bthat\b|\bwhere\b|\band (?:i|we)\b|,|$)", sentence, re.I)]
            if _left_words(source.content, spans + background, a, b) >= least:
                found.append(Evidence(source_id=source.id, quote=sentence[:2000], start=a, end=min(b, a + 2000), speaker="Client" if source.messages else ""))
    return found[:20]
