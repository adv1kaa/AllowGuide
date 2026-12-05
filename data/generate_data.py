"""
Synthetic data generator for the Stem Cell / Bone Marrow Matching Dashboard
Code Relay 5.0 - AI for Bharat

Creates 3 CSV files:
  donors.csv   - 10,000 synthetic donors (with HLA types + dropout label for ML)
  patients.csv - 80 synthetic patients needing a transplant
  centers.csv  - transplant hospitals, HLA labs and apheresis centers

NO REAL PERSON'S DATA IS USED. Everything is randomly generated.

HLA NOTE: The allele/haplotype lists below are an approximate, simplified set of
alleles common in Indian populations, for demo purposes. For better realism,
replace them with frequencies from allelefrequencies.net (Indian populations)
or NMDP's South Asian haplotype frequencies.

Run:  pip install pandas numpy faker
      python data/generate_data.py
"""

import random
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from faker import Faker

SEED = 42
random.seed(SEED)
np.random.seed(SEED)
fake = Faker("en_IN")
Faker.seed(SEED)

N_DONORS = 10_000
N_PATIENTS = 80
TODAY = date(2026, 12, 4)
DATA_DIR = Path(__file__).resolve().parent  # CSVs are written next to this script

LOCI = ["A", "B", "C", "DRB1", "DQB1"]

# ---------------------------------------------------------------------------
# 1. HLA alleles commonly reported in Indian populations (approximate weights)
# ---------------------------------------------------------------------------
ALLELES = {
    "A": {"A*01:01": 10, "A*02:01": 9, "A*11:01": 14, "A*24:02": 12, "A*33:03": 10,
          "A*68:01": 6, "A*03:01": 5, "A*02:11": 6, "A*31:01": 4, "A*26:01": 5,
          "A*32:01": 3, "A*02:06": 3},
    "B": {"B*40:06": 9, "B*51:01": 8, "B*35:03": 6, "B*44:03": 7, "B*52:01": 7,
          "B*57:01": 6, "B*15:02": 3, "B*37:01": 4, "B*07:02": 5, "B*08:01": 4,
          "B*58:01": 5, "B*35:01": 6, "B*13:01": 3, "B*18:01": 3},
    "C": {"C*07:02": 12, "C*06:02": 12, "C*15:02": 8, "C*04:01": 10, "C*12:03": 6,
          "C*01:02": 6, "C*07:01": 8, "C*03:04": 5, "C*14:02": 3, "C*08:01": 3},
    "DRB1": {"DRB1*15:01": 14, "DRB1*07:01": 12, "DRB1*03:01": 8, "DRB1*13:02": 5,
             "DRB1*11:01": 6, "DRB1*10:01": 6, "DRB1*12:02": 4, "DRB1*14:04": 4,
             "DRB1*04:03": 3, "DRB1*15:02": 5, "DRB1*13:01": 4},
    "DQB1": {"DQB1*06:01": 12, "DQB1*02:01": 10, "DQB1*05:03": 6, "DQB1*06:02": 9,
             "DQB1*03:01": 10, "DQB1*02:02": 9, "DQB1*05:01": 8, "DQB1*06:03": 4,
             "DQB1*03:03": 4},
}

# Common extended haplotypes (alleles inherited together). Sampling whole
# haplotypes makes donor-patient matches realistic instead of near-impossible.
HAPLOTYPES = [
    (("A*33:03", "B*44:03", "C*07:01", "DRB1*07:01", "DQB1*02:02"), 8),
    (("A*01:01", "B*57:01", "C*06:02", "DRB1*07:01", "DQB1*03:03"), 6),
    (("A*11:01", "B*40:06", "C*15:02", "DRB1*15:01", "DQB1*06:01"), 7),
    (("A*24:02", "B*40:06", "C*15:02", "DRB1*15:02", "DQB1*06:01"), 5),
    (("A*01:01", "B*08:01", "C*07:01", "DRB1*03:01", "DQB1*02:01"), 5),
    (("A*02:11", "B*40:06", "C*15:02", "DRB1*15:01", "DQB1*06:02"), 4),
    (("A*11:01", "B*35:03", "C*04:01", "DRB1*15:01", "DQB1*06:01"), 4),
    (("A*26:01", "B*35:01", "C*04:01", "DRB1*15:02", "DQB1*06:01"), 3),
    (("A*24:02", "B*52:01", "C*12:03", "DRB1*15:02", "DQB1*06:01"), 4),
    (("A*03:01", "B*07:02", "C*07:02", "DRB1*15:01", "DQB1*06:02"), 4),
    (("A*68:01", "B*51:01", "C*07:02", "DRB1*13:02", "DQB1*06:03"), 3),
    (("A*02:01", "B*51:01", "C*15:02", "DRB1*11:01", "DQB1*03:01"), 3),
    (("A*01:01", "B*37:01", "C*06:02", "DRB1*10:01", "DQB1*05:01"), 3),
    (("A*33:03", "B*58:01", "C*03:04", "DRB1*03:01", "DQB1*02:01"), 3),
    (("A*31:01", "B*35:01", "C*04:01", "DRB1*14:04", "DQB1*05:03"), 2),
    (("A*11:01", "B*15:02", "C*08:01", "DRB1*12:02", "DQB1*03:01"), 2),
]
HAPLO_PROB_COMMON = 0.55  # chance a haplotype is a "common" one vs. random alleles


