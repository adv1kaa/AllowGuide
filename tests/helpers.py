"""Small hand-made people for the tests."""

BASE_HLA = {
    "A_1": "A*01:01", "A_2": "A*02:01",
    "B_1": "B*07:02", "B_2": "B*08:01",
    "C_1": "C*07:01", "C_2": "C*07:02",
    "DRB1_1": "DRB1*03:01", "DRB1_2": "DRB1*15:01",
    "DQB1_1": "DQB1*02:01", "DQB1_2": "DQB1*06:02",
}


def person(**changes) -> dict:
    base = {
        **BASE_HLA,
        "donor_id": "D1", "name": "Test Donor", "age": 30, "sex": "M",
        "blood_group": "O+", "cmv_status": "Positive", "weight_kg": 70.0,
        "city": "Chennai", "state": "Tamil Nadu", "city_tier": 1,
        "years_since_registration": 1.0, "followups_sent": 2, "followups_answered": 2,
        "responded_last_sms": 1, "days_since_profile_update": 30,
        "previous_blood_donor": 1, "distance_to_center_km": 0.0,
        "registration_source": "Hospital Drive", "hla_resolution": "High",
    }
    return {**base, **changes}
