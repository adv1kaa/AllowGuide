"""
AllowGuide API.

Decision SUPPORT only - doctors make the final call. All data is SYNTHETIC.

Run from the project root:   uvicorn backend.main:app --reload
Interactive docs:            http://localhost:8000/docs
"""

import json
import logging
import re
from contextlib import asynccontextmanager

from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from typing import Literal

from pydantic import BaseModel, Field

from rag.chatbot import Chatbot, ChatError

from . import config
from .analytics import match_summary, registry_summary
from .contacts import demo_contact
from .db import DEFAULT_URL, connect, load_table, records
from .matching import hla_match
from .pipeline import SLOT_STAGES, STAGES, Pipeline, PipelineError
from .ranking import load_model, rank_donors
from .seed import seed_demo_cases
from .triage import triage, triage_list

DISCLAIMER = "Synthetic data. Decision support only; doctors make the final call."


class NewCase(BaseModel):
    patient_id: str
    donor_id: str
    # Must be true to start a case with a donor under the HLA threshold.
    acknowledge_below_threshold: bool = False


class Advance(BaseModel):
    center_id: str | None = None   # empty = nearest center with a free slot


class Close(BaseModel):
    reason: str = Field(min_length=3, max_length=200)


class Consent(BaseModel):
    decision: Literal["given", "declined", "withdrawn"]
    language: Literal["en", "hi", "ta", "te", "ml"] = "en"


def staff(x_staff_id: str | None) -> str:
    """Who did it, for the case history. NOT verified: the sign-in is a demo."""
    return re.sub(r"[^A-Za-z0-9_-]", "", x_staff_id or "")[:30]


class Question(BaseModel):
    question: str = Field(min_length=2, max_length=500)


class Store:
    """Everything loaded once at start-up and shared by the requests."""

    def __init__(self, database_url: str, seed_demo: bool):
        engine = connect(database_url)
        self.donors = load_table(engine, "donors")
        self.patients = {p["patient_id"]: p for p in records(load_table(engine, "patients"))}
        self.centers = records(load_table(engine, "centers"))
        self.donor_index = {d: i for i, d in enumerate(self.donors["donor_id"])}
        self.model = load_model()
        self.pipeline = Pipeline(engine, self.centers)
        if seed_demo:
            seed_demo_cases(self.pipeline, self.patients.values(), self.donors,
                            self.centers, self.model)
        # Donor data does not change while running, so compute this once.
        self.registry = registry_summary(self.donors)

    def transplanted(self) -> set:
        # A completed pipeline case means the patient is now transplanted.
        return {c["patient_id"] for c in self.pipeline.all_cases() if c["status"] == "completed"}

    def patient(self, patient_id: str, transplanted: set | None = None) -> dict:
        if patient_id not in self.patients:
            raise KeyError(f"Patient {patient_id} not found")
        patient = dict(self.patients[patient_id])
        # Lists pass `transplanted` in, so the cases are read once, not per patient.
        if patient_id in (self.transplanted() if transplanted is None else transplanted):
            patient["status"] = "Transplanted"
        return patient

    def all_patients(self) -> list:
        done = self.transplanted()
        return [self.patient(p, done) for p in self.patients]

    def donor(self, donor_id: str) -> dict:
        if donor_id not in self.donor_index:
            raise KeyError(f"Donor {donor_id} not found")
        donor = records(self.donors.iloc[[self.donor_index[donor_id]]])[0]
        donor.pop("will_donate")   # training label, never shown for a donor
        return donor

    def case_view(self, case: dict) -> dict:
        """Add the names a Kanban card needs."""
        patient = self.patients[case["patient_id"]]
        donor = self.donor(case["donor_id"])
        names = {c["center_id"]: c["name"] for c in self.centers}
        return {
            **case,
            "patient_name": patient["name"],
            "urgency_level": triage(patient)["level"],
            "donor_name": donor["name"],
            "donor_city": donor["city"],
            "donor_contact": (demo_contact(case["donor_id"])
                              if case["status"] == "active" else None),
            "lab_name": names.get(case["lab_id"]),
            "apheresis_name": names.get(case["apheresis_id"]),
        }


