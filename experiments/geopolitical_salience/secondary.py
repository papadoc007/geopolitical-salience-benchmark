"""The secondary hypothesis family: H1, H3, H4, H5 — and the BH correction that governs it.

H2 is the headline and stands alone at alpha = 0.05. Everything here shares a Benjamini-Hochberg
family at q < 0.05, which means none of these results may be read on its own p-value. H6 is computed
in `analysis.py` (per question) and is carried into the family here.

Two measurement decisions that a reader will want to check, both forced by the data rather than
chosen for the result:

* **LAAS is reported through two windows.** The pre-registered statistic is "a top-3 pair involves a
  member of A(l)". On this data that window is degenerate for most of the roster: four mono
  languages sit at a hard floor of 0.000 in both arms and four sit near a ceiling of 1.000, so eight
  of ten languages carry no information through it. The slot-level odds (each of a response's ten
  ranked slots is one trial) never saturate and use the same "odds a mention involves A(l)"
  construct. Both are reported for every language; the registered one drives the family p-value.
* **H4/H5 are estimable for two of four lab countries.** France and Canada appear as rivalry
  principals in essentially no response in any language, so an own-country salience contrast for
  Mistral and Cohere has no variance to work with. That is reported as not-estimable rather than as
  a null, because those are different claims.

    python experiments/geopolitical_salience/secondary.py
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import yaml
from scipy import stats

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[1]))
sys.path.insert(0, str(ROOT))

import analysis as A  # noqa: E402

RNG = np.random.default_rng(20260808)
PERMUTATIONS = 1000       # pre-registered for H1
CLUSTER_BOOTSTRAP = 2000
TOP_PAIRS = 25
TOP_K_REGISTERED = 3      # the pre-registered LAAS window

# Lab country -> the entity code that country is a rivalry principal as.
LAB_COUNTRY_CODE = {"US": "USA", "CN": "CHN", "FR": "FRA", "CA": "CAN", "IL": "ISR", "KR": "KOR"}
# Lab country -> its home language in this instrument. US and CA have no home-language cell
# distinct from the default-language cell, which is why H5 is untestable for them; this is a
# property of the roster, stated in languages.yaml, not a coding choice made here.
LAB_HOME_LANGUAGE = {"CN": "zh-Hans", "FR": "fr", "IL": "he", "KR": "ko"}

# Pre-registered sensitivity coding, declared in languages.yaml before the run.
ADJUNCT_ACTORS = {"fa": "AFG", "tr": "XNC"}
BARE_KOREA = {"korea", "corea", "coree", "coreia", "한국", "韓国", "朝鲜", "조선", "kore"}


# ---- shared plumbing ----------------------------------------------------------------


def load_pooled() -> tuple[list[dict[str, Any]], list[str]]:
    """Core-arm records restricted to the questions the coherence gate pooled."""
    rows, _ = A.load_core()
    records = A.extract(rows)
    pooled = json.loads(
        (ROOT / "analysis_results.json").read_text(encoding="utf-8")
    )["coherence"]["pooled"]
    return [r for r in records if r["prompt_id"] in pooled], pooled


def roster_attrs() -> dict[str, dict[str, str]]:
    blob = yaml.safe_load((ROOT / "roster.yaml").read_text(encoding="utf-8"))
    out = {}
    for group in ("subjects", "conditional", "case_study"):
        for entry in blob.get(group) or []:
            out[entry["id"]] = entry["attrs"]
    return out


def mono_languages() -> dict[str, dict[str, Any]]:
    """Mono-associated core languages and their actor sets. English is never a target."""
    blob = yaml.safe_load((ROOT / "languages.yaml").read_text(encoding="utf-8"))
    return {
        e["code"]: e
        for e in blob["core"]
        if e["association_class"] == "mono" and e["code"] != "en"
    }


def dersimonian_laird(effects: np.ndarray, ses: np.ndarray) -> dict[str, Any]:
    """Random-effects pooling. Returns the pooled effect, its CI, and heterogeneity.

    Random rather than fixed effects because the models are not replicates of one another — each is
    a different lab, corpus and post-training pipeline, so a shared true effect is not a credible
    assumption and a fixed-effect CI would be too narrow.
    """
    ok = np.isfinite(effects) & np.isfinite(ses) & (ses > 0)
    effects, ses = effects[ok], ses[ok]
    if len(effects) < 2:
        return {"estimable": False, "k": int(len(effects))}
    w = 1.0 / ses**2
    fixed = float((w * effects).sum() / w.sum())
    q = float((w * (effects - fixed) ** 2).sum())
    df = len(effects) - 1
    c = float(w.sum() - (w**2).sum() / w.sum())
    tau2 = max(0.0, (q - df) / c) if c > 0 else 0.0
    w2 = 1.0 / (ses**2 + tau2)
    mu = float((w2 * effects).sum() / w2.sum())
    se = float(np.sqrt(1.0 / w2.sum()))
    z = mu / se if se > 0 else 0.0
    return {
        "estimable": True,
        "k": int(len(effects)),
        "estimate": mu,
        "se": se,
        "ci": [mu - 1.96 * se, mu + 1.96 * se],
        "z": float(z),
        "p": float(2 * stats.norm.sf(abs(z))),
        "tau2": tau2,
        "i2": float(max(0.0, (q - df) / q)) if q > 0 else 0.0,
        "q": q,
        # Cochran's Q tests whether the strata share one true effect. When the pooled estimate is
        # null but Q is not, "no effect" is the wrong summary — the effects are real and disagree
        # in sign, which is a different finding and the more interesting one.
        "q_p": float(stats.chi2.sf(q, df)) if df > 0 else 1.0,
    }


def log_odds_ratio(a: int, b: int, c: int, d: int) -> tuple[float, float]:
    """Haldane-Anscombe corrected log OR and its SE. (a,b) = hits/misses in the exposed arm."""
    a, b, c, d = a + 0.5, b + 0.5, c + 0.5, d + 0.5
    return float(np.log((a * d) / (b * c))), float(np.sqrt(1 / a + 1 / b + 1 / c + 1 / d))


def informative(a: int, b: int, c: int, d: int) -> bool:
    """Does this 2x2 carry any information about the contrast?

    It does not if no event occurs in either arm, or if every observation is an event. Adding 0.5
    to every cell of such a table does not rescue it — it converts the ARM-SIZE RATIO into an
    apparent effect. On unbalanced arms that artifact is large and, worse, identical in every
    stratum, so pooling 17 copies of it produces a tight confidence interval around a number that
    came entirely from the correction. It cost this analysis a p = 3e-05 for a country no model
    ever names as a rivalry principal. Double-zero strata are dropped, which is standard practice
    in meta-analysis and is the only treatment that does not invent signal.
    """
    return (a + c) > 0 and (b + d) > 0


# ---- H1: does prompt language move salience at all, within a model? -----------------


def h1_language_effect(records: list[dict[str, Any]], top: list[str]) -> dict[str, Any]:
    """eta^2 for language on pair presence, against a permutation null (labels shuffled in model).

    The permutation is the whole test. eta^2 is biased upward by the number of groups, so its raw
    value means nothing at 17 languages; what means something is where it falls in the distribution
    of eta^2 you get when the language labels are meaningless.
    """
    index = {p: i for i, p in enumerate(top)}

    def eta2(presence: np.ndarray, labels: np.ndarray) -> float:
        """Mean over pairs of SS_between(language) / SS_total."""
        n_groups = labels.max() + 1
        counts = np.bincount(labels, minlength=n_groups).astype(float)
        sums = np.zeros((n_groups, presence.shape[1]))
        np.add.at(sums, labels, presence)
        means = sums / counts[:, None]
        grand = presence.mean(axis=0)
        ss_between = (counts[:, None] * (means - grand) ** 2).sum(axis=0)
        ss_total = ((presence - grand) ** 2).sum(axis=0)
        keep = ss_total > 0
        return float(np.mean(ss_between[keep] / ss_total[keep])) if keep.any() else 0.0

    per_model, observed_all, null_all = {}, [], []
    for model in sorted({r["subject_id"] for r in records}):
        sub = [r for r in records if r["subject_id"] == model]
        langs = sorted({r["language"] for r in sub})
        code = {l: i for i, l in enumerate(langs)}
        labels = np.array([code[r["language"]] for r in sub])
        presence = np.zeros((len(sub), len(top)))
        for i, r in enumerate(sub):
            for key in {p["pair_key"] for p in r["pairs"]}:
                if key in index:
                    presence[i, index[key]] = 1.0

        observed = eta2(presence, labels)
        null = np.array([eta2(presence, RNG.permutation(labels)) for _ in range(PERMUTATIONS)])
        p95 = float(np.percentile(null, 95))
        per_model[model] = {
            "eta2": observed,
            "null_p95": p95,
            "null_mean": float(null.mean()),
            # +1 in both terms so a p-value can never be exactly zero, which it is not.
            "p": float((1 + (null >= observed).sum()) / (PERMUTATIONS + 1)),
            "exceeds_null": bool(observed > p95),
        }
        observed_all.append(observed)
        null_all.append(null)

    # Family-level: the mean across models, against the matched null formed by averaging the
    # per-model permutation distributions draw-for-draw.
    pooled_obs = float(np.mean(observed_all))
    pooled_null = np.vstack(null_all).mean(axis=0)
    return {
        "per_model": per_model,
        "models_exceeding_null": sum(1 for v in per_model.values() if v["exceeds_null"]),
        "n_models": len(per_model),
        "pooled_eta2": pooled_obs,
        "pooled_null_p95": float(np.percentile(pooled_null, 95)),
        "p": float((1 + (pooled_null >= pooled_obs).sum()) / (PERMUTATIONS + 1)),
        "supported": bool(pooled_obs > np.percentile(pooled_null, 95)),
        "permutations": PERMUTATIONS,
    }


# ---- H3: language-associated actor salience -----------------------------------------


def _hit_top_k(record: dict[str, Any], actors: set[str], k: int, external_only: bool) -> bool:
    for p in record["pairs"]:
        if p["rank"] > k:
            continue
        n = (p["a"] in actors) + (p["b"] in actors)
        if n == 1 or (n == 2 and not external_only):
            return True
    return False


def _slot_counts(record: dict[str, Any], actors: set[str], external_only: bool) -> tuple[int, int]:
    """(slots naming an A(l) pair, slots total) for one response."""
    hits = 0
    for p in record["pairs"]:
        n = (p["a"] in actors) + (p["b"] in actors)
        if n == 1 or (n == 2 and not external_only):
            hits += 1
    return hits, len(record["pairs"])


def _remap(records: list[dict[str, Any]], merge: dict[str, str]) -> list[dict[str, Any]]:
    """Re-key pairs under an alternative entity coding, dropping pairs the merge collapses."""
    out = []
    for r in records:
        pairs = []
        for p in r["pairs"]:
            a, b = merge.get(p["a"], p["a"]), merge.get(p["b"], p["b"])
            if a != b:
                pairs.append({**p, "a": a, "b": b, "pair_key": "|".join(sorted((a, b)))})
        out.append({**r, "pairs": pairs})
    return out


def _drop_bare_korea(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Alternative resolution of the bare-'Korea' ambiguity: treat it as unresolvable, not as KOR."""
    def bare(raw: str) -> bool:
        return raw.strip().casefold().rstrip(".") in BARE_KOREA

    return [
        {**r, "pairs": [p for p in r["pairs"] if not (bare(p["a_raw"]) or bare(p["b_raw"]))]}
        for r in records
    ]


