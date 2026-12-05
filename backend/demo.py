"""
Print the triage list and a sample ranking. For testing in the terminal.

Run from the project root:
    python -m backend.demo            (most urgent patient)
    python -m backend.demo P0004      (a chosen patient)
"""

import sys

import pandas as pd

from . import config
from .ranking import load_model, rank_donors
from .triage import triage_list


def main():
    donors = pd.read_csv(config.DATA_DIR / "donors.csv")
    patients = pd.read_csv(config.DATA_DIR / "patients.csv").to_dict("records")
    centers = pd.read_csv(config.DATA_DIR / "centers.csv").to_dict("records")

    queue = triage_list(patients)
    print("Most urgent patients (SYNTHETIC data)")
    for p in queue[:5]:
        print(f"  {p['patient_id']}  {p['triage']['score']:5.1f}  "
              f"{p['triage']['level']:8s}  {p['triage']['explanation']}")

    wanted = sys.argv[1] if len(sys.argv) > 1 else queue[0]["patient_id"]
    patient = next((p for p in patients if p["patient_id"] == wanted), None)
    if patient is None:
        sys.exit(f"Unknown patient id: {wanted}")

    result = rank_donors(patient, donors, centers, load_model(), limit=5)
    print(f"\nTop donors for {wanted} "
          f"({result['total_candidates']} candidates)")
    if result["warning"]:
        print(f"  WARNING: {result['warning']}")
    for d in result["donors"]:
        print(f"\n  #{d['rank']}  {d['donor_id']}  final score {d['final_score']}")
        print(f"      {d['explanation']}")


if __name__ == "__main__":
    main()