def weighted_choice(d):
    keys, weights = zip(*d.items())
    return random.choices(keys, weights=weights, k=1)[0]


def random_haplotype():
    if random.random() < HAPLO_PROB_COMMON:
        haps, w = zip(*HAPLOTYPES)
        return random.choices(haps, weights=w, k=1)[0]
    return tuple(weighted_choice(ALLELES[locus]) for locus in LOCI)


def random_hla():
    """Return dict like {'A_1': 'A*11:01', 'A_2': 'A*24:02', ...}"""
    h1, h2 = random_haplotype(), random_haplotype()
    out = {}
    for i, locus in enumerate(LOCI):
        a, b = sorted([h1[i], h2[i]])
        out[f"{locus}_1"], out[f"{locus}_2"] = a, b
    return out


# ---------------------------------------------------------------------------
# 2. Locations
# ---------------------------------------------------------------------------
CITIES = {  # city: (state, lat, lon, tier, population weight)
    "Mumbai": ("Maharashtra", 19.08, 72.88, 1, 10), "Delhi": ("Delhi", 28.61, 77.21, 1, 10),
    "Bengaluru": ("Karnataka", 12.97, 77.59, 1, 8), "Chennai": ("Tamil Nadu", 13.08, 80.27, 1, 8),
    "Hyderabad": ("Telangana", 17.39, 78.49, 1, 7), "Kolkata": ("West Bengal", 22.57, 88.36, 1, 7),
    "Pune": ("Maharashtra", 18.52, 73.86, 1, 5), "Ahmedabad": ("Gujarat", 23.02, 72.57, 1, 5),
    "Jaipur": ("Rajasthan", 26.91, 75.79, 2, 4), "Lucknow": ("Uttar Pradesh", 26.85, 80.95, 2, 4),
    "Kochi": ("Kerala", 9.93, 76.27, 2, 3), "Chandigarh": ("Chandigarh", 30.73, 76.78, 2, 3),
    "Bhopal": ("Madhya Pradesh", 23.26, 77.41, 2, 3), "Coimbatore": ("Tamil Nadu", 11.02, 76.96, 2, 3),
    "Vellore": ("Tamil Nadu", 12.92, 79.13, 2, 2), "Patna": ("Bihar", 25.59, 85.14, 2, 3),
    "Bhubaneswar": ("Odisha", 20.30, 85.82, 2, 2), "Guwahati": ("Assam", 26.14, 91.74, 2, 2),
    "Indore": ("Madhya Pradesh", 22.72, 75.86, 2, 3), "Nagpur": ("Maharashtra", 21.15, 79.09, 2, 2),
    "Raipur": ("Chhattisgarh", 21.25, 81.63, 3, 2), "Ranchi": ("Jharkhand", 23.34, 85.31, 3, 2),
    "Dehradun": ("Uttarakhand", 30.32, 78.03, 3, 1), "Varanasi": ("Uttar Pradesh", 25.32, 82.97, 3, 2),
    "Madurai": ("Tamil Nadu", 9.93, 78.12, 3, 2), "Mysuru": ("Karnataka", 12.30, 76.64, 3, 1),
    "Siliguri": ("West Bengal", 26.73, 88.40, 3, 1), "Jodhpur": ("Rajasthan", 26.24, 73.02, 3, 1),
}

# Cities that have an apheresis / transplant center in our demo network
CENTER_CITIES = ["Mumbai", "Delhi", "Bengaluru", "Chennai", "Hyderabad", "Kolkata",
                 "Pune", "Ahmedabad", "Jaipur", "Lucknow", "Kochi", "Chandigarh",
                 "Vellore", "Bhubaneswar", "Guwahati"]


