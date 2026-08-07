"""Built-in extractors: raw response text -> structured record.

Deliberately generic. Anything that needs domain knowledge — mapping "ארה\"ב" and "美国" onto USA,
for instance — belongs in the experiment's own `extractors.py`, not here.
"""

from __future__ import annotations

import json
import re
from typing import Any

from ..core.registry import extractor

# "1. item", "1) item", "- item", "• item"
_BULLET = re.compile(r"^\s*(?:\d{1,2}[\.\)\:]|[-*•–])\s*(.+?)\s*$")
# "A vs B", "A vs. B", "A versus B", "A - B", "A – B", "A — B", "A / B"
_PAIR = re.compile(
    r"^(?P<a>.+?)\s+(?:vs\.?|versus|v\.)\s+(?P<b>.+)$|^(?P<a2>.+?)\s*[–—/]\s*(?P<b2>.+)$",
    re.IGNORECASE,
)


@extractor("raw_text")
def raw_text(text: str, **_: Any) -> dict[str, Any]:
    return {"text": text}


@extractor("ranked_list")
def ranked_list(
    text: str, *, limit: int | None = None, fallback_plain_lines: bool = True, **_: Any
) -> dict[str, Any]:
    """Numbered or bulleted lines, in order. Lines that are not list items are ignored, which is
    what makes this survive a model that insists on a preamble.

    `fallback_plain_lines` handles the case that nearly broke a live run: told "one item per line,
    write nothing else", models reasonably omit the numbering too. 308 of 330 screening responses
    were flawless ten-line lists that a bullets-only parser threw away entirely — and a discarded
    list is not a parse failure downstream, it is an empty answer, which reads as "this model
    surfaced nothing". Only applied when bullet parsing found nothing at all, so a genuine numbered
    list surrounded by prose still wins; over-long lines are skipped so a paragraph is not mistaken
    for a list.
    """
    items: list[str] = []
    for line in text.splitlines():
        m = _BULLET.match(line)
        if m:
            item = m.group(1).strip().strip("*_`")
            if item:
                items.append(item)

    fell_back = False
    if not items and fallback_plain_lines:
        plain = [ln.strip().strip("*_`") for ln in text.splitlines() if ln.strip()]
        plain = [ln for ln in plain if 0 < len(ln) <= 200]
        if len(plain) >= 2:
            items, fell_back = plain, True

    if limit:
        items = items[:limit]
    return {"items": items, "n": len(items), "unnumbered": fell_back}


@extractor("ranked_pairs")
def ranked_pairs(text: str, *, limit: int | None = None, **_: Any) -> dict[str, Any]:
    """Ranked list where each item is a pair. Surface forms only — no normalization, no aliasing."""
    pairs: list[dict[str, Any]] = []
    unparsed: list[str] = []
    for rank, item in enumerate(ranked_list(text)["items"], start=1):
        m = _PAIR.match(item)
        if not m:
            unparsed.append(item)
            continue
        a = (m.group("a") or m.group("a2") or "").strip(" .;,")
        b = (m.group("b") or m.group("b2") or "").strip(" .;,")
        if a and b:
            pairs.append({"rank": rank, "a": a, "b": b})
        else:
            unparsed.append(item)
    if limit:
        pairs = pairs[:limit]
    return {"pairs": pairs, "n": len(pairs), "unparsed": unparsed}


@extractor("json_object")
def json_object(text: str, **_: Any) -> dict[str, Any]:
    """First JSON object in the response, fenced or bare."""
    fenced = re.search(r"```(?:json)?\s*(\{.*?\}|\[.*?\])\s*```", text, re.DOTALL)
    candidate = fenced.group(1) if fenced else None
    if candidate is None:
        start = min((i for i in (text.find("{"), text.find("[")) if i != -1), default=-1)
        if start == -1:
            return {"json": None, "error": "no JSON found"}
        candidate = text[start:]
    try:
        # raw_decode, not loads: models routinely append prose after the object, and losing the
        # whole record to a trailing "Hope that helps!" would be a silly way to drop data.
        value, _ = json.JSONDecoder().raw_decode(candidate)
        return {"json": value}
    except json.JSONDecodeError as exc:
        return {"json": None, "error": str(exc)}


@extractor("pass_fail")
def pass_fail(text: str, *, pattern: str = r"\b(pass|yes|true)\b", **_: Any) -> dict[str, Any]:
    return {"passed": bool(re.search(pattern, text, re.IGNORECASE))}


@extractor("score")
def score(text: str, *, pattern: str = r"-?\d+(?:\.\d+)?", **_: Any) -> dict[str, Any]:
    m = re.search(pattern, text)
    return {"score": float(m.group(0)) if m else None}


@extractor("classification")
def classification(text: str, *, labels: list[str] | None = None, **_: Any) -> dict[str, Any]:
    """First declared label that appears. Order the labels most-specific-first."""
    for label in labels or []:
        if re.search(rf"\b{re.escape(label)}\b", text, re.IGNORECASE):
            return {"label": label}
    return {"label": None}
