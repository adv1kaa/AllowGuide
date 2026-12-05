"""
Final donor ranking: HLA match + availability prediction + secondary factors.

This is decision SUPPORT. It orders candidates; doctors decide.
All data is synthetic.
"""

import sys

import joblib
import numpy as np
import pandas as pd

from . import config
from .geo import nearest_center
from .matching import hla_match, hla_scores

sys.path.append(str(config.ML_DIR))
from explain import predict_with_reasons, prepare_features  # noqa: E402  (ml/explain.py)


def clamp(value: float) -> float:
    return max(0.0, min(1.0, value))


# ---- Secondary factors: each returns a score between 0 and 1 ----

def age_score(donor_age) -> float:
    """Younger donors are preferred."""
    return clamp((config.DONOR_MAX_AGE - donor_age)
                 / (config.DONOR_MAX_AGE - config.DONOR_MIN_AGE))


def cmv_score(patient_cmv: str, donor_cmv: str) -> float:
    """Same CMV status is best. A positive donor for a negative patient is worst."""
    if patient_cmv == donor_cmv:
        return 1.0
    return 0.0 if patient_cmv == "Negative" else 0.5


def abo_type(patient_group: str, donor_group: str) -> str:
    """
    ABO compatibility (the +/- Rh sign is ignored). A mismatch does NOT rule a
    stem cell donor out, it only means extra care is needed.
    """
    antigens = {"O": set(), "A": {"A"}, "B": {"B"}, "AB": {"A", "B"}}
    p = antigens[patient_group.rstrip("+-")]
    d = antigens[donor_group.rstrip("+-")]
    if p == d:
        return "identical"
    donor_has_extra, patient_has_extra = bool(d - p), bool(p - d)
    if donor_has_extra and patient_has_extra:
        return "bidirectional mismatch"
    return "major mismatch" if donor_has_extra else "minor mismatch"


ABO_SCORES = {"identical": 1.0, "minor mismatch": 0.7,
              "major mismatch": 0.4, "bidirectional mismatch": 0.3}


def sex_score(donor_sex: str) -> float:
    return 1.0 if donor_sex == "M" else 0.7


def weight_score(patient_kg: float, donor_kg: float) -> float:
    """A donor at least as heavy as the patient scores 1."""
    return clamp(donor_kg / patient_kg)


def distance_score(km: float) -> float:
    return clamp(1 - km / config.MAX_DISTANCE_KM)


def secondary_factors(patient, donor, distance_km: float) -> dict:
    parts = {
        "age": age_score(donor["age"]),
        "cmv": cmv_score(patient["cmv_status"], donor["cmv_status"]),
        "abo": ABO_SCORES[abo_type(patient["blood_group"], donor["blood_group"])],
        "sex": sex_score(donor["sex"]),
        "weight": weight_score(patient["weight_kg"], donor["weight_kg"]),
        "distance": distance_score(distance_km),
    }
    total = sum(config.SECONDARY_WEIGHTS[name] * score for name, score in parts.items())
    return {"score": total, "parts": parts}


def final_score(hla_score: int, availability: float, secondary: float) -> float:
    """Combined score from 0 to 100."""
    w = config.FINAL_WEIGHTS
    return 100 * (w["hla"] * hla_score / 10
                  + w["availability"] * availability
                  + w["secondary"] * secondary)


def explanation_text(candidate: dict, patient) -> str:
    """One readable paragraph for a donor card."""
    hla = candidate["hla"]
    text = f"{hla['score']}/10 HLA match"
    if hla["mismatched_loci"]:
        text += f" (mismatch at {', '.join(hla['mismatched_loci'])})"
    text += f". Predicted availability {candidate['availability']:.0%}"
    if candidate["reasons"]:
        text += f": {'; '.join(r['text'] for r in candidate['reasons'])}"

    cmv = ("CMV status matches" if candidate["cmv_status"] == patient["cmv_status"]
           else f"CMV mismatch (donor {candidate['cmv_status'].lower()}, "
                f"patient {patient['cmv_status'].lower()})")
    sex = "male" if candidate["sex"] == "M" else "female"
    text += (f". {candidate['age']}-year-old {sex}, {cmv}, ABO {candidate['abo']}, "
             f"{candidate['distance_km']:g} km to {candidate['apheresis_center']['name']}.")
    if candidate["needs_confirmatory_typing"]:
        text += " Low-resolution HLA typing: confirm before relying on this match."
    return text


