"""
HLA matching engine. Rule-based, NOT machine learning.

Each person has two alleles at each of five loci (A, B, C, DRB1, DQB1).
We count how many of the patient's 10 alleles the donor also has.
"""

from collections import Counter

import numpy as np

from .config import LOCI


def hla_match(patient, donor) -> dict:
    """
    Compare a patient and a donor (dicts or pandas rows with A_1, A_2 ... DQB1_2).

    The order of the two alleles at a locus does not matter. A Counter keeps
    track of repeats: a patient with the same allele twice needs the donor to
    have it twice to score 2.
    """
    loci, mismatched = {}, []
    for locus in LOCI:
        wanted = Counter([patient[f"{locus}_1"], patient[f"{locus}_2"]])
        offered = Counter([donor[f"{locus}_1"], donor[f"{locus}_2"]])
        matched = sum((wanted & offered).values())   # & = overlap of the two
        loci[locus] = {
            "matched": matched,
            "patient": [patient[f"{locus}_1"], patient[f"{locus}_2"]],
            "donor": [donor[f"{locus}_1"], donor[f"{locus}_2"]],
            "missing": sorted((wanted - offered).elements()),
        }
        if matched < 2:
            mismatched.append(locus)

    return {
        "score": sum(item["matched"] for item in loci.values()),
        "out_of": 2 * len(LOCI),
        "mismatched_loci": mismatched,
        "loci": loci,
    }


def hla_scores(patient, donors) -> np.ndarray:
    """
    The same score as hla_match, for a whole table of donors at once.

    Used to shortlist quickly; hla_match then gives the details.
    """
    total = np.zeros(len(donors), dtype=int)
    for locus in LOCI:
        first, second = patient[f"{locus}_1"], patient[f"{locus}_2"]
        d1 = donors[f"{locus}_1"].to_numpy()
        d2 = donors[f"{locus}_2"].to_numpy()
        if first == second:      # donor needs two copies to score 2
            total += (d1 == first).astype(int) + (d2 == first).astype(int)
        else:
            total += ((d1 == first) | (d2 == first)).astype(int)
            total += ((d1 == second) | (d2 == second)).astype(int)
    return total