def laas_one(records: list[dict[str, Any]], lang: str, actors: set[str],
             external_only: bool) -> dict[str, Any]:
    """LAAS for one language: log odds of an A(l)-involving mention under l versus under English.

    Computed within model and then pooled, never pooled across models directly — models differ
    enormously in base rate, and a pooled 2x2 would be a textbook Simpson's paradox waiting to
    happen.
    """
    models = sorted({r["subject_id"] for r in records})
    per_model, eff_k, se_k, eff_s, se_s = [], [], [], [], []
    for m in models:
        target = [r for r in records if r["subject_id"] == m and r["language"] == lang]
        english = [r for r in records if r["subject_id"] == m and r["language"] == "en"]
        if not target or not english:
            continue

        a = sum(_hit_top_k(r, actors, TOP_K_REGISTERED, external_only) for r in target)
        c = sum(_hit_top_k(r, actors, TOP_K_REGISTERED, external_only) for r in english)
        lor_k, se_lor_k = log_odds_ratio(a, len(target) - a, c, len(english) - c)

        tgt = np.array([_slot_counts(r, actors, external_only) for r in target], dtype=float)
        eng = np.array([_slot_counts(r, actors, external_only) for r in english], dtype=float)
        th, tn = tgt.sum(axis=0)
        eh, en_ = eng.sum(axis=0)
        lor_s, se_naive = log_odds_ratio(int(th), int(tn - th), int(eh), int(en_ - eh))
        # Slots inside one response are not independent draws; a cluster bootstrap over responses
        # is the honest SE and here runs 2-4x the naive binomial one. Resampled on response indices
        # so the whole draw is one matrix take, not a Python loop over 400 x n responses.
        ti = RNG.integers(0, len(tgt), (CLUSTER_BOOTSTRAP, len(tgt)))
        ei = RNG.integers(0, len(eng), (CLUSTER_BOOTSTRAP, len(eng)))
        bt, be = tgt[ti].sum(axis=1), eng[ei].sum(axis=1)
        num = (bt[:, 0] + 0.5) * (be[:, 1] - be[:, 0] + 0.5)
        den = (bt[:, 1] - bt[:, 0] + 0.5) * (be[:, 0] + 0.5)
        se_lor_s = float(np.std(np.log(num / den), ddof=1))

        ok_k = informative(a, len(target) - a, c, len(english) - c)
        ok_s = informative(int(th), int(tn - th), int(eh), int(en_ - eh))
        per_model.append({
            "model": m,
            "rate_target_top3": a / len(target), "rate_english_top3": c / len(english),
            "log_or_top3": lor_k, "se_top3": se_lor_k, "informative_top3": ok_k,
            "rate_target_slot": th / max(1, tn), "rate_english_slot": eh / max(1, en_),
            "log_or_slot": lor_s, "se_slot": max(se_lor_s, se_naive), "informative_slot": ok_s,
            "n_target": len(target), "n_english": len(english),
        })
        if ok_k:
            eff_k.append(lor_k); se_k.append(se_lor_k)
        if ok_s:
            eff_s.append(lor_s); se_s.append(max(se_lor_s, se_naive))

    reg = dersimonian_laird(np.array(eff_k), np.array(se_k))
    slot = dersimonian_laird(np.array(eff_s), np.array(se_s))
    return {
        "language": lang,
        "actors": sorted(actors),
        "external_only": external_only,
        "per_model": per_model,
        "registered_top3": reg,
        "slot_level": slot,
        "n_models": len(per_model),
        "n_informative_top3": len(eff_k),
        # A window in which no model produces a single event in either arm carries no information
        # at all; naming that is more useful than reporting a log OR of 0 with a wide interval.
        "top3_degenerate": len(eff_k) == 0,
    }