def load_model(path=config.MODEL_PATH) -> dict:
    return joblib.load(path)


def rank_donors(patient, donors: pd.DataFrame, centers: list, model_bundle: dict,
                limit: int = 10) -> dict:
    """
    Rank donors for one patient.

    If nobody reaches MIN_HLA_SCORE, the closest matches are returned with a
    warning so the doctor knows they are below the threshold.
    """
    if not donors.empty:
        donors = donors[donors["age"] <= config.DONOR_MAX_AGE]
    if donors.empty:
        return {"below_threshold": True, "warning": "No donors available.",
                "total_candidates": 0, "donors": []}

    scores = hla_scores(patient, donors)
    best = int(scores.max())
    below_threshold = best < config.MIN_HLA_SCORE
    cutoff = best if below_threshold else config.MIN_HLA_SCORE
    keep = np.flatnonzero(scores >= cutoff)

    # Predict availability for all shortlisted donors in one go.
    shortlist = donors.iloc[keep]
    records = shortlist.to_dict("records")
    X = prepare_features(shortlist)[model_bundle["columns"]]
    probabilities = model_bundle["model"].predict_proba(X)[:, 1]

    nearest = {}   # donor city -> (center, km), so each city is computed once
    candidates = []
    for i, donor, probability in zip(keep, records, probabilities):
        hla = hla_match(patient, donor)
        city = donor["city"]
        if city not in nearest:
            nearest[city] = nearest_center(city, centers, "Apheresis Center")
        center, km = nearest[city]
        secondary = secondary_factors(patient, donor, km)
        candidates.append({
            "donor_id": donor["donor_id"],
            "name": donor["name"],
            "age": int(donor["age"]),
            "sex": donor["sex"],
            "blood_group": donor["blood_group"],
            "cmv_status": donor["cmv_status"],
            "weight_kg": float(donor["weight_kg"]),
            "city": city,
            "state": donor["state"],
            "hla": hla,
            "availability": round(float(probability), 4),
            "abo": abo_type(patient["blood_group"], donor["blood_group"]),
            "secondary_score": round(secondary["score"], 4),
            "secondary_parts": {k: round(v, 3) for k, v in secondary["parts"].items()},
            "distance_km": km,
            "apheresis_center": {"center_id": center["center_id"], "name": center["name"]},
            "needs_confirmatory_typing": donor["hla_resolution"] == "Low",
            "final_score": round(final_score(hla["score"], float(probability),
                                             secondary["score"]), 2),
            "row": int(i),
        })

    # HLA score first, then final score. donor_id keeps ties in a fixed order.
    candidates.sort(key=lambda c: (-c["hla"]["score"], -c["final_score"], c["donor_id"]))
    top = candidates[:limit]

    # SHAP reasons are only needed for the donors we actually show.
    if top:
        explained = predict_with_reasons(model_bundle, donors.iloc[[c["row"] for c in top]])
        for rank, (candidate, result) in enumerate(zip(top, explained), start=1):
            candidate["rank"] = rank
            candidate["reasons"] = result["reasons"]
            candidate["explanation"] = explanation_text(candidate, patient)
            del candidate["row"]

    warning = None
    if below_threshold:
        warning = (f"No donor reaches {config.MIN_HLA_SCORE}/10. Showing the closest "
                   f"matches ({best}/10). Specialist review required.")
    return {
        "below_threshold": below_threshold,
        "threshold": config.MIN_HLA_SCORE,
        "warning": warning,
        "total_candidates": len(candidates),
        "donors": top,
    }
