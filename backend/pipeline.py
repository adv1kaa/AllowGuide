"""
Coordination pipeline and center suggestions.

A case moves one stage at a time:
Match Found -> Donor Contacted -> Confirmatory Typing -> Medical Workup
-> Collection Scheduled -> Transplanted

Slots: a case holds one HLA lab slot while it is in Confirmatory Typing, and one
apheresis slot while it is in Collection Scheduled. Free slots = the center's
slots_per_week minus the cases holding one.

Consent: after the first call (Donor Contacted) a case cannot move on until the
donor's consent is recorded. Withdrawing it stops the case.
"""

from datetime import datetime
from threading import RLock

from sqlalchemy import insert, select, update

from .db import cases, consents, history
from .geo import CITY_COORDS, haversine_km

STAGES = ["Match Found", "Donor Contacted", "Confirmatory Typing",
          "Medical Workup", "Collection Scheduled", "Transplanted"]

# stage -> (column on the case, type of center)
SLOT_STAGES = {
    "Confirmatory Typing": ("lab_id", "HLA Lab"),
    "Collection Scheduled": ("apheresis_id", "Apheresis Center"),
}


class PipelineError(Exception):
    """A request that breaks a pipeline rule."""


# Stages from here on need recorded consent (samples and health checks).
CONSENT_FROM = STAGES.index("Confirmatory Typing")


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


