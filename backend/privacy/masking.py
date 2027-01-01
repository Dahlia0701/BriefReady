import re

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE = re.compile(r"(?<![\w/])\+?\(?\d[\d ().-]{8,18}\d(?![\w/])")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}|^\d{1,2}[.-]\d{1,2}[.-]\d{2,4}")


def _phone(match: re.Match) -> str:
    text = match.group()
    digits = sum(ch.isdigit() for ch in text)
    return "[phone]" if 10 <= digits <= 15 and not DATE.match(text) else text


def mask(text: str) -> tuple[str, int]:
    text, emails = EMAIL.subn("[email]", text)
    masked = PHONE.sub(_phone, text)
    return masked, emails + masked.count("[phone]") - text.count("[phone]")
