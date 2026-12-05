"""
Coordination pipeline and center suggestions.

A case moves one stage at a time:
Match Found -> Donor Contacted -> Confirmatory Typing -> Medical Workup
-> Collection Scheduled -> Transplanted

Slots: a case holds one HLA lab slot while it is in Confirmatory Typing, and one
apheresis slot while it is in Collection Scheduled. Free slots = the center's
slots_per_week minus the cases holding one.
"""

from datetime import datetime
from threading import RLock

from sqlalchemy import insert, select, update

from .db import cases, history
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
        return [dict(row) for row in rows]

    def get(self, case_id: int) -> dict:
        with self.engine.connect() as conn:
            row = conn.execute(
                select(cases).where(cases.c.case_id == case_id)).mappings().first()
            if row is None:
                raise KeyError(f"Case {case_id} not found")
            events = conn.execute(
                select(history.c.event, history.c.at)
                .where(history.c.case_id == case_id).order_by(history.c.id)).mappings().all()
        return {**row, "history": [dict(e) for e in events]}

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

    def _log(self, conn, case_id: int, event: str):
        conn.execute(insert(history).values(case_id=case_id, event=event, at=now()))

    def create(self, patient_id: str, donor_id: str, hla_score: int) -> dict:
        with self.lock:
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
                self._log(conn, case_id, f"Created at stage: {STAGES[0]}")
        return self.get(case_id)

    def advance(self, case_id: int, donor_city: str, center_id: str | None = None) -> dict:
        """
        Move a case to the next stage. If the stage needs a slot, use the chosen
        center, or else the nearest one with a free slot.
        """
        with self.lock:
            case = self.get(case_id)
            if case["status"] != "active":
                raise PipelineError(f"Case {case_id} is {case['status']}.")
            stage = STAGES[STAGES.index(case["stage"]) + 1]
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
                self._log(conn, case_id, event)
        return self.get(case_id)

    def close(self, case_id: int, reason: str) -> dict:
        """End a case early, e.g. the donor dropped out. Frees any slot."""
        with self.lock:
            case = self.get(case_id)
            if case["status"] != "active":
                raise PipelineError(f"Case {case_id} is already {case['status']}.")
            with self.engine.begin() as conn:
                conn.execute(update(cases).where(cases.c.case_id == case_id).values(
                    status="closed", close_reason=reason, updated_at=now()))
                self._log(conn, case_id, f"Closed: {reason}")
        return self.get(case_id)
