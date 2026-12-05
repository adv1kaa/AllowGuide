from datetime import date

from backend.triage import triage, triage_list

TODAY = date(2026, 12, 5)


def patient(**changes) -> dict:
    base = {"patient_id": "P1", "diagnosis": "Acute Myeloid Leukemia (AML)",
            "disease_stage": "Active disease", "urgency": "High",
            "date_added": "2026-06-01", "status": "Searching"}
    return {**base, **changes}


def test_worst_case_scores_100():
    result = triage(patient(date_added="2025-01-01"), TODAY)
    assert result["score"] == 100
    assert result["level"] == "Critical"


def test_higher_urgency_scores_higher():
    assert triage(patient(), TODAY)["score"] > triage(patient(urgency="Low"), TODAY)["score"]


def test_waiting_longer_scores_higher():
    new = triage(patient(date_added="2026-12-01"), TODAY)
    old = triage(patient(date_added="2026-08-01"), TODAY)
    assert old["score"] > new["score"]
    assert new["days_waiting"] == 4


def test_remission_ignored_for_non_malignant():
    result = triage(patient(diagnosis="Thalassemia Major",
                            disease_stage="Second remission"), TODAY)
    assert result["breakdown"]["disease_stage"] == 5


def test_list_is_sorted_and_skips_transplanted():
    patients = [
        patient(patient_id="LOW", urgency="Low"),
        patient(patient_id="DONE", status="Transplanted"),
        patient(patient_id="HIGH"),
    ]
    assert [p["patient_id"] for p in triage_list(patients, TODAY)] == ["HIGH", "LOW"]