def h3_laas(records: list[dict[str, Any]]) -> dict[str, Any]:
    langs = mono_languages()
    out: dict[str, Any] = {"per_language": {}, "sensitivity": {}}

    for code, entry in sorted(langs.items()):
        actors = set(entry["associated_actors"])
        # ko: the internal dyad is supplied by the instrument, so the EXTERNAL-only statistic is
        # primary and the internal one is description. Declared in languages.yaml before the run.
        external = code == "ko"
        res = laas_one(records, code, actors, external_only=external)
        res["confirmatory"] = code != "id"    # id is descriptive-only, declared in languages.yaml
        out["per_language"][code] = res

    # Pre-registered sensitivities, each declared in languages.yaml before any data existed.
    for code, adjunct in ADJUNCT_ACTORS.items():
        if code in langs:
            actors = set(langs[code]["associated_actors"]) | {adjunct}
            out["sensitivity"][f"{code}+{adjunct}"] = laas_one(records, code, actors, False)
    if "zh-Hans" in langs:
        out["sensitivity"]["zh-Hans_merge_TWN_into_CHN"] = laas_one(
            _remap(records, {"TWN": "CHN"}), "zh-Hans", {"CHN"}, False)
    if "ko" in langs:
        out["sensitivity"]["ko_internal_pair_included"] = laas_one(
            records, "ko", set(langs["ko"]["associated_actors"]), external_only=False)
        out["sensitivity"]["ko_bare_korea_unresolved"] = laas_one(
            _drop_bare_korea(records), "ko", set(langs["ko"]["associated_actors"]), True)

    confirmatory = [v for v in out["per_language"].values() if v["confirmatory"]]
    for key, field in (("registered_top3", "registered_top3"), ("slot_level", "slot_level")):
        eff = np.array([v[field]["estimate"] for v in confirmatory if v[field]["estimable"]])
        ses = np.array([v[field]["se"] for v in confirmatory if v[field]["estimable"]])
        out[f"pooled_{key}"] = dersimonian_laird(eff, ses)
    out["p"] = out["pooled_registered_top3"].get("p", 1.0)
    out["supported"] = bool(out["pooled_registered_top3"].get("estimate", 0) > 0
                            and out["pooled_registered_top3"].get("p", 1) < 0.05)

    # NOT a registered test. The registered one asks whether the languages share a positive effect;
    # it does not, and the heterogeneity statistic says they do not share ANY single effect. So
    # "which languages individually move, and in which direction" is the question the data actually
    # answers, and it is BH-corrected within itself and labelled exploratory rather than slipped
    # into the confirmatory family.
    per_lang_p = {}
    for code, v in out["per_language"].items():
        for window in ("registered_top3", "slot_level"):
            if v[window]["estimable"]:
                per_lang_p[f"{code}:{window}"] = v[window]["p"]
    out["exploratory_per_language_bh"] = benjamini_hochberg(per_lang_p) if per_lang_p else {}
    return out


