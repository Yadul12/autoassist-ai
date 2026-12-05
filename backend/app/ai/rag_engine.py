"""Tenant-isolated Hybrid Retrieval-Augmented Generation (RAG) Engine.

Combines BM25-style lexical weighting with domain keyword boosting across:
1. Curated Automotive Knowledge Base (with verifiable source IDs)
2. The authenticated user's own uploaded Vehicle Documents (OCR text & fields)
3. The authenticated user's Vehicle specs, Maintenance history, and Reminders
"""

from collections import Counter
from datetime import date
import math
import re
from typing import Any

from app.ai.knowledge_base import KNOWLEDGE_BASE, KnowledgeArticle
from app.models import MaintenanceRecord, Reminder, Vehicle, VehicleDocument


STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "in", "on", "at", "to", "for",
    "of", "and", "or", "my", "i", "me", "we", "our", "you", "your", "it", "this",
    "that", "with", "what", "when", "how", "why", "can", "do", "does", "should",
    "be", "have", "has", "about", "from", "by", "as", "into", "if", "will", "please",
}


def tokenize(text: str) -> list[str]:
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    return [t for t in tokens if len(t) > 1 and t not in STOPWORDS]


def compute_document_status(expiry: date | None) -> tuple[str, int | None]:
    if not expiry:
        return "valid", None
    days = (expiry - date.today()).days
    if days < 0:
        return "expired", days
    if days <= 7:
        return "critical", days
    if days <= 30:
        return "expiring_soon", days
    return "valid", days


def retrieve_kb_articles(query: str, top_k: int = 3) -> list[dict[str, Any]]:
    q_tokens = tokenize(query)
    if not q_tokens:
        return []
    q_lower = query.lower()

    # Build IDF across KB corpus
    docs_tokens = [
        tokenize(f"{a.title} {a.category} {' '.join(a.keywords)} {a.summary} {a.content}")
        for a in KNOWLEDGE_BASE
    ]
    n_docs = len(KNOWLEDGE_BASE)
    avgdl = sum(len(dt) for dt in docs_tokens) / max(n_docs, 1)
    df: Counter[str] = Counter()
    for dt in docs_tokens:
        for tok in set(dt):
            df[tok] += 1

    scored: list[tuple[float, KnowledgeArticle]] = []
    k1, b = 1.5, 0.75

    for idx, article in enumerate(KNOWLEDGE_BASE):
        dt = docs_tokens[idx]
        tf = Counter(dt)
        dl = len(dt)
        bm25 = 0.0
        for tok in q_tokens:
            if tf[tok] > 0:
                idf = math.log(1 + (n_docs - df[tok] + 0.5) / (df[tok] + 0.5))
                denom = tf[tok] + k1 * (1 - b + b * dl / max(avgdl, 1))
                bm25 += idf * (tf[tok] * (k1 + 1)) / denom

        # Exact phrase / domain keyword boost
        kw_boost = sum(1.4 for kw in article.keywords if kw in q_lower)
        title_boost = 1.2 if any(tok in article.title.lower() for tok in q_tokens) else 0.0
        total = bm25 + kw_boost + title_boost
        if total > 0.35:
            scored.append((total, article))

    scored.sort(key=lambda item: item[0], reverse=True)
    results = []
    for score, art in scored[:top_k]:
        results.append(
            {
                "source_type": "knowledge_base",
                "source_id": art.source_id,
                "title": art.title,
                "category": art.category,
                "reference_label": art.reference_url_label,
                "last_verified": art.last_verified,
                "regulatory_sensitive": art.regulatory_sensitive,
                "relevance_score": round(min(0.99, score / 10.0 + 0.45), 2),
                "excerpt": art.summary,
                "content": art.content,
            }
        )
    return results