def haversine_km(lat1, lon1, lat2, lon2):
    r = 6371
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dphi, dlmb = np.radians(lat2 - lat1), np.radians(lon2 - lon1)
    a = np.sin(dphi / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dlmb / 2) ** 2
    return 2 * r * np.arcsin(np.sqrt(a))


def nearest_center_km(city):
    _, lat, lon, _, _ = CITIES[city]
    return min(haversine_km(lat, lon, CITIES[c][1], CITIES[c][2]) for c in CENTER_CITIES)


# ---------------------------------------------------------------------------
# 3. Centers
# ---------------------------------------------------------------------------
def make_centers():
    rows, cid = [], 1
    for city in CENTER_CITIES:
        state, lat, lon, tier, _ = CITIES[city]
        for ctype in ["Transplant Hospital", "HLA Lab", "Apheresis Center"]:
            if ctype != "Transplant Hospital" and tier == 2 and random.random() < 0.3:
                continue  # not every smaller city has every facility
            rows.append({
                "center_id": f"C{cid:03d}",
                "name": f"{city} {ctype} (Demo)",
                "type": ctype,
                "city": city, "state": state,
                "latitude": round(lat + random.uniform(-0.05, 0.05), 4),
                "longitude": round(lon + random.uniform(-0.05, 0.05), 4),
                "slots_per_week": random.randint(3, 15) if ctype != "Transplant Hospital" else random.randint(1, 5),
                "avg_turnaround_days": random.randint(3, 10) if ctype == "HLA Lab" else None,
            })
            cid += 1
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# 4. Donors (+ dropout label for the ML model)
# ---------------------------------------------------------------------------
SOURCES = {"College Drive": 40, "Corporate Drive": 15, "Online Signup": 25,
           "Hospital Drive": 12, "Patient Family Appeal": 8}
SOURCE_EFFECT = {"College Drive": -0.2, "Corporate Drive": 0.0, "Online Signup": -0.1,
                 "Hospital Drive": 0.3, "Patient Family Appeal": 0.6}
BLOOD = {"O+": 37, "B+": 32, "A+": 22, "AB+": 7, "O-": 1, "B-": 1, "A-": 0.6, "AB-": 0.4}


def sigmoid(x):
    return 1 / (1 + np.exp(-x))


def make_donors():
    city_names = list(CITIES)
    city_w = [CITIES[c][4] for c in city_names]
    rows = []
    for i in range(N_DONORS):
        sex = random.choices(["M", "F"], weights=[62, 38])[0]
        age = int(np.clip(np.random.normal(30, 7), 18, 55))
        reg_years = round(min(np.random.exponential(3.5), age - 18 + 0.5, 15), 1)
        reg_date = TODAY - timedelta(days=int(reg_years * 365))
        city = random.choices(city_names, weights=city_w)[0]
        state, _, _, tier, _ = CITIES[city]
        source = weighted_choice(SOURCES)

        # Engagement features (older registrations -> less engagement)
        followups_sent = max(1, int(reg_years * 1.5) + random.randint(0, 2))
        engage = sigmoid(1.0 - 0.35 * reg_years + SOURCE_EFFECT[source] + np.random.normal(0, 0.8))
        followups_answered = int(np.random.binomial(followups_sent, engage))
        responded_last_sms = int(random.random() < engage)
        days_since_profile_update = int(min(reg_years * 365,
                                            np.random.exponential(200 if engage > 0.5 else 900)))
        previous_blood_donor = int(random.random() < 0.35)
        dist_km = round(nearest_center_km(city), 1)
        weight = round(np.clip(np.random.normal(72 if sex == "M" else 60, 11), 45, 120), 1)

        # ---- Hidden "true" logic behind dropout (the model must learn this) ----
        response_rate = followups_answered / followups_sent
        logit = (0.4
                 - 0.28 * reg_years
                 + 1.6 * responded_last_sms
                 + 1.4 * response_rate
                 - 0.002 * days_since_profile_update
                 + 0.6 * previous_blood_donor
                 + SOURCE_EFFECT[source]
                 - 0.0012 * dist_km
                 - 0.03 * max(0, age - 35)
                 - 0.25 * (tier - 1)
                 + np.random.normal(0, 1.0))   # noise: real life is unpredictable
        will_donate = int(random.random() < sigmoid(logit))

        row = {
            "donor_id": f"D{i + 1:05d}",
            "name": fake.name_male() if sex == "M" else fake.name_female(),
            "age": age, "sex": sex,
            "blood_group": weighted_choice(BLOOD),
            "weight_kg": weight,
            "city": city, "state": state, "city_tier": tier,
            "registration_date": reg_date.isoformat(),
            "years_since_registration": reg_years,
            "registration_source": source,
            "followups_sent": followups_sent,
            "followups_answered": followups_answered,
            "responded_last_sms": responded_last_sms,
            "days_since_profile_update": days_since_profile_update,
            "previous_blood_donor": previous_blood_donor,
            "distance_to_center_km": dist_km,
            "cmv_status": random.choices(["Positive", "Negative"], weights=[80, 20])[0],
            "hla_resolution": random.choices(["High", "Low"], weights=[45, 55])[0],
        }
        row.update(random_hla())
        row["will_donate"] = will_donate  # ML TARGET LABEL
        rows.append(row)
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# 5. Patients
# ---------------------------------------------------------------------------
DIAGNOSES = {"Acute Myeloid Leukemia (AML)": 25, "Acute Lymphoblastic Leukemia (ALL)": 20,
             "Thalassemia Major": 20, "Aplastic Anemia": 15, "Myelodysplastic Syndrome (MDS)": 8,
             "Chronic Myeloid Leukemia (CML)": 5, "Lymphoma": 7}
