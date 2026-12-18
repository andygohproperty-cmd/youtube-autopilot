"""The owner's taste profile for the QA gate, and the record of how often QA agrees with him.

data/taste/profile.json          rules + check thresholds for every channel
data/taste/<channel>.json        optional per-channel overrides (same keys; rules are added, thresholds replace)
data/taste/qa-log.jsonl          one line per QA run (verdict, score, reasons)
data/taste/owner-log.jsonl       one line per owner verdict (approve / changes + his words)

Each owner verdict with notes is turned into taste rules by Claude (record_feedback), so the next QA run checks
for what he liked or disliked. When QA's verdict has matched his on `graduate_after` videos in a row for a
channel, QA reports that the channel is ready for automatic mode. Only the owner switches it on.
"""
import json
import os
from datetime import datetime, timezone

from .config import DATA_DIR

TASTE = DATA_DIR / "taste"
SHORTS_THRESHOLDS = {"hook_hold_warn": 2, "hook_hold_fail": 3, "body_hold_warn": 4, "body_hold_fail": 7,
                     "card_pct_warn": 8, "card_pct_fail": 18}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _read(path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


def _append(path, rec: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(json.dumps(rec) + "\n")


def load_profile(channel_id: str = "") -> dict:
    prof = json.loads((TASTE / "profile.json").read_text())
    own = TASTE / f"{channel_id}.json"
    if channel_id and own.exists():
        extra = json.loads(own.read_text())
        prof["channel_thresholds"] = extra.get("thresholds", {})
        prof["thresholds"] = {**prof["thresholds"], **prof["channel_thresholds"]}
        prof["rules"] = prof["rules"] + extra.get("rules", [])
    # Recent owner notes ride along verbatim, so a fresh comment counts before it is distilled into a rule.
    notes = [o for o in _read(TASTE / "owner-log.jsonl") if o.get("notes") and o.get("channel") in ("", channel_id)]
    prof["recent_notes"] = notes[-10:]
    prof["rules"] = prof["rules"] + [{"rule": f"Owner said about {o['name']}: \"{o['notes']}\"", "source": o["at"]}
                                     for o in prof["recent_notes"]]
    return prof


def thresholds(profile: dict, is_short: bool) -> dict:
    t = dict(profile["thresholds"])
    if is_short:
        t.update({k: v for k, v in SHORTS_THRESHOLDS.items() if k not in profile.get("channel_thresholds", {})})
    return t


def log_qa(channel_id: str, name: str, result: dict) -> None:
    _append(TASTE / "qa-log.jsonl", {"at": _now(), "channel": channel_id, "name": name, "title": result.get("title"),
                                     "verdict": result["verdict"], "score": result.get("score"),
                                     "reasons": result["reasons"][:12]})


def _last_qa(name: str) -> dict | None:
    runs = [r for r in _read(TASTE / "qa-log.jsonl") if r["name"] == name]
    return runs[-1] if runs else None


def record_feedback(name: str, verdict: str, notes: str = "", channel_id: str = "", learn: bool = True,
                    rules: list[str] | None = None) -> str:
    qa = _last_qa(name)
    channel_id = channel_id or (qa or {}).get("channel") or name.rsplit("-", 1)[0]
    agree = None
    if qa:
        agree = (verdict == "approve") == (qa["verdict"] == "upload")
    _append(TASTE / "owner-log.jsonl", {"at": _now(), "channel": channel_id, "name": name, "verdict": verdict,
                                        "notes": notes, "qa_verdict": (qa or {}).get("verdict"), "agree": agree})
    msg = f"Logged {verdict} for {name}" + ("" if agree is None else f" (QA {'agreed' if agree else 'disagreed'})")
    if rules:   # rules the reviewing Claude session already distilled from his words
        added = add_rules(rules, f"from {name} ({verdict}) {_now()[:10]}")
        msg += "\nNew taste rules: " + "; ".join(added)
    elif learn and (notes or agree is False) and os.environ.get("ANTHROPIC_API_KEY"):
        try:
            added = learn_rules(channel_id, name, verdict, notes, qa)
            if added:
                msg += "\nNew taste rules: " + "; ".join(added)
        except Exception as e:   # logging the verdict matters more than learning from it
            msg += f"\n(taste rules not updated: {e})"
    return msg + "\n" + (graduation_note(channel_id) or "")


def learn_rules(channel_id: str, name: str, verdict: str, notes: str, qa: dict | None) -> list[str]:
    """Ask Claude to turn the owner's verdict into general, checkable rules; append the new ones."""
    import anthropic
    from .llm import MODEL

    path = TASTE / "profile.json"
    prof = json.loads(path.read_text())
    current = "\n".join(f"- {r['rule']}" for r in prof["rules"])
    qa_txt = json.dumps({k: qa.get(k) for k in ("verdict", "score", "reasons")}) if qa else "(no QA run)"
    prompt = f"""The channel owner reviewed video "{name}".
His verdict: {verdict}. His words: "{notes or '(none)'}"
Our QA had said: {qa_txt}

Current taste rules:
{current}

Write 0-3 NEW rules that capture what he likes or dislikes, general enough to apply to future videos and
concrete enough that a reviewer looking at frames + script could check them. Don't repeat or reword an existing
rule. If QA disagreed with him, include a rule that would have made QA agree. Return [] if nothing new."""
    schema = {"type": "object", "additionalProperties": False, "required": ["rules"],
              "properties": {"rules": {"type": "array", "items": {"type": "string"}}}}
    resp = anthropic.Anthropic().messages.create(
        model=MODEL, max_tokens=4000, output_config={"effort": "medium", "format": {"type": "json_schema", "schema": schema}},
        messages=[{"role": "user", "content": prompt}])
    if resp.stop_reason == "refusal":
        return []
    new = json.loads(next(b.text for b in resp.content if b.type == "text"))["rules"][:3]
    return add_rules(new, f"learned from {name} ({verdict}) {_now()[:10]}")


def add_rules(rules: list[str], source: str) -> list[str]:
    path = TASTE / "profile.json"
    prof = json.loads(path.read_text())
    known = {r["rule"].lower() for r in prof["rules"]}
    new = [r for r in rules if r.strip() and r.lower() not in known]
    prof["rules"] += [{"rule": r, "source": source} for r in new]
    path.write_text(json.dumps(prof, indent=1, ensure_ascii=False) + "\n")
    return new


def agreement(channel_id: str) -> tuple[int, int, int]:
    """(streak of agreements up to the latest owner verdict, agreements, verdicts compared)."""
    rows = [o for o in _read(TASTE / "owner-log.jsonl") if o["channel"] == channel_id and o.get("agree") is not None]
    streak = 0
    for o in reversed(rows):
        if not o["agree"]:
            break
        streak += 1
    return streak, sum(o["agree"] for o in rows), len(rows)


def graduation_note(channel_id: str) -> str:
    need = json.loads((TASTE / "profile.json").read_text()).get("graduate_after", 10)
    streak, ok, total = agreement(channel_id)
    if not total:
        return ""
    if streak >= need:
        return (f"QA has agreed with the owner on the last {streak} videos of {channel_id}: ready to go automatic "
                "if he says so (repo var REVIEW_FIRST=false).")
    return f"QA agreed with the owner on {ok}/{total} videos; streak {streak}/{need} before suggesting automatic."


def status_text() -> str:
    chans = sorted({o["channel"] for o in _read(TASTE / "owner-log.jsonl")} |
                   {q["channel"] for q in _read(TASTE / "qa-log.jsonl")})
    return "\n".join(f"{c}: {graduation_note(c) or 'no owner verdicts yet'}" for c in chans) or "No QA runs yet."