class Pipeline:
    def __init__(self, engine, centers: list):
        self.engine = engine
        self.centers = {c["center_id"]: c for c in centers}
        self.lock = RLock()   # stops two requests taking the same last slot

    # ---- Reading ----

    def all_cases(self) -> list:
        with self.engine.connect() as conn:
            rows = conn.execute(select(cases).order_by(cases.c.case_id)).mappings().all()
        decisions = self.consent_by_case()
        return [{**row, "consent": decisions.get(row["case_id"])} for row in rows]

    def consent_by_case(self) -> dict:
        """The latest decision for each case."""
        with self.engine.connect() as conn:
            rows = conn.execute(select(consents.c.case_id, consents.c.decision)
                                .order_by(consents.c.id)).all()
        return {case_id: decision for case_id, decision in rows}

    def withdrawn_donors(self) -> set:
        """Donors who took consent back are not offered to any patient again."""
        with self.engine.connect() as conn:
            rows = conn.execute(select(consents.c.donor_id)
                                .where(consents.c.decision == "withdrawn")).all()
        return {donor_id for (donor_id,) in rows}

    def get(self, case_id: int) -> dict:
        with self.engine.connect() as conn:
            row = conn.execute(
                select(cases).where(cases.c.case_id == case_id)).mappings().first()
            if row is None:
                raise KeyError(f"Case {case_id} not found")
            events = conn.execute(
                select(history.c.event, history.c.at)
                .where(history.c.case_id == case_id).order_by(history.c.id)).mappings().all()
        return {**row, "consent": self.consent_by_case().get(case_id),
                "history": [dict(e) for e in events]}

    # ---- Centers ----

    def used_slots(self) -> dict:
        used = {}
        for case in self.all_cases():
            if case["status"] == "active" and case["stage"] in SLOT_STAGES:
                center_id = case[SLOT_STAGES[case["stage"]][0]]
                used[center_id] = used.get(center_id, 0) + 1
        return used

    def suggest(self, city: str, center_type: str, limit: int = 3) -> list:
        """Nearest centers of one type that still have a free slot."""
        used = self.used_slots()
        lat, lon = CITY_COORDS[city]
        options = []
        for center in self.centers.values():
            free = int(center["slots_per_week"]) - used.get(center["center_id"], 0)
            if center["type"] != center_type or free <= 0:
                continue
            options.append({
                "center_id": center["center_id"],
                "name": center["name"],
                "city": center["city"],
                "distance_km": round(haversine_km(lat, lon, center["latitude"],
                                                  center["longitude"]), 1),
                "free_slots": free,
                "slots_per_week": int(center["slots_per_week"]),
                "avg_turnaround_days": center.get("avg_turnaround_days"),
            })
        options.sort(key=lambda c: (c["distance_km"], c["center_id"]))
        return options[:limit]

    # ---- Changing ----

    def _log(self, conn, case_id: int, event: str, by: str = ""):
        if by:
            event += f" (by {by})"
        conn.execute(insert(history).values(case_id=case_id, event=event, at=now()))

    def create(self, patient_id: str, donor_id: str, hla_score: int, by: str = "") -> dict:
        with self.lock:
            if donor_id in self.withdrawn_donors():
                raise PipelineError(f"Donor {donor_id} has withdrawn consent.")
            for case in self.all_cases():
                if case["donor_id"] != donor_id:
                    continue
                if case["status"] in ("active", "completed"):
                    raise PipelineError(
                        f"Donor {donor_id} is already in case {case['case_id']}.")
                if case["patient_id"] == patient_id:
                    raise PipelineError(
                        f"This donor-patient pair was closed earlier: {case['close_reason']}")
            with self.engine.begin() as conn:
                case_id = conn.execute(insert(cases).values(
                    patient_id=patient_id, donor_id=donor_id, hla_score=hla_score,
                    stage=STAGES[0], status="active",
                    created_at=now(), updated_at=now(),
                )).inserted_primary_key[0]
                self._log(conn, case_id, f"Created at stage: {STAGES[0]}", by)
        return self.get(case_id)

    def advance(self, case_id: int, donor_city: str, center_id: str | None = None,
                by: str = "") -> dict:
        """
        Move a case to the next stage. If the stage needs a slot, use the chosen
        center, or else the nearest one with a free slot.
        """
        with self.lock:
            case = self.get(case_id)
            if case["status"] != "active":
                raise PipelineError(f"Case {case_id} is {case['status']}.")
            stage = STAGES[STAGES.index(case["stage"]) + 1]
            if STAGES.index(stage) >= CONSENT_FROM and case["consent"] != "given":
                raise PipelineError("Record the donor's consent before this step.")
            changes = {"stage": stage, "updated_at": now()}
            event = f"Moved to: {stage}"

            if stage in SLOT_STAGES:
                column, center_type = SLOT_STAGES[stage]
                options = self.suggest(donor_city, center_type, limit=len(self.centers))
                if center_id:
                    options = [o for o in options if o["center_id"] == center_id]
                if not options:
                    raise PipelineError(f"No free slot at a suitable {center_type}.")
                changes[column] = options[0]["center_id"]
                event += f" at {options[0]['name']}"

            if stage == STAGES[-1]:
                changes["status"] = "completed"
                # Other active cases for this patient are no longer needed.
                for other in self.all_cases():
                    if (other["patient_id"] == case["patient_id"]
                            and other["case_id"] != case_id and other["status"] == "active"):
                        self.close(other["case_id"], "Patient transplanted with another donor")

            with self.engine.begin() as conn:
                conn.execute(update(cases).where(cases.c.case_id == case_id).values(**changes))
                self._log(conn, case_id, event, by)
        return self.get(case_id)

    def record_consent(self, case_id: int, decision: str, language: str, by: str) -> dict:
        """decision is "given", "declined" or "withdrawn". The last two stop the case."""
        with self.lock:
            case = self.get(case_id)
            if case["status"] != "active":
                raise PipelineError(f"Case {case_id} is {case['status']}.")
            if case["stage"] == STAGES[0]:
                raise PipelineError("Contact the donor before asking for consent.")
            if decision == "withdrawn" and case["consent"] != "given":
                raise PipelineError("There is no consent to withdraw.")
            if decision != "withdrawn" and case["consent"] == "given":
                raise PipelineError("Consent is already recorded.")
            with self.engine.begin() as conn:
                conn.execute(insert(consents).values(
                    case_id=case_id, donor_id=case["donor_id"], decision=decision,
                    language=language, recorded_by=by or "unknown", at=now()))
                self._log(conn, case_id, f"Consent {decision}", by)
            if decision == "declined":
                self.close(case_id, "Donor did not give consent", by)
            if decision == "withdrawn":
                self.close(case_id, "Donor withdrew consent", by)
        return self.get(case_id)

    def close(self, case_id: int, reason: str, by: str = "") -> dict:
        """End a case early, e.g. the donor dropped out. Frees any slot."""
        with self.lock:
            case = self.get(case_id)
            if case["status"] != "active":
                raise PipelineError(f"Case {case_id} is already {case['status']}.")
            with self.engine.begin() as conn:
                conn.execute(update(cases).where(cases.c.case_id == case_id).values(
                    status="closed", close_reason=reason, updated_at=now()))
                self._log(conn, case_id, f"Closed: {reason}", by)
        return self.get(case_id)