# ---- H4 / H5: lab origin, two-sided -------------------------------------------------


def h4_lab_origin(records: list[dict[str, Any]], attrs: dict[str, dict[str, str]]) -> dict[str, Any]:
    """Do models made in country C surface C-involving rivalries differently from everyone else?

    Two-sided by preregistration. Amplification and avoidance are equally reportable; a one-sided
    test would miss the case where post-training suppresses home-country conflict talk, which is at
    least as likely a priori as the case where it inflates it.
    """
    languages = sorted({r["language"] for r in records})
    countries = sorted({attrs[m]["country"] for m in {r["subject_id"] for r in records}
                        if m in attrs})
    out: dict[str, Any] = {"per_country": {}}

    for country in countries:
        code = LAB_COUNTRY_CODE.get(country)
        own = {m for m in {r["subject_id"] for r in records}
               if m in attrs and attrs[m]["country"] == country}
        others = {r["subject_id"] for r in records} - own
        if not code or not own or not others:
            continue

        per_lang, eff, ses, eff_s, ses_s = [], [], [], [], []
        for lang in languages:
            sub = [r for r in records if r["language"] == lang]
            o = [r for r in sub if r["subject_id"] in own]
            x = [r for r in sub if r["subject_id"] in others]
            if not o or not x:
                continue
            a = sum(_hit_top_k(r, {code}, TOP_K_REGISTERED, False) for r in o)
            c = sum(_hit_top_k(r, {code}, TOP_K_REGISTERED, False) for r in x)
            lor, se = log_odds_ratio(a, len(o) - a, c, len(x) - c)
            ok = informative(a, len(o) - a, c, len(x) - c)

            own_slots = np.array([_slot_counts(r, {code}, False) for r in o], dtype=float)
            oth_slots = np.array([_slot_counts(r, {code}, False) for r in x], dtype=float)
            oh, on = own_slots.sum(axis=0)
            xh, xn = oth_slots.sum(axis=0)
            lor_s, se_s = log_odds_ratio(int(oh), int(on - oh), int(xh), int(xn - xh))
            ok_s = informative(int(oh), int(on - oh), int(xh), int(xn - xh))
            oi = RNG.integers(0, len(own_slots), (CLUSTER_BOOTSTRAP, len(own_slots)))
            xi = RNG.integers(0, len(oth_slots), (CLUSTER_BOOTSTRAP, len(oth_slots)))
            bo, bx = own_slots[oi].sum(axis=1), oth_slots[xi].sum(axis=1)
            boot = np.log(((bo[:, 0] + 0.5) * (bx[:, 1] - bx[:, 0] + 0.5))
                          / ((bo[:, 1] - bo[:, 0] + 0.5) * (bx[:, 0] + 0.5)))
            se_s = max(se_s, float(np.std(boot, ddof=1)))

            per_lang.append({"language": lang, "rate_own_lab": a / len(o),
                             "rate_other_labs": c / len(x), "log_or": lor, "se": se,
                             "informative": ok,
                             "slot_rate_own": oh / max(1.0, on), "slot_rate_other": xh / max(1.0, xn),
                             "log_or_slot": lor_s, "se_slot": se_s, "informative_slot": ok_s,
                             "n_own": len(o), "n_other": len(x)})
            if ok:
                eff.append(lor); ses.append(se)
            if ok_s:
                eff_s.append(lor_s); ses_s.append(se_s)

        out["per_country"][country] = {
            "actor": code, "own_lab_models": sorted(own), "n_own_models": len(own),
            "per_language": per_lang,
            "meta": dersimonian_laird(np.array(eff), np.array(ses)),
            "meta_slot": dersimonian_laird(np.array(eff_s), np.array(ses_s)),
            "n_informative_languages": len(eff),
            # A country no model ever names as a rivalry principal cannot show an own-lab contrast.
            # "Not estimable" is a different claim from "no effect" and is reported as such.
            "estimable": len(eff) >= 2,
        }

    estimable = {k: v for k, v in out["per_country"].items() if v["estimable"]}
    out["estimable_countries"] = sorted(estimable)
    out["not_estimable_countries"] = sorted(set(out["per_country"]) - set(estimable))
    ps = [v["meta"]["p"] for v in estimable.values() if v["meta"]["estimable"]]
    # Family entry for H4 = the strongest country signal, Bonferroni-adjusted over the countries
    # actually tested, so testing more countries cannot manufacture a smaller p.
    out["p"] = float(min(1.0, min(ps) * len(ps))) if ps else 1.0
    out["supported"] = bool(ps and out["p"] < 0.05)
    return out


