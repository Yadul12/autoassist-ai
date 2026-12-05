"""Intent classification, category detection, and priority triage engine."""

from dataclasses import dataclass
import re


@dataclass
class ClassificationResult:
    intent: str
    category: str
    priority: str  # P1, P2, P3, P4
    sla_target_hours: int
    confidence: float
    assigned_queue: str
    needs_escalation: bool
    escalation_reason: str


INTENT_RULES: list[dict] = [
    {
        "intent": "urgent_breakdown_safety",
        "category": "Breakdown & Roadside",
        "priority": "P1",
        "sla_hours": 1,
        "queue": "Simulated Emergency & Roadside Priority Desk",
        "escalate": True,
        "keywords": (
            "stranded", "stuck on highway", "engine overheating", "smoke from hood",
            "brake failed", "brakes failed", "accident right now", "crash", "tow truck",
            "towing", "oil pressure light", "red warning light", "stalled in water",
            "hydrostatic", "won't start stranded", "emergency",
        ),
    },
    {
        "intent": "claim_filing_and_dispute",
        "category": "Insurance & Claims",
        "priority": "P2",
        "sla_hours": 4,
        "queue": "Simulated Insurance & Claims Specialist Queue",
        "escalate": False,
        "keywords": (
            "file a claim", "insurance claim", "cashless", "reimbursement", "surveyor",
            "claim rejected", "claim denied", "accident claim", "bumper damage", "hit my car",
            "stolen", "theft", "fir",
        ),
    },
    {
        "intent": "insurance_renewal_coverage",
        "category": "Insurance & Claims",
        "priority": "P2",
        "sla_hours": 8,
        "queue": "Simulated Policy & Renewal Desk",
        "escalate": False,
        "keywords": (
            "insurance", "policy", "idv", "ncb", "zero dep", "zero depreciation",
            "third party", "comprehensive", "engine protect", "return to invoice",
            "add-on", "addon", "premium", "renew policy", "lapsed policy",
        ),
    },
    {
        "intent": "puc_compliance_expiry",
        "category": "PUC & Compliance",
        "priority": "P2",
        "sla_hours": 8,
        "queue": "Simulated Compliance & Documentation Desk",
        "escalate": False,
        "keywords": (
            "puc", "pollution", "emission", "exhaust", "bs6", "bs4", "challan", "fine",
            "compliance", "puc expired", "puc validity",
        ),
    },
    {
        "intent": "rto_rc_paperwork",
        "category": "RC & RTO Paperwork",
        "priority": "P3",
        "sla_hours": 24,
        "queue": "Simulated RTO & Paperwork Advisory Queue",
        "escalate": False,
        "keywords": (
            "rc", "registration", "rto", "form 29", "form 30", "form 35", "hypothecation",
            "noc", "ownership transfer", "loan paid", "fitness certificate", "parivahan", "vahan",
        ),
    },
    {
        "intent": "warning_light_diagnostics",
        "category": "Diagnostics & Safety",
        "priority": "P2",
        "sla_hours": 4,
        "queue": "Simulated Automotive Diagnostics Desk",
        "escalate": False,
        "keywords": (
            "warning light", "check engine", "dashboard light", "abs light", "tpms",
            "airbag light", "battery light", "blinking light", "noise", "vibration",
            "battery dead", "jump start", "clicking sound",
        ),
    },
    {
        "intent": "maintenance_and_service",
        "category": "Maintenance & Care",
        "priority": "P3",
        "sla_hours": 24,
        "queue": "Simulated Service & Maintenance Desk",
        "escalate": False,
        "keywords": (
            "service", "maintenance", "oil change", "odometer", "tire", "tyre", "alignment",
            "brake pad", "coolant", "spark plug", "warranty", "extended warranty",
            "monsoon", "summer", "wiper", "ac filter", "ev charging", "battery health",
        ),
    },
    {
        "intent": "document_ocr_management",
        "category": "Documents & OCR",
        "priority": "P3",
        "sla_hours": 12,
        "queue": "Simulated Document Operations Desk",
        "escalate": False,
        "keywords": (
            "upload", "document", "ocr", "extracted", "wrong date", "edit policy",
            "scan", "pdf", "certificate", "expiry", "expire", "expiring", "due soon",
        ),
    },
    {
        "intent": "reminder_automation",
        "category": "Smart Automation",
        "priority": "P4",
        "sla_hours": 24,
        "queue": "Simulated Automation Support Desk",
        "escalate": False,
        "keywords": (
            "remind", "reminder", "alert", "schedule", "notify", "calendar", "upcoming",
            "what is due", "tasks", "checklist",
        ),
    },
]

ESCALATION_TRIGGERS = (
    "talk to human", "human agent", "speak to support", "escalate",
    "complaint", "dispute", "lawyer", "legal notice", "fraud",
    "claim rejected", "urgent help", "emergency", "stranded",
)


def classify_query(text: str) -> ClassificationResult:
    lowered = re.sub(r"\s+", " ", text.lower()).strip()

    best_rule = None
    best_hits = 0
    for rule in INTENT_RULES:
        hits = sum(1 for kw in rule["keywords"] if kw in lowered)
        if hits > best_hits:
            best_hits = hits
            best_rule = rule

    explicit_escalation = any(trig in lowered for trig in ESCALATION_TRIGGERS)

    if best_rule is None:
        return ClassificationResult(
            intent="general_ownership_query",
            category="General Ownership",
            priority="P2" if explicit_escalation else "P4",
            sla_target_hours=4 if explicit_escalation else 24,
            confidence=0.68,
            assigned_queue=(
                "Simulated Senior Car Ownership Specialist Queue"
                if explicit_escalation
                else "AI Tier-1 Copilot"
            ),
            needs_escalation=explicit_escalation,
            escalation_reason="User explicitly requested human support or raised an urgent issue."
            if explicit_escalation
            else "",
        )

    confidence = min(0.97, 0.74 + 0.06 * best_hits)
    needs_escalation = bool(best_rule["escalate"] or explicit_escalation)
    priority = best_rule["priority"]
    sla_hours = best_rule["sla_hours"]

    if explicit_escalation and priority in ("P3", "P4"):
        priority = "P2"
        sla_hours = 4

    escalation_reason = ""
    if best_rule["escalate"]:
        escalation_reason = "Safety-critical breakdown or urgent roadside condition detected."
    elif explicit_escalation:
        escalation_reason = "Customer requested specialist review or reported a complex dispute."

    return ClassificationResult(
        intent=best_rule["intent"],
        category=best_rule["category"],
        priority=priority,
        sla_target_hours=sla_hours,
        confidence=round(confidence, 2),
        assigned_queue=best_rule["queue"],
        needs_escalation=needs_escalation,
        escalation_reason=escalation_reason,
    )
