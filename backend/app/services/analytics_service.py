"""Product Analytics Service powered by PostgreSQL SQL + Python Pandas."""

from datetime import datetime, timedelta, timezone
from typing import Any

import pandas as pd
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models import AnalyticsEvent


TRACKED_CORE_EVENTS = [
    "user_registration",
    "vehicle_added",
    "document_uploaded",
    "ai_conversation_started",
    "query_resolved",
    "reminder_generated",
    "reminder_completed",
    "support_escalation",
]


def track_event(
    db: Session,
    user_id: str,
    event_name: str,
    persona: str = "regular_owner",
    vehicle_id: str | None = None,
    properties: dict[str, Any] | None = None,
    latency_ms: int | None = None,
    csat_score: float | None = None,
    session_id: str = "",
    is_synthetic: bool = False,
) -> AnalyticsEvent:
    ev = AnalyticsEvent(
        user_id=user_id,
        session_id=session_id or f"live-{user_id[:8]}",
        event_name=event_name,
        persona=persona,
        vehicle_id=vehicle_id,
        properties=properties or {},
        latency_ms=latency_ms,
        csat_score=csat_score,
        is_synthetic=is_synthetic,
    )
    db.add(ev)
    db.commit()
    db.refresh(ev)
    return ev


def compute_analytics_dashboard(db: Session, include_synthetic: bool = True) -> dict[str, Any]:
    """Read events via SQL into Pandas DataFrames and compute product KPIs & cohort retention."""
    where_clause = "" if include_synthetic else "WHERE is_synthetic = FALSE"
    sql = text(
        f"""
        SELECT
            id,
            user_id,
            session_id,
            event_name,
            persona,
            latency_ms,
            csat_score,
            is_synthetic,
            created_at
        FROM analytics_events
        {where_clause}
        ORDER BY created_at ASC
        """
    )
    rows = db.execute(sql).mappings().all()

    if not rows:
        return {
            "data_source_label": "No analytics events recorded yet.",
            "include_synthetic": include_synthetic,
            "total_events": 0,
            "live_events_count": 0,
            "synthetic_events_count": 0,
            "kpis": {},
            "event_counts": [],
            "daily_trends": [],
            "persona_breakdown": [],
            "retention_curve": [],
            "funnel": [],
            "recent_live_events": [],
        }

    df = pd.DataFrame([dict(r) for r in rows])
    df["created_at"] = pd.to_datetime(df["created_at"], format="mixed", utc=True)
    df["event_date"] = df["created_at"].dt.date
    df["is_synthetic"] = df["is_synthetic"].astype(bool)

    live_count = int((~df["is_synthetic"]).sum())
    synth_count = int(df["is_synthetic"].sum())

    # Registered / unique users
    reg_users = set(df.loc[df["event_name"] == "user_registration", "user_id"].unique())
    all_users = set(df["user_id"].unique())
    cohort_users = reg_users if reg_users else all_users
    n_users = max(len(cohort_users), 1)

    # 1. Onboarding completion rate
    onboarded_users = set(df.loc[df["event_name"] == "onboarding_completed", "user_id"].unique())
    onboarding_completion_pct = round(100.0 * len(onboarded_users & cohort_users) / n_users, 1)

    # 2. AI feature adoption rate (% users who started >=1 AI conversation)
    ai_users = set(df.loc[df["event_name"] == "ai_conversation_started", "user_id"].unique())
    ai_adoption_pct = round(100.0 * len(ai_users) / max(len(all_users), 1), 1)

    # 3. Query resolution rate
    conv_starts = int((df["event_name"] == "ai_conversation_started").sum())
    queries_resolved = int((df["event_name"] == "query_resolved").sum())
    escalations = int((df["event_name"] == "support_escalation").sum())
    query_resolution_pct = round(
        100.0 * min(1.0, queries_resolved / max(conv_starts, 1)), 1
    )

    # 4. Task / reminder completion rate
    rem_gen = int((df["event_name"] == "reminder_generated").sum())
    rem_comp = int((df["event_name"] == "reminder_completed").sum())
    task_completion_pct = round(100.0 * min(1.0, rem_comp / max(rem_gen, 1)), 1)

    # 5. Average AI response time (ms)
    lat_series = df["latency_ms"].dropna()
    avg_response_ms = round(float(lat_series.mean()), 1) if len(lat_series) else 0.0
    p95_response_ms = round(float(lat_series.quantile(0.95)), 1) if len(lat_series) else 0.0

    # 6. Repeat usage (% users active on >= 2 distinct calendar days)
    days_per_user = df.groupby("user_id")["event_date"].nunique()
    repeat_usage_pct = round(100.0 * float((days_per_user >= 2).mean()), 1)

    # 7. 7-day & 30-day retention (users active >=7d or >=30d after first seen, among eligible cohorts)
    now_utc = pd.Timestamp.now(tz="UTC")
    first_seen = df.groupby("user_id")["created_at"].min()
    df_with_first = df.merge(first_seen.rename("first_seen"), on="user_id")
    df_with_first["days_since_first"] = (
        df_with_first["created_at"] - df_with_first["first_seen"]
    ).dt.total_seconds() / 86400.0

    eligible_d7 = first_seen[(now_utc - first_seen).dt.days >= 7].index
    if len(eligible_d7) > 0:
        ret_d7_users = df_with_first[
            df_with_first["user_id"].isin(eligible_d7) & (df_with_first["days_since_first"] >= 6.0)
        ]["user_id"].nunique()
        d7_retention_pct = round(100.0 * ret_d7_users / len(eligible_d7), 1)
    else:
        d7_retention_pct = 0.0

    eligible_d30 = first_seen[(now_utc - first_seen).dt.days >= 30].index
    if len(eligible_d30) > 0:
        ret_d30_users = df_with_first[
            df_with_first["user_id"].isin(eligible_d30) & (df_with_first["days_since_first"] >= 27.0)
        ]["user_id"].nunique()
        d30_retention_pct = round(100.0 * ret_d30_users / len(eligible_d30), 1)
    else:
        d30_retention_pct = 0.0

    # Retention curve across Day 0, 1, 3, 7, 14, 21, 30
    retention_curve = []
    for day_mark in (0, 1, 3, 7, 14, 21, 30):
        if day_mark == 0:
            retention_curve.append({"day": "Day 0", "retention_pct": 100.0, "eligible_users": len(all_users)})
        else:
            elig = first_seen[(now_utc - first_seen).dt.days >= day_mark].index
            if len(elig) == 0:
                pct = 0.0
            else:
                active = df_with_first[
                    df_with_first["user_id"].isin(elig)
                    & (df_with_first["days_since_first"] >= max(0.8, day_mark - 1.5))
                ]["user_id"].nunique()
                pct = round(100.0 * active / len(elig), 1)
            retention_curve.append(
                {"day": f"Day {day_mark}", "retention_pct": pct, "eligible_users": int(len(elig))}
            )

    # 8. CSAT score
    csat_series = df["csat_score"].dropna()
    avg_csat = round(float(csat_series.mean()), 2) if len(csat_series) else 0.0
    csat_positive_pct = round(100.0 * float((csat_series >= 4.0).mean()), 1) if len(csat_series) else 0.0

    # Core tracked event volume
    counts_map = df["event_name"].value_counts().to_dict()
    event_counts = [
        {
            "event_name": ev,
            "label": ev.replace("_", " ").title(),
            "count": int(counts_map.get(ev, 0)),
        }
        for ev in TRACKED_CORE_EVENTS
    ]

    # Daily trends (last 21 days)
    cutoff = (datetime.now(timezone.utc) - timedelta(days=20)).date()
    recent_df = df[df["event_date"] >= cutoff]
    daily_pivot = (
        recent_df.pivot_table(
            index="event_date",
            columns="event_name",
            values="id",
            aggfunc="count",
            fill_value=0,
        )
        .reset_index()
        .sort_values("event_date")
    )
    daily_trends = []
    for _, row in daily_pivot.iterrows():
        daily_trends.append(
            {
                "date": row["event_date"].strftime("%b %d"),
                "conversations": int(row.get("ai_conversation_started", 0)),
                "resolved": int(row.get("query_resolved", 0)),
                "documents": int(row.get("document_uploaded", 0)),
                "reminders_completed": int(row.get("reminder_completed", 0)),
                "escalations": int(row.get("support_escalation", 0)),
            }
        )

    # Persona breakdown
    persona_rows = []
    for persona in ("first_time_owner", "regular_owner", "multi_vehicle_household"):
        p_df = df[df["persona"] == persona]
        p_users = max(int(p_df["user_id"].nunique()), 1)
        p_ai = int(p_df.loc[p_df["event_name"] == "ai_conversation_started", "user_id"].nunique())
        p_res = int((p_df["event_name"] == "query_resolved").sum())
        p_conv = max(int((p_df["event_name"] == "ai_conversation_started").sum()), 1)
        p_csat = p_df["csat_score"].dropna()
        persona_rows.append(
            {
                "persona": persona,
                "label": persona.replace("_", " ").title(),
                "users": int(p_df["user_id"].nunique()),
                "ai_adoption_pct": round(100.0 * p_ai / p_users, 1),
                "resolution_rate_pct": round(100.0 * min(1.0, p_res / p_conv), 1),
                "avg_csat": round(float(p_csat.mean()), 2) if len(p_csat) else 0.0,
            }
        )

    # Activation Funnel
    funnel_steps = [
        ("Registered", "user_registration"),
        ("Onboarded", "onboarding_completed"),
        ("Added Vehicle", "vehicle_added"),
        ("Uploaded Document", "document_uploaded"),
        ("Used AI Copilot", "ai_conversation_started"),
        ("Completed Reminder", "reminder_completed"),
    ]
    funnel = []
    base_n = max(len(cohort_users), 1)
    for label, ev_name in funnel_steps:
        u_cnt = int(df.loc[df["event_name"] == ev_name, "user_id"].nunique())
        funnel.append(
            {
                "stage": label,
                "users": u_cnt,
                "conversion_pct": round(100.0 * min(1.0, u_cnt / base_n), 1),
            }
        )

    # Latest live events for transparency
    live_df = df[~df["is_synthetic"]].sort_values("created_at", ascending=False).head(15)
    recent_live = [
        {
            "id": str(r["id"]),
            "event_name": str(r["event_name"]),
            "persona": str(r["persona"]),
            "latency_ms": None if pd.isna(r["latency_ms"]) else int(r["latency_ms"]),
            "csat_score": None if pd.isna(r["csat_score"]) else float(r["csat_score"]),
            "created_at": r["created_at"].isoformat(),
        }
        for _, r in live_df.iterrows()
    ]

    return {
        "data_source_label": (
            f"SQL + Pandas Live Telemetry ({live_count} live app events) + "
            f"Synthetic 45-Day Cohort Seed ({synth_count} labelled synthetic events)"
            if include_synthetic
            else f"Live Application Events Only ({live_count} events)"
        ),
        "include_synthetic": include_synthetic,
        "total_events": int(len(df)),
        "live_events_count": live_count,
        "synthetic_events_count": synth_count,
        "kpis": {
            "total_tracked_users": len(all_users),
            "onboarding_completion_pct": onboarding_completion_pct,
            "ai_feature_adoption_pct": ai_adoption_pct,
            "query_resolution_rate_pct": query_resolution_pct,
            "task_completion_rate_pct": task_completion_pct,
            "avg_response_time_ms": avg_response_ms,
            "p95_response_time_ms": p95_response_ms,
            "repeat_usage_rate_pct": repeat_usage_pct,
            "retention_7d_pct": d7_retention_pct,
            "retention_30d_pct": d30_retention_pct,
            "csat_score": avg_csat,
            "csat_positive_pct": csat_positive_pct,
            "support_escalation_rate_pct": round(100.0 * escalations / max(conv_starts, 1), 1),
        },
        "event_counts": event_counts,
        "daily_trends": daily_trends,
        "persona_breakdown": persona_rows,
        "retention_curve": retention_curve,
        "funnel": funnel,
        "recent_live_events": recent_live,
    }
