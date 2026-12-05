"""
Registry analytics. All numbers come from SYNTHETIC data.

"Dropout" means will_donate = 0 in the synthetic donor table.
"""

import pandas as pd

from . import config
from .matching import hla_scores

REGIONS = {
    "Delhi": "North", "Chandigarh": "North", "Rajasthan": "North",
    "Uttar Pradesh": "North", "Uttarakhand": "North",
    "Karnataka": "South", "Tamil Nadu": "South", "Telangana": "South", "Kerala": "South",
    "Maharashtra": "West", "Gujarat": "West",
    "West Bengal": "East", "Bihar": "East", "Odisha": "East", "Jharkhand": "East",
    "Madhya Pradesh": "Central", "Chhattisgarh": "Central",
    "Assam": "Northeast",
}


def dropout_by(donors: pd.DataFrame, column: pd.Series) -> list:
    grouped = donors.groupby(column, observed=True)["will_donate"].agg(["size", "mean"])
    return [
        {"group": str(group), "donors": int(row["size"]),
         "dropout_rate": round(1 - float(row["mean"]), 4)}
        for group, row in grouped.iterrows()
    ]


def match_summary(patients: list, donors: pd.DataFrame) -> dict:
    """Best available HLA score for every patient who is still waiting."""
    donors = donors[donors["age"] <= config.DONOR_MAX_AGE]
    rows = []
    for patient in patients:
        if patient["status"] == "Transplanted":
            continue
        scores = hla_scores(patient, donors)
        rows.append({
            "patient_id": patient["patient_id"],
            "diagnosis": patient["diagnosis"],
            "best_score": int(scores.max()),
            "donors_at_threshold": int((scores >= config.MIN_HLA_SCORE).sum()),
        })
    best = pd.Series([r["best_score"] for r in rows])
    gaps = sorted((r for r in rows if r["donors_at_threshold"] == 0),
                  key=lambda r: (r["best_score"], r["patient_id"]))
    return {
        "threshold": config.MIN_HLA_SCORE,
        "waiting_patients": len(rows),
        "patients_with_match": len(rows) - len(gaps),
        "best_score_distribution": [
            {"score": int(score), "patients": int(count)}
            for score, count in best.value_counts().sort_index().items()
        ],
        "patients_without_match": gaps,
    }


def registry_summary(donors: pd.DataFrame) -> dict:
    region = donors["state"].map(REGIONS).fillna("Other")
    years = donors["registration_date"].str[:4]
    age_band = pd.cut(donors["age"], [17, 25, 35, 45, 55],
                      labels=["18-25", "26-35", "36-45", "46-55"])
    return {
        "total_donors": len(donors),
        "dropout_rate": round(1 - float(donors["will_donate"].mean()), 4),
        "low_resolution_share": round(float((donors["hla_resolution"] == "Low").mean()), 4),
        "donors_by_state": sorted(dropout_by(donors, donors["state"]),
                                  key=lambda r: -r["donors"]),
        "donors_by_region": sorted(dropout_by(donors, region), key=lambda r: -r["donors"]),
        "dropout_by_registration_year": dropout_by(donors, years),
        "dropout_by_source": dropout_by(donors, donors["registration_source"]),
        "dropout_by_age_band": dropout_by(donors, age_band),
        "dropout_by_city_tier": dropout_by(donors, donors["city_tier"]),
    }