def retrieve_user_documents(
    query: str,
    documents: list[VehicleDocument],
    vehicles_by_id: dict[str, Vehicle],
    active_vehicle_id: str | None = None,
    top_k: int = 3,
) -> list[dict[str, Any]]:
    q_tokens = set(tokenize(query))
    q_lower = query.lower()
    doc_intent_words = {
        "insurance", "policy", "puc", "pollution", "rc", "registration",
        "expiry", "expire", "expiring", "valid", "renew", "renewal", "due",
        "document", "idv", "provider", "number", "warranty", "invoice", "service",
        "car", "vehicle", "status", "my", "check", "when",
    }
    is_personal_doc_query = bool(q_tokens & doc_intent_words)

    scored: list[tuple[float, VehicleDocument]] = []
    for doc in documents:
        veh = vehicles_by_id.get(doc.vehicle_id)
        veh_text = (
            f"{veh.nickname} {veh.make} {veh.model} {veh.registration_number}"
            if veh
            else ""
        )
        searchable = (
            f"{doc.doc_type} {doc.title} {doc.policy_or_cert_number} "
            f"{doc.provider_name} {doc.coverage_amount} {veh_text} {doc.raw_ocr_text}"
        ).lower()
        doc_tokens = set(tokenize(searchable))
        overlap = len(q_tokens & doc_tokens)
        score = overlap * 1.1

        if doc.doc_type in q_lower or (doc.doc_type == "puc" and "pollution" in q_lower):
            score += 3.0
        if active_vehicle_id and doc.vehicle_id == active_vehicle_id:
            score += 1.5
        if is_personal_doc_query and active_vehicle_id and doc.vehicle_id == active_vehicle_id:
            score += 1.0
        if is_personal_doc_query and ("expir" in q_lower or "due" in q_lower or "status" in q_lower):
            score += 1.4

        if score >= 1.4:
            scored.append((score, doc))

    scored.sort(key=lambda x: x[0], reverse=True)
    out = []
    for score, doc in scored[:top_k]:
        veh = vehicles_by_id.get(doc.vehicle_id)
        status, days_left = compute_document_status(doc.expiry_date)
        expiry_str = doc.expiry_date.isoformat() if doc.expiry_date else "Not specified"
        veh_label = f"{veh.nickname} ({veh.registration_number})" if veh else "Vehicle"
        out.append(
            {
                "source_type": "user_document",
                "source_id": f"DOC-{doc.id[:8].upper()}",
                "document_id": doc.id,
                "vehicle_id": doc.vehicle_id,
                "vehicle_label": veh_label,
                "doc_type": doc.doc_type,
                "title": f"{doc.title} — {veh_label}",
                "provider_name": doc.provider_name,
                "policy_or_cert_number": doc.policy_or_cert_number,
                "expiry_date": expiry_str,
                "days_until_expiry": days_left,
                "status": status,
                "coverage_amount": doc.coverage_amount,
                "user_verified": doc.user_verified,
                "reference_label": f"Uploaded Document ({doc.original_filename})",
                "relevance_score": round(min(0.99, 0.55 + score * 0.08), 2),
                "excerpt": (
                    f"{doc.doc_type.upper()} | No: {doc.policy_or_cert_number or 'N/A'} | "
                    f"Provider: {doc.provider_name or 'N/A'} | Expiry: {expiry_str} ({status})"
                ),
            }
        )
    return out


def build_vehicle_context_summary(
    vehicles: list[Vehicle],
    documents: list[VehicleDocument],
    maintenance: list[MaintenanceRecord],
    reminders: list[Reminder],
    active_vehicle_id: str | None = None,
) -> dict[str, Any]:
    target_vehicles = (
        [v for v in vehicles if v.id == active_vehicle_id]
        if active_vehicle_id
        else vehicles
    )
    if not target_vehicles:
        target_vehicles = vehicles

    summaries = []
    for v in target_vehicles:
        v_docs = [d for d in documents if d.vehicle_id == v.id]
        v_maint = sorted(
            [m for m in maintenance if m.vehicle_id == v.id],
            key=lambda m: m.service_date,
            reverse=True,
        )
        v_rems = [r for r in reminders if r.vehicle_id == v.id and r.status == "pending"]

        doc_briefs = []
        for d in v_docs:
            st, days = compute_document_status(d.expiry_date)
            doc_briefs.append(
                {
                    "id": d.id,
                    "doc_type": d.doc_type,
                    "title": d.title,
                    "number": d.policy_or_cert_number,
                    "provider": d.provider_name,
                    "expiry_date": d.expiry_date.isoformat() if d.expiry_date else None,
                    "days_until_expiry": days,
                    "status": st,
                    "coverage_amount": d.coverage_amount,
                }
            )

        last_service = v_maint[0] if v_maint else None
        summaries.append(
            {
                "id": v.id,
                "nickname": v.nickname,
                "make": v.make,
                "model": v.model,
                "variant": v.variant,
                "year": v.year,
                "fuel_type": v.fuel_type,
                "transmission": v.transmission,
                "registration_number": v.registration_number,
                "odometer_km": v.odometer_km,
                "primary_driver": v.primary_driver,
                "documents": doc_briefs,
                "last_service": {
                    "date": last_service.service_date.isoformat(),
                    "type": last_service.service_type,
                    "odometer_km": last_service.odometer_km,
                    "next_service_km": last_service.next_service_km,
                    "next_service_date": (
                        last_service.next_service_date.isoformat()
                        if last_service.next_service_date
                        else None
                    ),
                }
                if last_service
                else None,
                "pending_reminders": [
                    {
                        "id": r.id,
                        "title": r.title,
                        "category": r.category,
                        "due_date": r.due_date.isoformat(),
                        "priority": r.priority,
                    }
                    for r in v_rems[:5]
                ],
            }
        )

    return {
        "active_vehicle_id": active_vehicle_id,
        "vehicle_count": len(vehicles),
        "vehicles": summaries,
    }