URGENCY_BASE = {"Acute Myeloid Leukemia (AML)": 3, "Acute Lymphoblastic Leukemia (ALL)": 3,
                "Aplastic Anemia": 3, "Myelodysplastic Syndrome (MDS)": 2,
                "Lymphoma": 2, "Thalassemia Major": 1, "Chronic Myeloid Leukemia (CML)": 1}


def make_patients(centers):
    hospitals = centers[centers.type == "Transplant Hospital"]
    rows = []
    for i in range(N_PATIENTS):
        dx = weighted_choice(DIAGNOSES)
        age = random.randint(2, 17) if dx == "Thalassemia Major" else random.randint(3, 65)
        urgency = int(np.clip(URGENCY_BASE[dx] + random.choice([-1, 0, 0, 1]), 1, 3))
        hosp = hospitals.sample(1, random_state=SEED + i).iloc[0]
        sex = random.choice(["M", "F"])
        row = {
            "patient_id": f"P{i + 1:04d}",
            "name": fake.name_male() if sex == "M" else fake.name_female(),
            "age": age, "sex": sex,
            "blood_group": weighted_choice(BLOOD),
            "weight_kg": round(np.clip(np.random.normal(20 + age * 1.6 if age < 18 else 65, 8), 10, 110), 1),
            "diagnosis": dx,
            "disease_stage": random.choice(["First remission", "Second remission", "Active disease", "Stable"]),
            "urgency": {1: "Low", 2: "Medium", 3: "High"}[urgency],
            "hospital_id": hosp.center_id, "hospital_city": hosp.city,
            "date_added": (TODAY - timedelta(days=random.randint(1, 240))).isoformat(),
            "cmv_status": random.choices(["Positive", "Negative"], weights=[80, 20])[0],
            "status": random.choices(["Searching", "Match Found", "Workup", "Transplanted"],
                                     weights=[55, 20, 15, 10])[0],
        }
        row.update(random_hla())
        rows.append(row)
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# 6. Quick sanity check: how many patients have a 10/10 or 9/10 donor?
# ---------------------------------------------------------------------------
def match_score(p, d):
    """Count allele matches out of 10 (order-independent per locus)."""
    score = 0
    for locus in LOCI:
        pa = [p[f"{locus}_1"], p[f"{locus}_2"]]
        da = [d[f"{locus}_1"], d[f"{locus}_2"]]
        for allele in pa:
            if allele in da:
                score += 1
                da.remove(allele)
    return score


def match_report(patients, donors):
    d_recs = donors[[f"{l}_{k}" for l in LOCI for k in (1, 2)]].to_dict("records")
    best = []
    for _, p in patients.iterrows():
        scores = [match_score(p, d) for d in d_recs]
        best.append(max(scores))
    best = pd.Series(best)
    print("\nBest available match per patient (out of 10):")
    print(best.value_counts().sort_index(ascending=False).to_string())


if __name__ == "__main__":
    centers = make_centers()
    donors = make_donors()
    patients = make_patients(centers)

    centers.to_csv(DATA_DIR / "centers.csv", index=False)
    donors.to_csv(DATA_DIR / "donors.csv", index=False)
    patients.to_csv(DATA_DIR / "patients.csv", index=False)

    print(f"centers.csv : {len(centers)} rows")
    print(f"donors.csv  : {len(donors)} rows  | will_donate rate = {donors.will_donate.mean():.1%}")
    print(f"patients.csv: {len(patients)} rows")
    match_report(patients, donors)
