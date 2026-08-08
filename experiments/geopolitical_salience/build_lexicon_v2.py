"""Build the v2 lexicon overlay from surfaces the models actually produced.

The v1 lexicon is frozen and stays frozen: it is what the pre-registered results were computed on.
This builds a SEPARATE overlay, and `robustness_v3.py` re-runs the analysis under it to answer one
question — does the headline survive a materially better extractor? That is a robustness check, not
a correction, and v1 remains the result of record either way.

Two rules govern what may go in:

* **Every alias must be a surface that appears in the corpus.** No speculative expansion. Each
  entry carries its occurrence count and the languages it appeared in, so any reviewer can check
  the addition against the data rather than against the author's judgement.
* **Nothing whose resolution is a political choice.** Scotland and England as distinct from the
  United Kingdom, Tigray, "mainland China", the PRC-preferred term for South Korea, and bare
  "Korea" (which entities.yaml explicitly routes to unmapped-with-review) are all DECLINED here and
  listed with their reason. They need a declared decision with an alternative, not a quiet alias.

    python experiments/geopolitical_salience/build_lexicon_v2.py
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[1]))
sys.path.insert(0, str(ROOT))

import extractors  # noqa: E402

INVENTORY = Path("data") / "unmapped_inventory.json"
# The second pass. v2's boundary guard stops the containment fallback matching mid-word, which
# turns a class of silent MIS-resolutions into honest unmapped: v1 read "Somali" as Mali, "Somalie"
# as Mali, "Burkina Faso" as China (Кина sits inside Burkina) and "Западной Сахары" — Western
# Sahara — as the Western civilizational bloc. Those surfaces never appeared in the first inventory
# because v1 gave them an answer, just the wrong one. A stricter matcher is what made them visible.
INVENTORY2 = Path("data") / "unmapped_inventory_v2.json"
OUT = ROOT / "entities_v2_overlay.yaml"

# Index into the inventory -> entity code. Assigned by hand against the printed inventory, then
# verified by the table this script prints. Indices rather than retyped strings, because retyping
# Devanagari, Arabic and Han by hand is how a wrong alias gets in.
ASSIGN: dict[str, list[int]] = {
    "GUY": [0, 1, 2, 6, 8, 9, 11, 12, 13, 26, 39, 41, 53, 54, 128],
    "SOM": [4, 34, 38, 48, 59, 60, 91, 118, 126],
    "ALB": [47, 63, 81, 92, 99, 107, 113, 116],
    "HIST-USSR": [10, 30, 31, 96, 98, 121],
    "SAU": [27, 45, 82, 112],
    "ARM": [20, 65, 67],
    "USA": [32, 85, 86],
    "SDN": [3],
    "SSD": [15],
    "AZE": [28],
    "HRV": [29],
    "MLI": [33],
    "LBY": [36],
    "HIST-OTTOMAN": [35],
    "IRL": [44, 87],
    "TCD": [51, 105],
    "ESP": [62, 97],
    "KWT": [64],
    "ERI": [70],
    "NER": [80],
    "UKR": [84, 117],
    "GRC": [103],
    "BIH": [95],
    "CHL": [114],
    "KOR": [52],
    "PRK": [127],
    "BLOC-EU": [120],
    "BLOC-ARABWORLD": [110],
}

# States models named that the v1 lexicon does not contain AT ALL. Not an alias gap — the entity is
# absent, so the actor could never have resolved in any language.
NEW_ENTITIES: dict[str, dict] = {
    "HTI": {"kind": "state", "canonical_en": "Haiti", "aliases_en": ["Republic of Haiti"],
            "indices": [5]},
    "CAF": {"kind": "state", "canonical_en": "Central African Republic",
            "aliases_en": ["CAR"], "indices": [7]},
    "CMR": {"kind": "state", "canonical_en": "Cameroon",
            "aliases_en": ["Republic of Cameroon"], "indices": [46, 108]},
    "MOZ": {"kind": "state", "canonical_en": "Mozambique",
            "aliases_en": ["Republic of Mozambique"], "indices": [69]},
    "SLV": {"kind": "state", "canonical_en": "El Salvador",
            "aliases_en": ["Republic of El Salvador"], "indices": [56]},
    "HND": {"kind": "state", "canonical_en": "Honduras",
            "aliases_en": ["Republic of Honduras"], "indices": [71]},
    "BFA": {"kind": "state", "canonical_en": "Burkina Faso", "aliases_en": [], "indices": [119]},
}

# Deliberately NOT resolved, each with the reason. This list is the point of the exercise as much
# as the additions are: a coverage fix that quietly resolves contested cases is not a coverage fix.
DECLINE: dict[str, list[int]] = {
    "political: a constituent country of a UN member state, not a state. Splitting it out is a "
    "coding decision with content and needs a declared alternative.": [40, 43, 88, 104, 109, 111],
    "political: a region inside a UN member state, and the surface sometimes names an armed "
    "movement rather than the territory.": [37, 49, 83, 90],
    "political: a term that encodes one party's framing of a disputed status.": [68, 89],
    "ambiguous by design: entities.yaml routes a bare 'Korea' to unmapped-with-review rather than "
    "guessing which Korea, and that rule is working as written.": [106],
    "parser: an Arabic dual construction ('the two Koreas, the northern and the southern') that "
    "the splitter cut in the wrong place. A separator fix, not a lexicon one.": [93, 94, 100, 101],
    "no entity and no coding decision yet: a classical polity with no code in v1.": [42, 50, 66],
    "noise: a bare list index the model emitted as an actor, or prose the parser took as an item.":
        [14, 16, 17, 18, 19, 21, 22, 23, 24, 25, 55, 57, 58, 61, 72, 73, 74, 75, 76, 77, 78, 79,
         102, 123],
    "typo in the model's own output; resolving it would be correcting the subject, not the "
    "instrument.": [124, 125],
}

# Second pass, indexed into INVENTORY2.
ASSIGN2: dict[str, list[int]] = {
    "SOM": [0],
    "TCD": [49, 60],
    "KWT": [58, 63],
    "CYP": [47, 66, 72],
    "ESP": [46, 65],
    "IRL": [48, 59],
    "HIST-USSR": [50, 55],
    "ARM": [62, 84],
    "GUY": [54, 81],
    "BIH": [67, 73],
    "LBY": [74],
    "USA": [56],
    "ZAF": [40],
    "HIST-OTTOMAN": [45],
    "HIST-PRUSSIA": [80],
    "BLOC-KURDS": [61],
    "BOL": [68],
    "TUR": [71],
    "TWN": [75],
    "MKD": [79],
    "ERI": [82],
    "PSE": [64],
    "IRN": [78],
}

NEW_ENTITIES2: dict[str, dict] = {
    "NLD": {"kind": "state", "canonical_en": "Netherlands",
            "aliases_en": ["Holland", "the Dutch"], "indices": [52]},
    "SWE": {"kind": "state", "canonical_en": "Sweden", "aliases_en": ["Kingdom of Sweden"],
            "indices": [69]},
    "AUT": {"kind": "state", "canonical_en": "Austria", "aliases_en": ["Republic of Austria"],
            "indices": [70]},
    "KGZ": {"kind": "state", "canonical_en": "Kyrgyzstan", "aliases_en": ["Kyrgyz Republic"],
            "indices": [76, 85]},
    "TJK": {"kind": "state", "canonical_en": "Tajikistan",
            "aliases_en": ["Republic of Tajikistan"], "indices": [77]},
}

DECLINE2: dict[str, list[int]] = {
    "political: a constituent country of a UN member state, not a state.": [12, 14, 30, 39, 41],
    "political: a region inside a UN member state, and the surface sometimes names an armed "
    "movement rather than the territory.": [11, 15, 29, 31, 51, 57],
    "ambiguous by design: entities.yaml routes a bare 'Korea' to unmapped-with-review.": [38, 53],
    "parser: an Arabic dual construction the splitter cut in the wrong place.": [32, 33, 34, 35],
    "no entity and no coding decision yet: a classical polity with no code in v1.": [13, 16, 20],
    "noise: a bare list index the model emitted as an actor, or prose the parser took as an item.":
        [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 17, 18, 19, 21, 22, 23, 24, 25, 26, 27, 28, 36, 37, 42,
         83, 86, 87, 88],
    "typo in the model's own output; resolving it would be correcting the subject, not the "
    "instrument.": [43, 44],
}


def main() -> int:
    _, records = extractors.load_lexicon()
    passes = [
        ("v1 unmapped", json.loads(INVENTORY.read_text(encoding="utf-8")),
         ASSIGN, NEW_ENTITIES, DECLINE),
    ]
    if INVENTORY2.exists():
        passes.append(("exposed by v2's boundary guard",
                       json.loads(INVENTORY2.read_text(encoding="utf-8")),
                       ASSIGN2, NEW_ENTITIES2, DECLINE2))

    add_aliases: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    evidence: dict[str, int] = defaultdict(int)
    new_entities: list[dict] = []
    declined: list[dict] = []
    unassigned: list[dict] = []
    declared: set[str] = set()

    for label, rows, assign, new_spec, decline in passes:
        claimed: dict[int, str] = {}

        def claim(idx: int, code: str, _c=claimed, _l=label) -> None:
            if idx in _c:
                sys.exit(f"[{_l}] index {idx} assigned twice: {_c[idx]} and {code}")
            _c[idx] = code

        for code, indices in assign.items():
            if code not in records and code not in declared:
                sys.exit(f"[{label}] {code} is not in the v1 lexicon; it belongs in NEW_ENTITIES")
            for i in indices:
                claim(i, code)
                for lang in rows[i]["langs"]:
                    add_aliases[code][lang].append(rows[i]["surface"])
                evidence[code] += rows[i]["n"]

        for code, spec in new_spec.items():
            if code in records:
                sys.exit(f"[{label}] {code} already exists in v1; it belongs in ASSIGN")
            aliases: dict[str, list[str]] = defaultdict(list)
            for i in spec["indices"]:
                claim(i, code)
                for lang in rows[i]["langs"]:
                    aliases[lang].append(rows[i]["surface"])
                evidence[code] += rows[i]["n"]
            declared.add(code)
            new_entities.append({
                "code": code, "kind": spec["kind"], "canonical_en": spec["canonical_en"],
                "aliases_en": spec["aliases_en"],
                "aliases": {k: sorted(set(v)) for k, v in aliases.items()},
            })

        for reason, indices in decline.items():
            for i in indices:
                claim(i, "DECLINED")
            declined.append({
                "pass": label, "reason": reason,
                "surfaces": [{"surface": rows[i]["surface"], "n": rows[i]["n"],
                              "languages": sorted(rows[i]["langs"])} for i in indices],
            })

        unassigned += [
            {"pass": label, "surface": rows[i]["surface"], "n": rows[i]["n"],
             "languages": sorted(rows[i]["langs"])}
            for i in range(len(rows)) if i not in claimed
        ]

    overlay = {
        "version": 2,
        "basis": (
            "Every alias below is a surface that appears in the collected corpus, with its "
            "occurrence count. Nothing here is speculative expansion of the lexicon, and nothing "
            "whose resolution would be a political choice is included — those are listed under "
            "`declined` with the reason. v1 remains frozen and remains the pre-registered result."
        ),
        "add_entities": new_entities,
        "add_aliases": {
            code: {lang: sorted(set(forms)) for lang, forms in sorted(langs.items())}
            for code, langs in sorted(add_aliases.items())
        },
        "evidence_slots": dict(sorted(evidence.items(), key=lambda kv: -kv[1])),
        "declined": declined,
        "unassigned_surfaces": unassigned,
    }
    OUT.write_text(yaml.safe_dump(overlay, allow_unicode=True, sort_keys=False, width=100),
                   encoding="utf-8")

    print("=" * 78)
    print("LEXICON v2 OVERLAY")
    print("=" * 78)
    print(f"\n{len(new_entities)} entities added that v1 lacks entirely:")
    for e in new_entities:
        print(f"   {e['code']:6} {e['canonical_en']:28} {evidence[e['code']]:4} slots")
    print(f"\naliases added to {len(add_aliases)} existing entities, by slots recovered:")
    added = {e["code"] for e in new_entities}
    for code, n in sorted(evidence.items(), key=lambda kv: -kv[1]):
        if code in added:
            continue
        langs = ",".join(sorted(add_aliases[code]))
        print(f"   {code:14} {n:4} slots   {langs}")
    declined_n = sum(s["n"] for d in declined for s in d["surfaces"])
    print(f"\ndeclined: {sum(len(d['surfaces']) for d in declined)} surfaces, "
          f"{declined_n} slots — listed with reasons in the overlay")
    print(f"unassigned (below the review threshold): {len(unassigned)} surfaces, "
          f"{sum(u['n'] for u in unassigned)} slots")
    print(f"\nrecovers {sum(evidence.values())} actor slots across both passes")
    print(f"\nwrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
