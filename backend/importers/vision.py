import os
import re
import shutil

import cv2
import numpy as np

TIME = re.compile(r"\b\d{1,2}[:.]\d{2}\s?(?:[ap]\.?m\.?)?\b\s*\W{0,4}$", re.I)
WINDOWS_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
NAMES = {"red": (0, 1), "orange": (15, 1), "yellow": (28, 1), "green": (60, 1), "teal": (88, 1), "blue": (112, 1), "purple": (140, 1), "pink": (165, 1), "red ": (180, 1)}


def tesseract_path() -> str | None:
    return shutil.which("tesseract") or (WINDOWS_PATH if os.path.exists(WINDOWS_PATH) else None)


def is_blurry(gray: np.ndarray) -> bool:
    if gray.std() < 8:
        return False
    scale = 800 / max(gray.shape)
    small = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA) if scale < 1 else gray
    return bool(cv2.Laplacian(small, cv2.CV_64F).var() < 60)


def _colour_name(rgb: np.ndarray) -> str:
    h, s, v = (int(x) for x in cv2.cvtColor(np.uint8([[rgb]]), cv2.COLOR_RGB2HSV)[0][0])
    if v < 50:
        return "black"
    if s < 28:
        return "white" if v > 225 else "grey"
    name = min(NAMES, key=lambda n: abs(NAMES[n][0] - h)).strip()
    if name == "orange" and v < 160:
        return "brown"
    return f"dark {name}" if v < 120 else f"light {name}" if s < 90 and v > 190 else name


def main_colours(rgb: np.ndarray, most: int = 4) -> list[dict]:
    pixels = cv2.resize(rgb, (80, 80), interpolation=cv2.INTER_AREA).reshape(-1, 3).astype(np.float32)
    k = min(6, len(np.unique(pixels.astype(np.uint8), axis=0)))
    cv2.setRNGSeed(1)
    _, labels, centres = cv2.kmeans(pixels, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0), 2, cv2.KMEANS_PP_CENTERS)
    share = np.bincount(labels.ravel(), minlength=k) / len(pixels)
    found = []
    for n in np.argsort(-share):
        name = _colour_name(centres[n].astype(np.uint8))
        if share[n] >= 0.03 and name not in [c["name"] for c in found]:
            found.append({"name": name, "hex": "#%02x%02x%02x" % tuple(int(x) for x in centres[n])})
    return found[:most]


def chat_bubbles(rgb: np.ndarray) -> list[dict]:
    height, width = rgb.shape[:2]
    background = np.median(np.concatenate([rgb[:, :max(2, width // 100)].reshape(-1, 3), rgb[:, -max(2, width // 100):].reshape(-1, 3)]), axis=0)
    differs = (np.abs(rgb.astype(np.int16) - background).max(axis=2) > 7).astype(np.uint8) * 255
    differs = cv2.morphologyEx(differs, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    contours, _ = cv2.findContours(differs, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    found = []
    for c in contours:
        x, y, w, h = cv2.boundingRect(c)
        solid = cv2.contourArea(c) / (w * h)
        gap_left, gap_right = x, width - x - w
        if w > width * 0.12 and h > height * 0.015 and w < width * 0.93 and solid > 0.75 and abs(gap_left - gap_right) > width * 0.08:
            found.append({"x": x, "y": y, "w": w, "h": h, "side": "left" if gap_left < gap_right else "right"})
    return sorted(found, key=lambda b: b["y"])


def read_words(rgb: np.ndarray) -> list[dict]:
    path = tesseract_path()
    if not path:
        return []
    import pytesseract
    pytesseract.pytesseract.tesseract_cmd = path
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    if np.median(gray) < 110:
        gray = cv2.bitwise_not(gray)
    scale = 2 if max(gray.shape) < 1400 else 1
    if scale > 1:
        gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    try:
        d = pytesseract.image_to_data(gray, config="--psm 11", output_type=pytesseract.Output.DICT, timeout=25)
    except (pytesseract.TesseractError, RuntimeError, OSError):
        return []
    return [{"text": "I" if t == "|" else t, "conf": float(c), "x": x // scale, "y": y // scale, "w": w // scale, "h": h // scale}
            for t, c, x, y, w, h in zip(d["text"], d["conf"], d["left"], d["top"], d["width"], d["height"]) if t.strip() and float(c) > 25]


def _lines(words: list[dict]) -> str:
    lines: list[list[dict]] = []
    for w in sorted(words, key=lambda w: w["y"] + w["h"] / 2):
        middle = w["y"] + w["h"] / 2
        last = lines[-1] if lines else None
        if last and abs(middle - np.mean([v["y"] + v["h"] / 2 for v in last])) < max(w["h"], np.mean([v["h"] for v in last])) * 0.6:
            last.append(w)
        else:
            lines.append([w])
    return "\n".join(" ".join(w["text"] for w in sorted(line, key=lambda w: w["x"])) for line in lines)


def _without_time(text: str) -> str:
    return "\n".join(l for l in (TIME.sub("", line).strip() for line in text.splitlines()) if re.search(r"\w", l))


def look(rgb: np.ndarray) -> dict:
    words = read_words(rgb)
    bubbles = chat_bubbles(rgb)
    rows, used = [], set()
    for b in bubbles:
        inside = [n for n, w in enumerate(words) if b["x"] <= w["x"] + w["w"] / 2 <= b["x"] + b["w"] and b["y"] <= w["y"] + w["h"] / 2 <= b["y"] + b["h"]]
        tall = np.median([words[n]["h"] for n in inside]) if inside else 0
        spoken = [words[n] for n in inside if not (words[n]["h"] < tall * 0.78 and words[n]["x"] > b["x"] + b["w"] * 0.5 and words[n]["y"] > b["y"] + b["h"] * 0.4)]
        text = _without_time(_lines(spoken))
        if text:
            used.update(inside)
            rows.append({"side": b["side"], "text": text})
    text = _lines(words)
    times = sum(bool(TIME.search(line)) for line in text.splitlines())
    is_chat = len(rows) >= 2 and (times >= 1 or len({r["side"] for r in rows}) == 2 or len(used) > len(words) * 0.6)
    sure = float(np.mean([w["conf"] for w in words])) if words else 0.0
    return {"kind": "chat" if is_chat else "design", "rows": rows if is_chat else [], "text": text,
            "sure": round(sure), "blurry": is_blurry(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)), "colours": main_colours(rgb),
            "can_read": bool(tesseract_path())}
