import pandas as pd

from backend import config
from backend.matching import hla_match, hla_scores

from .helpers import person


def test_identical_is_10():
    result = hla_match(person(), person())
    assert result["score"] == 10
    assert result["mismatched_loci"] == []


def test_allele_order_does_not_matter():
    swapped = person(A_1="A*02:01", A_2="A*01:01")
    assert hla_match(person(), swapped)["score"] == 10


def test_one_mismatch_is_reported():
    result = hla_match(person(), person(B_2="B*51:01"))
    assert result["score"] == 9
    assert result["mismatched_loci"] == ["B"]
    assert result["loci"]["B"]["missing"] == ["B*08:01"]


def test_homozygous_donor_counts_once():
    # Patient has two different A alleles, donor has the same one twice.
    result = hla_match(person(), person(A_2="A*01:01"))
    assert result["loci"]["A"]["matched"] == 1


def test_homozygous_patient_needs_two_copies():
    patient = person(A_2="A*01:01")
    assert hla_match(patient, person())["loci"]["A"]["matched"] == 1
    assert hla_match(patient, person(A_2="A*01:01"))["loci"]["A"]["matched"] == 2


def test_nothing_in_common_is_0():
    donor = person(**{key: "X" for key in person() if key.endswith(("_1", "_2"))})
    result = hla_match(person(), donor)
    assert result["score"] == 0
    assert len(result["mismatched_loci"]) == 5


def test_fast_scores_agree_with_detailed_match():
    donors = pd.read_csv(config.DATA_DIR / "donors.csv").head(500)
    patients = pd.read_csv(config.DATA_DIR / "patients.csv").to_dict("records")
    for patient in patients[:10]:
        slow = [hla_match(patient, d)["score"] for d in donors.to_dict("records")]
        assert hla_scores(patient, donors).tolist() == slow
