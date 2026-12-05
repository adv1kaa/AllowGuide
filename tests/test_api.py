import pytest
from fastapi.testclient import TestClient

from backend import config
from backend.main import create_app
from backend.pipeline import STAGES


@pytest.fixture
def client(tmp_path):
    """A fresh, empty database for every test (your real one is untouched)."""
    if not config.MODEL_PATH.exists():
        pytest.skip("Train the model first: python ml/train_model.py")
    url = f"sqlite:///{(tmp_path / 'test.db').as_posix()}"
    with TestClient(create_app(url, seed_demo=False)) as test_client:
        yield test_client


def find_patient(client, below_threshold=False):
    """A waiting patient with at least two candidates (or only weak ones)."""
    for patient in client.get("/api/patients").json():
        result = client.get(f"/api/patients/{patient['patient_id']}/donors").json()
        if result["below_threshold"] == below_threshold and (
                below_threshold or len(result["donors"]) >= 2):
            return patient["patient_id"], result["donors"]
    raise AssertionError("No suitable patient in the data")


def start(client, patient_id, donor_id, **extra):
    return client.post("/api/pipeline",
                       json={"patient_id": patient_id, "donor_id": donor_id, **extra})


def consent(client, case_id, decision):
    return client.post(f"/api/pipeline/{case_id}/consent", json={"decision": decision},
                       headers={"X-Staff-Id": "DOC-001"})


def test_patients_sorted_by_urgency(client):
    scores = [p["triage"]["score"] for p in client.get("/api/patients").json()]
    assert scores == sorted(scores, reverse=True)


def test_unknown_ids_give_404(client):
    assert client.get("/api/patients/NOPE").status_code == 404
    assert client.get("/api/donors/NOPE").status_code == 404
    assert client.get("/api/pipeline/999").status_code == 404


def test_donor_label_is_never_returned(client):
    assert "will_donate" not in client.get("/api/donors/D00001").json()


def test_full_pipeline(client):
    patient_id, donors = find_patient(client)
    first = start(client, patient_id, donors[0]["donor_id"]).json()
    backup = start(client, patient_id, donors[1]["donor_id"]).json()
    assert start(client, patient_id, donors[0]["donor_id"]).status_code == 409

    case_id = first["case_id"]
    for expected in STAGES[1:]:
        if expected == "Confirmatory Typing":
            assert client.post(f"/api/pipeline/{case_id}/advance").status_code == 409
            assert consent(client, case_id, "given").status_code == 200
        case = client.post(f"/api/pipeline/{case_id}/advance").json()
        assert case["stage"] == expected

    assert case["status"] == "completed"
    assert case["lab_name"] and case["apheresis_name"]
    assert client.post(f"/api/pipeline/{case_id}/advance").status_code == 409
    # The backup case closes and the patient leaves the waiting list.
    assert client.get(f"/api/pipeline/{backup['case_id']}").json()["status"] == "closed"
    assert patient_id not in [p["patient_id"] for p in client.get("/api/patients").json()]


def test_dropped_donor_is_not_suggested_again(client):
    patient_id, donors = find_patient(client)
    case = start(client, patient_id, donors[0]["donor_id"]).json()
    client.post(f"/api/pipeline/{case['case_id']}/close", json={"reason": "Donor declined"})
    ranked = client.get(f"/api/patients/{patient_id}/donors").json()["donors"]
    assert donors[0]["donor_id"] not in [d["donor_id"] for d in ranked]


def test_slots_are_used_and_freed(client):
    patient_id, donors = find_patient(client)
    case_id = start(client, patient_id, donors[0]["donor_id"]).json()["case_id"]
    url = f"/api/pipeline/{case_id}"
    before = client.get(f"{url}/suggestions").json()["HLA Lab"][0]
    client.post(f"{url}/advance")
    consent(client, case_id, "given")
    case = client.post(f"{url}/advance").json()          # Confirmatory Typing
    assert case["lab_id"] == before["center_id"]
    used = {c["center_id"]: c["used_slots"] for c in client.get("/api/centers").json()}
    assert used[case["lab_id"]] == 1
    client.post(f"{url}/close", json={"reason": "Donor declined"})
    assert all(c["used_slots"] == 0 for c in client.get("/api/centers").json())


def test_below_threshold_needs_acknowledgement(client):
    patient_id, donors = find_patient(client, below_threshold=True)
    donor_id = donors[0]["donor_id"]
    assert start(client, patient_id, donor_id).status_code == 409
    response = start(client, patient_id, donor_id, acknowledge_below_threshold=True)
    assert response.status_code == 201


def test_analytics_and_model(client):
    data = client.get("/api/analytics").json()
    matching = data["matching"]
    assert (matching["patients_with_match"] + len(matching["patients_without_match"])
            == matching["waiting_patients"])
    assert sum(r["donors"] for r in data["registry"]["donors_by_region"]) == 10000
    assert "xgboost" in client.get("/api/model").json()["models"]


def test_contact_only_while_case_is_active(client):
    patient_id, donors = find_patient(client)
    assert donors[0]["contact"] is None
    case = start(client, patient_id, donors[0]["donor_id"]).json()
    assert case["donor_contact"]["email"].endswith("@example.com")
    ranked = client.get(f"/api/patients/{patient_id}/donors").json()["donors"]
    shown = [d["donor_id"] for d in ranked if d["contact"]]
    assert shown == [donors[0]["donor_id"]]
    closed = client.post(f"/api/pipeline/{case['case_id']}/close",
                         json={"reason": "Donor declined"}).json()
    assert closed["donor_contact"] is None


def test_withdrawn_consent_stops_case_and_hides_donor(client):
    patient_id, donors = find_patient(client)
    donor_id = donors[0]["donor_id"]
    case_id = start(client, patient_id, donor_id).json()["case_id"]
    assert consent(client, case_id, "given").status_code == 409   # not contacted yet
    client.post(f"/api/pipeline/{case_id}/advance")
    assert consent(client, case_id, "withdrawn").status_code == 409
    assert consent(client, case_id, "given").json()["consent"] == "given"

    case = consent(client, case_id, "withdrawn").json()
    assert case["status"] == "closed" and case["donor_contact"] is None
    history = client.get(f"/api/pipeline/{case_id}").json()["history"]
    assert "Consent withdrawn (by DOC-001)" in [e["event"] for e in history]
    ranked = client.get(f"/api/patients/{patient_id}/donors").json()["donors"]
    assert donor_id not in [d["donor_id"] for d in ranked]
    assert start(client, patient_id, donor_id).status_code == 409


def test_declined_consent_stops_case(client):
    patient_id, donors = find_patient(client)
    case_id = start(client, patient_id, donors[0]["donor_id"]).json()["case_id"]
    client.post(f"/api/pipeline/{case_id}/advance")
    case = consent(client, case_id, "declined").json()
    assert case["close_reason"] == "Donor did not give consent"
