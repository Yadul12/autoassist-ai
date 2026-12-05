"""Safeguards against fabricated legal, insurance, and regulatory claims."""

from dataclasses import dataclass
import re


REGULATORY_LEGAL_PATTERNS = (
    r"\bfine\b", r"\bpenalty\b", r"\bchallan\b", r"\blaw\b", r"\blegal\b",
    r"\bmotor vehicles act\b", r"\bcourt\b", r"\bfir\b", r"\bpolice\b",
    r"\brto\b", r"\bparivahan\b", r"\bvahan\b", r"\birc\b", r"\birdai\b",
    r"\bclaim\b", r"\binsurance\b", r"\bpuc\b", r"\bhypothecation\b",
    r"\bform 29\b", r"\bform 30\b", r"\bform 35\b", r"\btransfer\b",
    r"\bguaranteed payout\b", r"\bexact quote\b", r"\bcheck my challan\b",
)

LIVE_DATABASE_REQUEST_PATTERNS = (
    r"check (my )?(live )?challan",
    r"query vahan",
    r"fetch (from )?parivahan",
    r"check government database",
    r"pull (my )?live insurance",
    r"approve my claim",
    r"exact fine in",
)


@dataclass
class GuardrailReport:
    flags: list[str]
    disclaimer: str
    requires_live_portal_notice: bool
    is_grounded: bool
    groundedness_score: float


def evaluate_guardrails(
    user_query: str,
    response_text: str,
    sources: list[dict],
) -> GuardrailReport:
    lowered_q = user_query.lower()
    lowered_r = response_text.lower()
    flags: list[str] = []

    is_regulatory = any(re.search(pat, lowered_q) for pat in REGULATORY_LEGAL_PATTERNS)
    asks_live_gov = any(re.search(pat, lowered_q) for pat in LIVE_DATABASE_REQUEST_PATTERNS)

    if is_regulatory:
        flags.append("regulatory_verification_notice")

    if asks_live_gov:
        flags.append("no_live_gov_or_insurer_api_access")

    if not sources:
        flags.append("low_source_grounding")

    # Compute groundedness heuristic based on citation count & avoidance of fabricated exact figures
    fabricated_risk = bool(
        re.search(r"guaranteed\s+(approval|payout)|100%\s+legally\s+binding|live\s+vahan\s+result", lowered_r)
    )
    if fabricated_risk:
        flags.append("hallucination_guard_triggered")

    if sources:
        base_score = min(0.98, 0.78 + 0.06 * len(sources))
        if fabricated_risk:
            base_score = max(0.45, base_score - 0.35)
    else:
        base_score = 0.52

    disclaimer = ""
    if asks_live_gov:
        disclaimer = (
            "Verification Notice: AutoAssist AI does not have live access to government Vahan/Parivahan, "
            "traffic challan, or insurer policy databases. Guidance above uses your uploaded documents and "
            "curated ownership references—please confirm live status on official portals."
        )
    elif is_regulatory:
        disclaimer = (
            "Regulatory & Policy Notice: Insurance terms, RTO forms, and emission/traffic regulations vary "
            "by state and insurer. Always confirm binding clauses on your official policy wording or state "
            "transport authority portal."
        )

    return GuardrailReport(
        flags=flags,
        disclaimer=disclaimer,
        requires_live_portal_notice=asks_live_gov,
        is_grounded=len(sources) > 0 and not fabricated_risk,
        groundedness_score=round(base_score, 2),
    )