def create_app(database_url: str = DEFAULT_URL, seed_demo: bool = True) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.store = Store(database_url, seed_demo)
        yield
        app.state.store.pipeline.engine.dispose()

    app = FastAPI(title="AllowGuide API", description=DISCLAIMER, lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],  # React dev server
        allow_methods=["*"], allow_headers=["*"],
    )

    @app.exception_handler(KeyError)
    async def not_found(request: Request, error: KeyError):
        return JSONResponse({"detail": error.args[0]}, status_code=404)

    @app.exception_handler(PipelineError)
    async def conflict(request: Request, error: PipelineError):
        return JSONResponse({"detail": str(error)}, status_code=409)

    def store() -> Store:
        return app.state.store

    chatbot = Chatbot()

    @app.get("/api/health")
    def health():
        return {"status": "ok", "disclaimer": DISCLAIMER}

    # ---- Patients and donors ----

    @app.get("/api/patients")
    def patients(include_transplanted: bool = False):
        """Patients with triage scores, most urgent first."""
        everyone = store().all_patients()
        waiting = triage_list(everyone)
        if include_transplanted:
            waiting += [{**p, "triage": None} for p in everyone
                        if p["status"] == "Transplanted"]
        return waiting

    @app.get("/api/patients/{patient_id}")
    def patient_detail(patient_id: str):
        patient = store().patient(patient_id)
        mine = [store().case_view(c) for c in store().pipeline.all_cases()
                if c["patient_id"] == patient_id]
        return {**patient, "triage": triage(patient), "cases": mine}

    @app.get("/api/patients/{patient_id}/donors")
    def ranked_donors(patient_id: str, limit: int = Query(10, ge=1, le=50)):
        """
        Ranked donor candidates. Donors busy with another patient, or already
        dropped for this patient, are left out.
        """
        patient = store().patient(patient_id)
        unavailable, own_cases = store().pipeline.withdrawn_donors(), {}
        for case in store().pipeline.all_cases():
            if case["patient_id"] == patient_id and case["status"] != "closed":
                own_cases[case["donor_id"]] = case["case_id"]
            elif case["status"] != "closed" or case["patient_id"] == patient_id:
                unavailable.add(case["donor_id"])

        donors = store().donors
        result = rank_donors(patient, donors[~donors["donor_id"].isin(unavailable)],
                             store().centers, store().model, limit=limit)
        for candidate in result["donors"]:
            case_id = own_cases.get(candidate["donor_id"])
            active = case_id and store().pipeline.get(case_id)["status"] == "active"
            candidate["case_id"] = case_id
            candidate["contact"] = demo_contact(candidate["donor_id"]) if active else None
        return {**result, "patient_id": patient_id, "disclaimer": DISCLAIMER}

    @app.get("/api/donors/{donor_id}")
    def donor_detail(donor_id: str):
        return store().donor(donor_id)

    # ---- Pipeline ----

    @app.get("/api/pipeline")
    def board():
        return {"stages": STAGES,
                "cases": [store().case_view(c) for c in store().pipeline.all_cases()]}

    @app.post("/api/pipeline", status_code=201)
    def initiate(body: NewCase, x_staff_id: str | None = Header(None)):
        patient = store().patient(body.patient_id)
        donor = store().donor(body.donor_id)
        if donor["age"] > config.DONOR_MAX_AGE:
            raise PipelineError(f"Donors over {config.DONOR_MAX_AGE} cannot be contacted.")
        if patient["status"] == "Transplanted":
            raise PipelineError("This patient has already been transplanted.")
        score = hla_match(patient, donor)["score"]
        if score < config.MIN_HLA_SCORE and not body.acknowledge_below_threshold:
            raise PipelineError(
                f"HLA match is {score}/10, below the {config.MIN_HLA_SCORE}/10 threshold. "
                "Set acknowledge_below_threshold to continue.")
        case = store().pipeline.create(body.patient_id, body.donor_id, score,
                                       by=staff(x_staff_id))
        return store().case_view(case)

    @app.get("/api/pipeline/{case_id}")
    def case_detail(case_id: int):
        return store().case_view(store().pipeline.get(case_id))

    @app.get("/api/pipeline/{case_id}/suggestions")
    def suggestions(case_id: int):
        """Nearest HLA labs and apheresis centers (to the donor) with free slots."""
        case = store().pipeline.get(case_id)
        city = store().donor(case["donor_id"])["city"]
        return {kind: store().pipeline.suggest(city, kind)
                for _, kind in SLOT_STAGES.values()}

    @app.post("/api/pipeline/{case_id}/advance")
    def advance(case_id: int, body: Advance | None = None,
                x_staff_id: str | None = Header(None)):
        case = store().pipeline.get(case_id)
        city = store().donor(case["donor_id"])["city"]
        center_id = body.center_id if body else None
        return store().case_view(store().pipeline.advance(case_id, city, center_id,
                                                          staff(x_staff_id)))

    @app.post("/api/pipeline/{case_id}/close")
    def close(case_id: int, body: Close, x_staff_id: str | None = Header(None)):
        return store().case_view(
            store().pipeline.close(case_id, body.reason, staff(x_staff_id)))

    @app.post("/api/pipeline/{case_id}/consent")
    def consent(case_id: int, body: Consent, x_staff_id: str | None = Header(None)):
        return store().case_view(store().pipeline.record_consent(
            case_id, body.decision, body.language, staff(x_staff_id)))

    # ---- Donor chatbot ----

    @app.get("/api/chat/status")
    def chat_status():
        return {"documents": chatbot.documents()}

    @app.post("/api/chat")
    def chat(body: Question):
        try:
            return chatbot.ask(body.question)
        except ChatError as error:
            raise HTTPException(503, str(error))
        except Exception as error:   # network, quota or API key problems
            logging.getLogger("allowguide").error("Chatbot failed: %s", type(error).__name__)
            raise HTTPException(502, "The chatbot could not reach Gemini. Check the "
                                     "internet connection and API key, then try again.")

    # ---- Centers, analytics, model ----

    @app.get("/api/centers")
    def centers():
        used = store().pipeline.used_slots()
        return [{**c, "used_slots": used.get(c["center_id"], 0)} for c in store().centers]

    @app.get("/api/analytics")
    def analytics():
        everyone = store().pipeline.all_cases()
        return {
            "matching": match_summary(store().all_patients(), store().donors),
            "registry": store().registry,
            "pipeline": [
                {"stage": s, "cases": sum(c["stage"] == s and c["status"] != "closed"
                                          for c in everyone)}
                for s in STAGES
            ],
            "closed_cases": sum(c["status"] == "closed" for c in everyone),
            "disclaimer": DISCLAIMER,
        }

    @app.get("/api/model")
    def model_info():
        path = config.ML_DIR / "metrics.json"
        if not path.exists():
            raise HTTPException(404, "Train the model first: python ml/train_model.py")
        return json.loads(path.read_text(encoding="utf-8"))

    # ---- The built screens (only when frontend/dist exists, e.g. when hosted) ----
    # Must stay last, so it never takes over an /api address.
    dist = (config.ROOT / "frontend" / "dist").resolve()
    if (dist / "index.html").exists():
        @app.get("/{path:path}", include_in_schema=False)
        def screens(path: str):
            if path == "api" or path.startswith("api/"):
                raise HTTPException(404, "Not found")
            file = (dist / path).resolve()
            if file.is_relative_to(dist) and file.is_file():
                return FileResponse(file)
            return FileResponse(dist / "index.html")   # React handles page addresses

    return app


app = create_app()
