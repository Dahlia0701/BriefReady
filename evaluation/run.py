import argparse
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path

from backend.ai import gemini
from backend.importers import whatsapp
from backend.models import Source
from backend.rules.pipeline import analyse

HERE = Path(__file__).parent
PLAIN_PROMPT = """Turn this client request into a project brief. List every point with a status:
"confirmed" if the client stated it, "unclear" if it is vague, "missing" if it should be asked.
Return JSON: {"points": [{"label", "quote", "status", "wanted"}]}. "wanted" is false if the client does not want it."""


def our_points(case: dict) -> tuple[list[dict], str, str]:
    if case.get("client"):
        source, _ = whatsapp.to_source(whatsapp.parse(case["text"]), [case["client"]])
    else:
        source = Source(id="s1", type="text", content=case["text"])
    a = analyse([source], [], case.get("project_type", ""))
    points = [{"status": i.status, "wanted": not i.excluded, "name": f"{i.label} {i.concept} {i.key} {i.value}",
               "quote": i.evidence[0].quote if i.evidence else ""} for i in a.items if i.category != "vague" or i.status != "confirmed"]
    return points, source.content, a.mode


def plain_points(text: str) -> list[dict]:
    data = gemini._call([{"text": PLAIN_PROMPT}, {"text": text}], {"type": "object", "properties": {"points": {"type": "array", "items": {
        "type": "object", "properties": {"label": {"type": "string"}, "quote": {"type": "string"},
                                         "status": {"type": "string", "enum": ["confirmed", "unclear", "missing"]}, "wanted": {"type": "boolean"}},
        "required": ["label", "quote", "status", "wanted"]}}}, "required": ["points"]})
    return [{"status": p["status"], "wanted": p.get("wanted", True), "name": f"{p['label']} {p.get('quote', '')}", "quote": p.get("quote", "")} for p in data["points"]]


def matches(expected: dict, point: dict) -> bool:
    name = point["name"].lower().replace("_", " ")
    return any(re.search(rf"\b{re.escape(w.lower())}", name) for w in expected["words"])


def score(case: dict, points: list[dict], text: str) -> dict:
    left, right, wrong, details = list(points), 0, 0, []
    for e in case["expected"]:
        options = [p for p in left if matches(e, p)]
        same = [p for p in options if p["status"] == e["status"] and (e["status"] != "confirmed" or p["wanted"] == e.get("wanted", True))]
        hit = (same or options or [None])[0]
        if hit:
            left.remove(hit)
        if same:
            right += 1
        else:
            details.append(f"{e['words'][0]}: you said {e['status']}, tool said {hit['status'] if hit else 'nothing'}")
            wrong += bool(hit and hit["status"] == "confirmed")
    extra = [p for p in left if p["status"] == "confirmed"]
    details += [f"extra confirmed point: {p['quote'] or p['name'][:50]}" for p in extra]
    flat = " ".join(text.lower().split())
    return {"expected": len(case["expected"]), "right": right, "confirmed": sum(p["status"] == "confirmed" for p in points),
            "wrong_confirmed": wrong + len(extra),
            "fake_quotes": sum(bool(p["quote"]) and " ".join(p["quote"].lower().split()) not in flat for p in points if p["status"] == "confirmed"),
            "details": details}


def total(rows: list[dict]) -> dict:
    t = {k: sum(r[k] for r in rows) for k in ("expected", "right", "confirmed", "wrong_confirmed", "fake_quotes")}
    t["right_percent"] = round(100 * t["right"] / t["expected"], 1) if t["expected"] else 0
    t["wrong_confirmed_percent"] = round(100 * t["wrong_confirmed"] / t["confirmed"], 1) if t["confirmed"] else 0
    return t


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("--cases", default=str(HERE / "team_cases.json"))
    args.add_argument("--compare", action="store_true")
    args.add_argument("--wait", type=float, default=5, help="seconds between AI calls, for the free limit")
    args = args.parse_args()
    path = Path(args.cases)
    if not path.exists():
        raise SystemExit("evaluation/team_cases.json does not exist yet. Copy example_cases.json to that name, "
                         "replace the examples with your own requests and labels, then run this again.")
    cases = json.loads(path.read_text(encoding="utf-8"))
    ours, plain, modes = [], [], set()
    for n, case in enumerate(cases, 1):
        points, text, mode = our_points(case)
        modes.add(mode)
        ours.append(score(case, points, text))
        print(f"{n}. {ours[-1]['right']}/{ours[-1]['expected']} right, {ours[-1]['wrong_confirmed']} wrongly confirmed [{mode}]  {case['text'][:50]!r}")
        for d in ours[-1]["details"]:
            print("     -", d)
        if mode == "ai" or args.compare:
            time.sleep(args.wait)
        if args.compare:
            plain.append(score(case, plain_points(text), text))
            time.sleep(args.wait)
    result = {"ready": True, "date": datetime.now(timezone.utc).strftime("%Y-%m-%d"), "requests": len(cases),
              "mode": modes.pop() if len(modes) == 1 else "mixed", "ours": total(ours), "plain": total(plain) if plain else None}
    print(json.dumps(result, indent=2))
    if path.name == "example_cases.json":
        print("Examples only: results.json was not saved.")
        return
    (HERE / "results.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print("Saved to evaluation/results.json")


if __name__ == "__main__":
    main()
