import io

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from backend.ai import gemini
from backend.config import settings
from backend.importers import media, vision
from backend.main import app

CHAT = [("left", "I need a website for my bakery"), ("right", "Should I add a blog?"), ("left", "No, leave it")]
needs_reader = pytest.mark.skipif(not vision.tesseract_path(), reason="Tesseract is not installed")


def screenshot(dark=False):
    back, left, right, ink = ((11, 20, 26), (32, 44, 51), (0, 92, 75), (233, 237, 239)) if dark else ((236, 229, 221), (255, 255, 255), (217, 253, 211), (17, 27, 33))
    image = Image.new("RGB", (720, 420), back)
    draw, big, small = ImageDraw.Draw(image), ImageFont.load_default(28), ImageFont.load_default(17)
    y = 30
    for side, text in CHAT:
        w = int(draw.textlength(text, font=big)) + 130
        x = 20 if side == "left" else 700 - w
        draw.rounded_rectangle((x, y, x + w, y + 62), 14, fill=left if side == "left" else right)
        draw.text((x + 16, y + 10), text, font=big, fill=ink)
        draw.text((x + w - 86, y + 36), "10:31 am", font=small, fill=(130, 140, 145))
        y += 84
    return image


def as_file(image):
    out = io.BytesIO()
    image.save(out, "PNG")
    return out.getvalue()


@needs_reader
@pytest.mark.parametrize("dark", [False, True])
def test_chat_screenshot_is_read_with_the_right_sides(dark):
    seen = vision.look(np.asarray(screenshot(dark)))
    assert seen["kind"] == "chat"
    assert [(r["side"], r["text"].lower()) for r in seen["rows"]] == [(s, t.lower()) for s, t in CHAT]


@needs_reader
def test_speaker_check_works_on_a_screenshot():
    text = media.check("chat.png", as_file(screenshot()), "", "")["text"]
    rows = [dict(zip(("speaker", "text"), line.split(": ", 1))) for line in text.splitlines()]
    items = TestClient(app).post("/api/analyze", json={"chat": rows, "clients": ["Left side"]}).json()["items"]
    assert next(i for i in items if i["concept"] == "blog")["excluded"]


def test_colours_and_blur():
    image = Image.new("RGB", (400, 300), (20, 60, 200))
    ImageDraw.Draw(image).rectangle((0, 0, 400, 120), fill=(250, 210, 40))
    assert {c["name"] for c in vision.main_colours(np.asarray(image))} == {"blue", "yellow"}
    noise = Image.effect_noise((400, 300), 90)
    assert not vision.is_blurry(np.asarray(noise))
    assert vision.is_blurry(np.asarray(noise.filter(ImageFilter.GaussianBlur(6)).point(lambda v: min(255, max(0, (v - 128) * 6 + 128)))) // 2)


def test_image_goes_to_gemini_only_when_asked(monkeypatch):
    settings.gemini_key, calls = "test", []
    monkeypatch.setattr(gemini, "_call", lambda *a: calls.append(1) or {"kind": "design", "text": "", "description": "A bakery site.", "relevant": True, "why": "It fits."})
    data = as_file(Image.new("RGB", (60, 40), "red"))
    first = media.check("a.png", data, "bakery", "")
    assert not calls and first["can_ask_ai"] and first["relevant"] is None
    assert media.check("a.png", data, "bakery", "", use_ai=True)["relevant"] is True and len(calls) == 1
