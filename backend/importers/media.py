import io

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from ..ai import gemini
from ..config import settings
from ..privacy.masking import mask
from ..rules.lexicon import MOTION
from . import vision

MAX_BYTES = 5 * 1024 * 1024
Image.MAX_IMAGE_PIXELS = 30_000_000
FORMATS = {"JPEG", "PNG", "WEBP", "GIF"}


class ImageError(ValueError):
    pass


def _open(data: bytes) -> tuple[Image.Image, bool]:
    try:
        image = Image.open(io.BytesIO(data))
        if image.format not in FORMATS:
            raise ImageError("Please upload a JPG, PNG, WebP or GIF image.")
        if image.width * image.height > Image.MAX_IMAGE_PIXELS:
            raise ImageError("This image is too large. Please upload a smaller one.")
        moves = getattr(image, "n_frames", 1) > 1
        image.load()
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, SyntaxError, ValueError) as e:
        if isinstance(e, ImageError):
            raise
        raise ImageError("This file could not be opened as an image.") from e
    return ImageOps.exif_transpose(image).convert("RGB"), moves


def check(name: str, data: bytes, request_text: str, note: str, use_ai: bool = False) -> dict:
    image, moves = _open(data)
    image.thumbnail((1600, 1600))
    seen = None
    if use_ai:
        out = io.BytesIO()
        image.save(out, "JPEG", quality=88)
        seen = gemini.read_image(out.getvalue(), "image/jpeg", mask(request_text)[0], mask(note)[0])
        if seen is None:
            raise ImageError("Gemini could not read this image right now. You can still use the first result.")

    result = {"name": mask(name)[0][:120], "moves": moves, "can_ask_ai": bool(settings.gemini_key) and not use_ai}
    if seen:
        result |= {"read_by": "ai", "kind": seen.get("kind") if seen.get("kind") in ("chat", "design", "other") else "other",
                   "text": mask(str(seen.get("text") or ""))[0][:12000],
                   "description": mask(str(seen.get("description") or ""))[0][:600],
                   "relevant": seen.get("relevant") if isinstance(seen.get("relevant"), bool) else None,
                   "why": str(seen.get("why") or "")[:300], "warning": "", "colours": []}
    else:
        view = vision.look(np.asarray(image))
        text = "\n".join(f"{'Left' if r['side'] == 'left' else 'Right'} side: {r['text']}" for r in view["rows"]) or view["text"]
        colours = ", ".join(c["name"] for c in view["colours"])
        warning = ""
        if not view["can_read"]:
            warning = "The text reader is not installed on this server, so please type the message yourself."
        elif view["blurry"]:
            warning = "This image looks blurry, so some words may be wrong."
        elif view["kind"] == "chat" and view["sure"] < 70:
            warning = "Some words were hard to read. Please check them."
        result |= {"read_by": "opencv", "kind": view["kind"], "text": mask(text)[0][:12000], "colours": view["colours"],
                   "description": f"Main colours: {colours}." if colours else "", "relevant": None, "warning": warning,
                   "why": "We can measure an image, but not tell if it fits the project. Please decide."}
    if not MOTION.search(note):
        result["motion"] = ""
    elif moves:
        result["motion"] = "This GIF moves, so it can show the animation. We will still ask which part the client wants."
    else:
        result["motion"] = "A still image cannot show an animation. We will ask the client for a screen recording or link."
    return result
