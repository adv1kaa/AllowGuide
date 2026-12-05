"""
Patient urgency triage. Rule-based score from 0 to 100.

The points are illustrative, NOT a clinical scoring system. Synthetic data.
"""

from datetime import date

from . import config


def days_waiting(patient, today: date) -> int:
    return max(0, (today - date.fromisoformat(patient["date_added"])).days)


def triage(patient, today: date | None = None) -> dict:
    """Score one patient and show how many points each rule gave."""
    today = today or date.today()
    waited = days_waiting(patient, today)

    stage = patient["disease_stage"]
    if patient["diagnosis"] in config.NON_MALIGNANT and "remission" in stage:
        stage = "Stable"

    breakdown = {
        "urgency": config.URGENCY_POINTS[patient["urgency"]],
        "diagnosis": config.DIAGNOSIS_POINTS[patient["diagnosis"]],
        "disease_stage": config.STAGE_POINTS[stage],
        "days_waiting": round(config.MAX_WAITING_POINTS
                              * min(waited, config.MAX_WAITING_DAYS)
                              / config.MAX_WAITING_DAYS, 1),
    }
    score = round(sum(breakdown.values()), 1)
    level = next(name for minimum, name in config.TRIAGE_LEVELS if score >= minimum)
    return {
        "score": score,
        "level": level,
        "days_waiting": waited,
        "breakdown": breakdown,
        "explanation": (f"{patient['urgency']} urgency, {patient['diagnosis']}, "
                        f"{patient['disease_stage'].lower()}, waiting {waited} days."),
    }


def triage_list(patients: list, today: date | None = None) -> list:
    """Patients still needing a transplant, most urgent first."""
    waiting = [
        {**p, "triage": triage(p, today)}
        for p in patients if p["status"] != "Transplanted"
    ]
    waiting.sort(key=lambda p: (-p["triage"]["score"], -p["triage"]["days_waiting"],
                                p["patient_id"]))
    return waiting
