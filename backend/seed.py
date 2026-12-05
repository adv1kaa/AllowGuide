"""
Create demo pipeline cases so the board is not empty on first run.

patients.csv already says which patients are at "Match Found", "Workup" or
"Transplanted". Each of them is given their top ranked donor and moved to the
matching stage. Patients with no donor at the HLA threshold are skipped.
"""

from . import config
from .pipeline import STAGES, PipelineError
from .ranking import rank_donors

STATUS_STAGE = {"Match Found": "Match Found", "Workup": "Medical Workup",
                "Transplanted": "Transplanted"}


def seed_demo_cases(pipeline, patients, donors, centers, model):
    if pipeline.all_cases():     # only on an empty database
        return
    used = set()
    for patient in patients:
        if patient["status"] not in STATUS_STAGE:
            continue
        available = donors[~donors["donor_id"].isin(used)]
        result = rank_donors(patient, available, centers, model, limit=1)
        if result["below_threshold"]:
            continue
        donor = result["donors"][0]
        case = pipeline.create(patient["patient_id"], donor["donor_id"], donor["hla"]["score"])
        used.add(donor["donor_id"])
        try:
            for _ in range(STAGES.index(STATUS_STAGE[patient["status"]])):
                pipeline.advance(case["case_id"], donor["city"])
        except PipelineError:
            pass   # no free slot: the case stays at the stage it reached
