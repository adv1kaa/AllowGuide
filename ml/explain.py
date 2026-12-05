"""
Features and SHAP explanations for the donor availability model.

Used by train_model.py now and by the backend later, so that training and
prediction always prepare the data in exactly the same way.

All data in this project is SYNTHETIC.
"""

import numpy as np
import pandas as pd
import shap

NUMERIC_FEATURES = [
    "age", "city_tier", "years_since_registration", "followups_sent",
    "followups_answered", "responded_last_sms", "days_since_profile_update",
    "previous_blood_donor", "distance_to_center_km",
]
CATEGORICAL_FEATURES = ["registration_source", "sex"]
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES

# Text columns are turned into 0/1 columns ("one-hot encoding").
# The categories are fixed so that a single donor gets the same columns
# as the full training set.
CATEGORIES = {
    "registration_source": ["College Drive", "Corporate Drive", "Online Signup",
                            "Hospital Drive", "Patient Family Appeal"],
    "sex": ["F", "M"],
}

FEATURE_LABELS = {
    "age": "Age",
    "city_tier": "City tier",
    "years_since_registration": "Years since registration",
    "followups_sent": "Follow-ups sent",
    "followups_answered": "Follow-ups answered",
    "responded_last_sms": "Responded to last SMS",
    "days_since_profile_update": "Days since profile update",
    "previous_blood_donor": "Previous blood donor",
    "distance_to_center_km": "Distance to center (km)",
    "registration_source": "Registration source",
    "sex": "Sex",
}


def prepare_features(donors: pd.DataFrame) -> pd.DataFrame:
    """Pick the model features and one-hot encode the text columns."""
    X = donors[NUMERIC_FEATURES].astype(float)
    for column, values in CATEGORIES.items():
        for value in values:
            X[f"{column}={value}"] = (donors[column] == value).astype(float)
    return X


def shap_by_feature(model, X: pd.DataFrame) -> pd.DataFrame:
    """
    SHAP value of every ORIGINAL feature for every donor.

    A positive value pushed the prediction towards "will donate", a negative
    value pushed it away. Values are in log-odds units. The one-hot columns of
    one feature are added back together.
    """
    values = shap.TreeExplainer(model).shap_values(X)
    values = pd.DataFrame(values, columns=X.columns, index=X.index)
    return pd.DataFrame({
        feature: values[[c for c in X.columns if c.split("=")[0] == feature]].sum(axis=1)
        for feature in FEATURES
    })


def global_importance(contributions: pd.DataFrame) -> list:
    """Average size of each feature's effect, largest first."""
    mean_abs = contributions.abs().mean().sort_values(ascending=False)
    return [
        {"feature": f, "label": FEATURE_LABELS[f], "mean_abs_shap": round(float(v), 4)}
        for f, v in mean_abs.items()
    ]


def describe(feature: str, donor: pd.Series) -> str:
    """Plain-English statement of the donor's value for one feature."""
    v = donor[feature]
    if feature == "responded_last_sms":
        return "Responded to the last SMS" if v else "No response to the last SMS"
    if feature == "previous_blood_donor":
        return "Has donated blood before" if v else "Has not donated blood before"
    if feature == "followups_answered":
        return f"Answered {int(v)} of {int(donor['followups_sent'])} follow-ups"
    if feature == "followups_sent":
        return f"Has been sent {int(v)} follow-ups"
    if feature == "years_since_registration":
        return f"Registered {v:g} years ago"
    if feature == "days_since_profile_update":
        return f"Profile updated {int(v)} days ago"
    if feature == "distance_to_center_km":
        return "Lives in a city with a center" if v == 0 else f"Lives {v:g} km from a center"
    if feature == "age":
        return f"Age {int(v)}"
    if feature == "city_tier":
        return f"Lives in a tier-{int(v)} city"
    if feature == "registration_source":
        return f"Registered through: {v}"
    return "Male donor" if v == "M" else "Female donor"


def donor_reasons(donor: pd.Series, contribution: pd.Series, top_n: int = 3) -> list:
    """The top reasons behind one donor's score, strongest first."""
    strongest = contribution.abs().sort_values(ascending=False).head(top_n).index
    reasons = []
    for feature in strongest:
        raises = bool(contribution[feature] > 0)
        reasons.append({
            "feature": feature,
            "text": f"{describe(feature, donor)} {'raises' if raises else 'lowers'} score",
            "effect": "raises" if raises else "lowers",
            "shap": round(float(contribution[feature]), 4),
        })
    return reasons


def predict_with_reasons(bundle: dict, donors: pd.DataFrame, top_n: int = 3) -> list:
    """
    Availability probability + reasons for each donor.

    `bundle` is what joblib.load("ml/donor_model.pkl") returns.
    """
    model = bundle["model"]
    X = prepare_features(donors)[bundle["columns"]]
    probabilities = np.asarray(model.predict_proba(X))[:, 1]
    contributions = shap_by_feature(model, X)
    return [
        {
            "donor_id": donor["donor_id"],
            "availability": round(float(probability), 4),
            "reasons": donor_reasons(donor, contributions.loc[index], top_n),
        }
        for (index, donor), probability in zip(donors.iterrows(), probabilities)
    ]
