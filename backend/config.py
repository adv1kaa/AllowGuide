"""
All tunable numbers for matching, ranking and triage live here.

These weights are ILLUSTRATIVE choices for a hackathon demo. They are not
clinically validated. Doctors make the final decision.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
ML_DIR = ROOT / "ml"
MODEL_PATH = ML_DIR / "donor_model.pkl"

LOCI = ["A", "B", "C", "DRB1", "DQB1"]

# ---- Ranking ----
# Donors are ordered by HLA score FIRST. The final score only orders donors who
# have the same HLA score, so availability can never lift an 8/10 above a 10/10.
MIN_HLA_SCORE = 8

# final_score = weighted sum of three parts, each between 0 and 1.
FINAL_WEIGHTS = {"hla": 0.5, "availability": 0.3, "secondary": 0.2}

# The secondary part is itself a weighted sum (weights add up to 1).
SECONDARY_WEIGHTS = {
    "age": 0.35,
    "cmv": 0.25,
    "distance": 0.15,
    "weight": 0.10,
    "abo": 0.10,
    "sex": 0.05,
}

DONOR_MIN_AGE = 18          # age score 1.0
DONOR_MAX_AGE = 50          # age score 0.0; older donors are not suggested (DATRI: 18 to 50)
MAX_DISTANCE_KM = 1000      # distance score 0.0 from this far away

# ---- Triage (points, maximum total = 100) ----
URGENCY_POINTS = {"High": 35, "Medium": 20, "Low": 5}
DIAGNOSIS_POINTS = {
    "Acute Myeloid Leukemia (AML)": 25,
    "Acute Lymphoblastic Leukemia (ALL)": 25,
    "Aplastic Anemia": 22,
    "Myelodysplastic Syndrome (MDS)": 18,
    "Lymphoma": 15,
    "Chronic Myeloid Leukemia (CML)": 10,
    "Thalassemia Major": 10,
}
STAGE_POINTS = {"Active disease": 25, "Second remission": 18, "First remission": 12, "Stable": 5}
# "Remission" only makes sense for cancers. For these diagnoses a remission
# stage in the data is scored the same as "Stable".
NON_MALIGNANT = {"Aplastic Anemia", "Thalassemia Major"}
MAX_WAITING_POINTS = 15
MAX_WAITING_DAYS = 180      # waiting longer than this adds no extra points
TRIAGE_LEVELS = [(75, "Critical"), (55, "High"), (35, "Medium"), (0, "Low")]
