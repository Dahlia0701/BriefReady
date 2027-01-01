import io
import re
import zipfile
from collections import Counter

from ..models import Message, Source
from ..privacy.masking import mask

MAX_TEXT = 2_000_000
MAX_MESSAGES = 300
MAX_CHARS = 12_000

_DATE = r"\d{1,4}[/.\-]\d{1,2}[/.\-]\d{1,4}"
_TIME = r"\d{1,2}[:.]\d{2}(?:[:.]\d{2})?(?:\s?[ap]\.?m\.?)?"
ANDROID = re.compile(rf"^({_DATE}),? ({_TIME}) - (.*)$", re.I)
IPHONE = re.compile(rf"^\[({_DATE}),? ({_TIME})\] (.*)$", re.I)
NAMED = re.compile(r"^([^:]{1,60}): (.*)$", re.S)
SKIP = re.compile(r"^(?:<media omitted>|(?:image|video|audio|sticker|gif|document|contact card) omitted|this message was deleted\.?|you deleted this message\.?|null|missed (?:voice|video) call.*|<attached: .*>|messages and calls are end-to-end encrypted.*)$", re.I)


class ChatError(ValueError):
    pass


def read_file(name: str, data: bytes) -> str:
    if data[:4] == b"PK\x03\x04":
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                chats = [i for i in z.infolist() if i.filename.lower().endswith(".txt") and "/" not in i.filename.strip("/")]
                if not chats:
                    raise ChatError("This zip has no WhatsApp chat text inside.")
                chat = max(chats, key=lambda i: ("chat" in i.filename.lower(), i.file_size))
                with z.open(chat) as f:
                    data = f.read(MAX_TEXT + 1)
        except (zipfile.BadZipFile, RuntimeError, NotImplementedError) as e:
            raise ChatError("This zip file could not be opened.") from e
    elif not name.lower().endswith(".txt"):
        raise ChatError("Please upload the .txt or .zip file that WhatsApp's Export chat makes.")
    if len(data) > MAX_TEXT:
        raise ChatError("This chat is too large. Export it without media, or paste the important part.")
    for encoding in ("utf-8-sig", "utf-16"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ChatError("This file is not readable text.")


def parse(text: str) -> list[dict]:
    text = re.sub("[\u200e\u200f\u202a-\u202e\ufeff]", "", text).replace("\u202f", " ").replace("\u00a0", " ")
    rows: list[dict] = []
    skipping = False
    for line in text.splitlines():
        m = ANDROID.match(line) or IPHONE.match(line)
        if m:
            named = NAMED.match(m.group(3))
            skipping = not named
            if named:
                rows.append({"speaker": named.group(1).strip(), "text": named.group(2), "time": f"{m.group(1)} {m.group(2)}"})
        elif rows and not skipping:
            rows[-1]["text"] += "\n" + line
    for row in rows:
        row["text"] = re.sub(r"<this message was edited>", "", row["text"], flags=re.I).strip()
    rows = [r for r in rows if r["text"] and not SKIP.match(r["text"])]
    if not rows:
        raise ChatError("No WhatsApp messages were found. Use Export chat in WhatsApp, then upload that file.")
    names: dict[str, str] = {}
    for row in rows:
        who = row["speaker"]
        if who not in names:
            names[who] = f"Contact {len(names) + 1}" if mask(who)[1] else who
        row["speaker"] = names[who]
        row["text"] = mask(row["text"])[0]
    return rows


def people(rows: list[dict]) -> list[dict]:
    return [{"name": n, "messages": c} for n, c in Counter(r["speaker"] for r in rows).most_common(20)]


def to_source(rows: list[dict], clients: list[str]) -> tuple[Source, str]:
    notice = ""
    kept, size = [], 0
    for row in reversed(rows[-MAX_MESSAGES:]):
        size += len(row["text"]) + 12
        if size > MAX_CHARS:
            break
        kept.append(row)
    if len(kept) < len(rows):
        notice = f"This is a long chat, so only the latest {len(kept)} of {len(rows)} messages were used."
    content, messages = "", []
    for row in reversed(kept):
        is_client = row["speaker"] in clients
        name = "Client" if is_client else "Builder"
        content += f"{name}: "
        start = len(content)
        content += row["text"]
        messages.append(Message(speaker=name, is_client=is_client, start=start, end=len(content)))
        content += "\n"
    return Source(id="s1", type="whatsapp", content=content.rstrip("\n"), messages=messages, name="WhatsApp chat"), notice
