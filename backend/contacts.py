"""
Donor contact details.

The synthetic data has no phone numbers or emails, so obviously FAKE ones are
made from the donor ID. Real Indian mobile numbers never start with 0, and
example.com is reserved for examples, so none of these can reach a real person.

Details are only handed out for donors with an active pipeline case.
"""


def demo_contact(donor_id: str) -> dict:
    number = donor_id.lstrip("D").zfill(5)
    return {
        "phone": f"+91 00000 {number}",
        "email": f"{donor_id.lower()}@example.com",
        "note": "Demo contact details, not real",
    }