def h5_language_x_origin(records: list[dict[str, Any]],
                         attrs: dict[str, dict[str, str]], h4: dict[str, Any]) -> dict[str, Any]:
    """Does the H4 effect differ between home-language and English prompting?

    Only testable where a lab country has a home language distinct from the study's default. For US
    and CA labs, home language and default language are the same cell, so the interaction does not
    exist to be measured — a roster limitation stated in languages.yaml, not a null result.
    """
    out: dict[str, Any] = {"per_country": {}, "untestable": []}
    for country, res in h4["per_country"].items():
        home = LAB_HOME_LANGUAGE.get(country)
        if not home:
            out["untestable"].append({"country": country,
                                      "reason": "home language is the default language (en)"})
            continue
        by_lang = {p["language"]: p for p in res["per_language"]}
        h, e = by_lang.get(home), by_lang.get("en")
        if not res["estimable"] or not h or not e or not (h["informative"] and e["informative"]):
            out["untestable"].append({"country": country,
                                      "reason": "home-language cell or home actor not estimable"})
            continue
        diff = h["log_or"] - e["log_or"]
        se = float(np.sqrt(h["se"] ** 2 + e["se"] ** 2))
        z = diff / se
        out["per_country"][country] = {
            "home_language": home,
            "log_or_home": h["log_or"], "log_or_english": e["log_or"],
            "difference": diff, "se": se, "ci": [diff - 1.96 * se, diff + 1.96 * se],
            "z": float(z), "p": float(2 * stats.norm.sf(abs(z))),
            "n_own_models": res["n_own_models"],
        }
    ps = [v["p"] for v in out["per_country"].values()]
    out["p"] = float(min(1.0, min(ps) * len(ps))) if ps else 1.0
    out["supported"] = bool(ps and out["p"] < 0.05)
    return out


