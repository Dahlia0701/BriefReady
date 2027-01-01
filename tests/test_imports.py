import io
import zipfile

import pytest
from PIL import Image

from backend.importers import media, whatsapp
from backend.rules.pipeline import analyse, evidence_is_real
from tests.conftest import get

ANDROID = """31/12/2026, 10:30 am - Messages and calls are end-to-end encrypted.
31/12/2026, 10:31 am - Meera: Hi, I need a website
for my bakery
31/12/2026, 10:32 am - Ankit: Should I add a blog?
31/12/2026, 10:33 am - Meera: No, leave it
31/12/2026, 10:34 am - Ankit: I can add a gallery
31/12/2026, 10:36 am - Meera: <Media omitted>
31/12/2026, 10:37 am - Meera: Yes please
31/12/2026, 10:38 am - Ankit: I could also do online payments"""
IPHONE = "[31/12/26, 10:31:05\u202fAM] Meera: I need a website\n\u200e[31/12/26, 10:32:00\u202fAM] Ankit: \u200eimage omitted\n[31/12/26, 10:33:00\u202fAM] Ankit: Sure"


def chat(text, client="Meera"):
    return analyse([whatsapp.to_source(whatsapp.parse(text), [client])[0]], [])


def test_android_format():
    rows = whatsapp.parse(ANDROID)
    assert rows[0]["text"] == "Hi, I need a website\nfor my bakery"
    assert whatsapp.people(rows) == [{"name": "Meera", "messages": 3}, {"name": "Ankit", "messages": 3}]


def test_iphone_format():
    assert [r["text"] for r in whatsapp.parse(IPHONE)] == ["I need a website", "Sure"]


def test_speaker_check():
    a = chat(ANDROID)
    assert get(a, "blog").excluded and get(a, "blog").code == "declined"
    assert get(a, "gallery").status == "confirmed" and [e.speaker for e in get(a, "gallery").evidence] == ["Builder", "Client"]
    assert get(a, "payments").status == "unclear" and get(a, "payments").code == "speaker"
    assert evidence_is_real(a)


def test_real_names_are_not_in_the_text_we_analyse():
    content = whatsapp.to_source(whatsapp.parse(ANDROID), ["Meera"])[0].content
    assert "Meera" not in content and "Ankit" not in content


def test_unsaved_contact_number_is_hidden():
    assert whatsapp.parse("31/12/26, 10:31 - +91 98765 43210: I need a site")[0]["speaker"] == "Contact 1"


def test_zip_and_bad_files():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        z.writestr("_chat.txt", IPHONE); z.writestr("photo.jpg", b"x")
    assert "I need a website" in whatsapp.read_file("chat.zip", buffer.getvalue())
    for name, data in (("a.zip", b"PK\x03\x04broken"), ("a.exe", b"hello"), ("a.txt", b"x" * (whatsapp.MAX_TEXT + 1))):
        with pytest.raises(whatsapp.ChatError):
            whatsapp.read_file(name, data)
    with pytest.raises(whatsapp.ChatError):
        whatsapp.parse("just some text")


def picture(kind="PNG", frames=1):
    out = io.BytesIO()
    images = [Image.new("RGB", (60, 40), (i * 40, 90, 90)) for i in range(frames)]
    images[0].save(out, kind, **({"save_all": True, "append_images": images[1:]} if frames > 1 else {}))
    return out.getvalue()


def test_reference_check():
    assert "still image" in media.check("a.png", picture(), "website", "I want this animation")["motion"]
    assert "moves" in media.check("a.gif", picture("GIF", 3), "website", "I want this animation")["motion"]
    assert media.check("a.png", picture(), "website", "I like these colours")["motion"] == ""
    with pytest.raises(media.ImageError):
        media.check("a.png", b"not an image", "", "")
