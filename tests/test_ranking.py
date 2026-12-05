import pandas as pd
import pytest

from backend import config
from backend.ranking import (abo_type, age_score, cmv_score, load_model,
                             rank_donors, weight_score)

from .helpers import person

CENTERS = [{"center_id": "C1", "name": "Chennai Apheresis (Test)", "type": "Apheresis Center",
            "latitude": 13.08, "longitude": 80.27}]

# A donor who is unlikely to respond.
UNLIKELY = {"responded_last_sms": 0, "followups_answered": 0, "followups_sent": 12,
            "years_since_registration": 9.0, "days_since_profile_update": 2000}


@pytest.fixture(scope="module")
def model():
    if not config.MODEL_PATH.exists():
        pytest.skip("Train the model first: python ml/train_model.py")
    return load_model()


def test_weights_add_up_to_one():
    assert sum(config.FINAL_WEIGHTS.values()) == pytest.approx(1)
    assert sum(config.SECONDARY_WEIGHTS.values()) == pytest.approx(1)


def test_secondary_factor_rules():
    assert age_score(20) > age_score(45)
    assert cmv_score("Negative", "Negative") > cmv_score("Positive", "Negative")
    assert cmv_score("Positive", "Negative") > cmv_score("Negative", "Positive")
    assert weight_score(40, 70) == 1
    assert weight_score(100, 50) == 0.5


@pytest.mark.parametrize("patient, donor, expected", [
    ("A+", "A-", "identical"),
    ("A+", "O+", "minor mismatch"),
    ("O+", "A+", "major mismatch"),
    ("A+", "B+", "bidirectional mismatch"),
])
def test_abo(patient, donor, expected):
    assert abo_type(patient, donor) == expected


def test_hla_beats_availability(model):
    donors = pd.DataFrame([
        person(donor_id="WILLING_9", B_2="B*51:01"),
        person(donor_id="UNLIKELY_10", **UNLIKELY),
    ])
    result = rank_donors(person(), donors, CENTERS, model)
    assert [d["donor_id"] for d in result["donors"]] == ["UNLIKELY_10", "WILLING_9"]


def test_availability_orders_equal_matches(model):
    donors = pd.DataFrame([
        person(donor_id="UNLIKELY", **UNLIKELY),
        person(donor_id="WILLING"),
    ])
    result = rank_donors(person(), donors, CENTERS, model)
    assert [d["donor_id"] for d in result["donors"]] == ["WILLING", "UNLIKELY"]
    assert all(d["explanation"].startswith("10/10 HLA match") for d in result["donors"])
    assert result["below_threshold"] is False


def test_donors_under_threshold_are_hidden(model):
    donors = pd.DataFrame([
        person(donor_id="GOOD"),
        person(donor_id="SEVEN", A_1="X", A_2="X", B_1="X"),
    ])
    result = rank_donors(person(), donors, CENTERS, model)
    assert [d["donor_id"] for d in result["donors"]] == ["GOOD"]


def test_warning_when_nobody_reaches_threshold(model):
    donors = pd.DataFrame([
        person(donor_id="SEVEN", A_1="X", A_2="X", B_1="X"),
        person(donor_id="SIX", A_1="X", A_2="X", B_1="X", B_2="X"),
    ])
    result = rank_donors(person(), donors, CENTERS, model)
    assert result["below_threshold"] is True
    assert "7/10" in result["warning"]
    assert [d["donor_id"] for d in result["donors"]] == ["SEVEN"]


def test_low_resolution_is_flagged(model):
    result = rank_donors(person(), pd.DataFrame([person(hla_resolution="Low")]), CENTERS, model)
    assert result["donors"][0]["needs_confirmatory_typing"]
    assert "Low-resolution" in result["donors"][0]["explanation"]


def test_no_donors(model):
    assert rank_donors(person(), pd.DataFrame([]), CENTERS, model)["donors"] == []


def test_donors_over_age_limit_are_excluded(model):
    donors = pd.DataFrame([
        person(donor_id="AT_LIMIT", age=50),
        person(donor_id="TOO_OLD", age=51),
    ])
    result = rank_donors(person(), donors, CENTERS, model)
    assert [d["donor_id"] for d in result["donors"]] == ["AT_LIMIT"]