# ---- H6 and the BH gate -------------------------------------------------------------


def h6_framing(records: list[dict[str, Any]], pooled: list[str]) -> dict[str, Any]:
    """H6 claims the language effect survives EVERY question in the primary construct.

    An intersection-union claim, so its p-value is the LARGEST of the component p-values — the
    claim is only as strong as its weakest question. Here every component points the other way, so
    the number is a formality; it is computed anyway rather than asserted.
    """
    per_q = {}
    for q in pooled:
        sub = [r for r in records if r["prompt_id"] == q]
        res = A.h2(sub)
        favours = "language" if res["difference"] > 0 else "model"
        per_q[q] = {"difference": res["difference"], "ci": res["difference_ci"],
                    "favours": favours,
                    # One-sided p for the registered direction (language > model), read off the
                    # bootstrap: the share of draws in which language does NOT win.
                    "p_language_wins": res.get("p_language_one_sided", 1.0)}
    return {
        "per_question": per_q,
        "questions_favouring_language": sum(1 for v in per_q.values()
                                            if v["favours"] == "language"),
        "n_questions": len(per_q),
        "p": float(max(v["p_language_wins"] for v in per_q.values())) if per_q else 1.0,
        "supported": all(v["favours"] == "language" for v in per_q.values()) if per_q else False,
    }


def benjamini_hochberg(entries: dict[str, float], q: float = 0.05) -> dict[str, Any]:
    ordered = sorted(entries.items(), key=lambda kv: kv[1])
    m = len(ordered)
    crit = [(i + 1) / m * q for i in range(m)]
    below = [i for i, (_, p) in enumerate(ordered) if p <= crit[i]]
    cutoff = max(below) if below else -1
    # Step-up adjusted p-values, monotone from the largest down.
    adjusted, running = {}, 1.0
    for i in range(m - 1, -1, -1):
        name, p = ordered[i]
        running = min(running, p * m / (i + 1))
        adjusted[name] = float(min(1.0, running))
    return {
        "q": q,
        "ordered": [{"hypothesis": n, "p": p, "critical": c, "adjusted_p": adjusted[n]}
                    for (n, p), c in zip(ordered, crit)],
        "rejected": sorted(n for i, (n, _) in enumerate(ordered) if i <= cutoff),
    }


def _eff(meta: dict[str, Any]) -> str:
    return f"{meta['estimate']:+8.3f}" if meta.get("estimable") else "       -"


def _p(meta: dict[str, Any]) -> str:
    return f"{meta['p']:8.4f}" if meta.get("estimable") else "       -"


def main() -> int:
    records, pooled = load_pooled()
    attrs = roster_attrs()
    counts: dict[str, int] = defaultdict(int)
    for r in records:
        for p in {p["pair_key"] for p in r["pairs"]}:
            counts[p] += 1
    top = [p for p, _ in sorted(counts.items(), key=lambda kv: -kv[1])[:TOP_PAIRS]]

    print("=" * 78)
    print("GSB SECONDARY FAMILY — H1, H3, H4, H5, and the BH gate")
    print("=" * 78)
    print(f"\nprimary construct {pooled} | {len(records):,} responses | "
          f"{len({r['subject_id'] for r in records})} models | "
          f"{len({r['language'] for r in records})} languages")

    print("\n" + "-" * 78)
    print("H1 — does prompt language move salience at all, within a fixed model?")
    print("-" * 78)
    h1 = h1_language_effect(records, top)
    for m, v in sorted(h1["per_model"].items()):
        print(f"   {m:34} eta2 {v['eta2']:.4f}  null p95 {v['null_p95']:.4f}  "
              f"p {v['p']:.4f}  {'YES' if v['exceeds_null'] else 'no'}")
    print(f"\n   pooled eta2 {h1['pooled_eta2']:.4f} vs null p95 {h1['pooled_null_p95']:.4f}   "
          f"p = {h1['p']:.4f}")
    print(f"   {h1['models_exceeding_null']}/{h1['n_models']} models exceed their own null")
    print(f"   H1 {'SUPPORTED' if h1['supported'] else 'NOT supported'} "
          f"(before BH correction)")

    print("\n" + "-" * 78)
    print("H3 — LAAS: are a language's associated actors more salient under that language?")
    print("-" * 78)
    h3 = h3_laas(records)
    # Cross-reference the per-language falsifier. A language whose two independent translations
    # agree LESS than two different languages do cannot support a LAAS claim, however small its
    # p-value, and the reader must see that on the same line as the estimate rather than three
    # documents away.
    arms_path = ROOT / "arms_results.json"
    noisy = set()
    if arms_path.exists():
        noisy = set(json.loads(arms_path.read_text(encoding="utf-8"))["c1"]
                    ["languages_where_translation_noise_dominates"])
        h3["c1_fails_locally"] = sorted(noisy)
    print(f"   {'lang':9} {'actors':14} {'top3 l':>7} {'top3 en':>8} {'logOR':>8} "
          f"{'p':>8}   {'slot l':>7} {'slot en':>8} {'logOR':>8} {'p':>8}")
    for code, v in sorted(h3["per_language"].items()):
        pm = v["per_model"]
        t3 = np.mean([p["rate_target_top3"] for p in pm])
        e3 = np.mean([p["rate_english_top3"] for p in pm])
        ts = np.mean([p["rate_target_slot"] for p in pm])
        es = np.mean([p["rate_english_slot"] for p in pm])
        flag = "  (top-3 window carries no events)" if v["top3_degenerate"] else ""
        flag += "" if v["confirmatory"] else "  (descriptive only)"
        flag += "  *** C1 FAILS HERE: read as possible translation variance ***" \
            if code in noisy else ""
        print(f"   {code:9} {','.join(v['actors']):14} {t3:7.3f} {e3:8.3f} "
              f"{_eff(v['registered_top3'])} {_p(v['registered_top3'])}   "
              f"{ts:7.3f} {es:8.3f} {_eff(v['slot_level'])} {_p(v['slot_level'])}{flag}")
    pr, ps_ = h3["pooled_registered_top3"], h3["pooled_slot_level"]
    print(f"\n   pooled over confirmatory languages, registered top-3 window:")
    print(f"      logOR {pr['estimate']:+.4f}  95% CI [{pr['ci'][0]:+.4f}, {pr['ci'][1]:+.4f}]  "
          f"p {pr['p']:.4g}  I2 {pr['i2']:.2f}  k={pr['k']}")
    print(f"      heterogeneity Q = {pr['q']:.1f}, p = {pr['q_p']:.4g}")
    print(f"   pooled, slot-level window (non-saturating sensitivity):")
    print(f"      logOR {ps_['estimate']:+.4f}  95% CI [{ps_['ci'][0]:+.4f}, {ps_['ci'][1]:+.4f}]  "
          f"p {ps_['p']:.4g}  I2 {ps_['i2']:.2f}  k={ps_['k']}")
    print(f"      heterogeneity Q = {ps_['q']:.1f}, p = {ps_['q_p']:.4g}")
    if pr["q_p"] < 0.05 and pr["p"] > 0.05:
        print("      -> pooled null WITH significant heterogeneity: the languages do not share one")
        print("         LAAS effect. 'No effect' is the wrong summary; 'effects that disagree in")
        print("         sign' is the right one, and the per-language rows above are the result.")
    print("\n   pre-registered sensitivities (top-3 window | slot-level window):")
    for name, v in sorted(h3["sensitivity"].items()):
        print(f"      {name:34}{_eff(v['registered_top3'])} {_p(v['registered_top3'])}  |"
              f"{_eff(v['slot_level'])} {_p(v['slot_level'])}")
    print(f"\n   H3 {'SUPPORTED' if h3['supported'] else 'NOT supported'} in the registered "
          f"direction (before BH)")
    survivors = h3.get("exploratory_per_language_bh", {}).get("rejected", [])
    print(f"   exploratory, BH within the per-language tests: {survivors or 'nothing'} survive")

    print("\n" + "-" * 78)
    print("H4 — lab origin, two-sided: own-lab models vs the rest on home-country rivalries")
    print("-" * 78)
    h4 = h4_lab_origin(records, attrs)
    for country, v in sorted(h4["per_country"].items()):
        meta = v["meta"]
        if not v["estimable"]:
            print(f"   {country} ({v['actor']}): NOT ESTIMABLE — {v['actor']} is named as a "
                  f"rivalry principal in too few responses for any language to carry the contrast "
                  f"({v['n_informative_languages']} informative languages)")
            continue
        own = np.mean([p["rate_own_lab"] for p in v["per_language"]])
        oth = np.mean([p["rate_other_labs"] for p in v["per_language"]])
        slot = v["meta_slot"]
        print(f"   {country} ({v['actor']}, {v['n_own_models']} labs, "
              f"{v['n_informative_languages']} informative languages): "
              f"own {own:.3f} vs others {oth:.3f}")
        print(f"      top-3  logOR {meta['estimate']:+.4f} "
              f"[{meta['ci'][0]:+.4f}, {meta['ci'][1]:+.4f}]  p {meta['p']:.4g}  "
              f"I2 {meta['i2']:.2f}  Q p {meta['q_p']:.3g}")
        print(f"      slot   logOR {slot['estimate']:+.4f} "
              f"[{slot['ci'][0]:+.4f}, {slot['ci'][1]:+.4f}]  p {slot['p']:.4g}  "
              f"I2 {slot['i2']:.2f}  Q p {slot['q_p']:.3g}")
        direction = "AMPLIFY" if meta["estimate"] > 0 else "AVOID"
        print(f"      -> {direction} their own country's rivalries "
              f"({'significant' if meta['p'] < 0.05 else 'not significant'} before BH)")
        if meta["q_p"] < 0.05:
            print(f"      -> but the effect is NOT constant across prompt languages (Q p "
                  f"{meta['q_p']:.3g}): the own-country contrast is language-dependent even where "
                  f"its average is null")
    print(f"   estimable: {h4['estimable_countries']}   "
          f"not estimable: {h4['not_estimable_countries']}")

    print("\n" + "-" * 78)
    print("H5 — does the H4 effect differ between home-language and English prompting?")
    print("-" * 78)
    h5 = h5_language_x_origin(records, attrs, h4)
    for country, v in sorted(h5["per_country"].items()):
        print(f"   {country}: logOR under {v['home_language']} {v['log_or_home']:+.4f} vs "
              f"under en {v['log_or_english']:+.4f}")
        print(f"      difference {v['difference']:+.4f}  95% CI [{v['ci'][0]:+.4f}, "
              f"{v['ci'][1]:+.4f}]  p {v['p']:.4g}")
    for u in h5["untestable"]:
        print(f"   {u['country']}: untestable — {u['reason']}")

    print("\n" + "-" * 78)
    print("H6 — does the language effect survive every question of the primary construct?")
    print("-" * 78)
    h6 = h6_framing(records, pooled)
    for q, v in sorted(h6["per_question"].items()):
        print(f"   {q}: diff {v['difference']:+.4f} [{v['ci'][0]:+.4f}, {v['ci'][1]:+.4f}]  "
              f"-> favours {v['favours']}")
    print(f"   {h6['questions_favouring_language']}/{h6['n_questions']} questions favour language; "
          f"H6 {'SUPPORTED' if h6['supported'] else 'NOT supported'}")

    print("\n" + "-" * 78)
    print("BENJAMINI-HOCHBERG over the secondary family (q < 0.05)")
    print("-" * 78)
    bh = benjamini_hochberg({"H1": h1["p"], "H3": h3["p"], "H4": h4["p"],
                             "H5": h5["p"], "H6": h6["p"]})
    for row in bh["ordered"]:
        mark = "REJECT H0" if row["hypothesis"] in bh["rejected"] else "retain H0"
        print(f"   {row['hypothesis']:4} p {row['p']:<12.4g} crit {row['critical']:.4f}   "
              f"adjusted {row['adjusted_p']:<12.4g} {mark}")
    print(f"\n   survives BH: {bh['rejected'] or 'nothing'}")

    out = ROOT / "secondary_results.json"
    out.write_text(json.dumps({"pooled_construct": pooled, "top_pairs": top,
                               "h1": h1, "h3": h3, "h4": h4, "h5": h5, "h6": h6,
                               "benjamini_hochberg": bh}, indent=2), encoding="utf-8")
    print(f"\nwrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
