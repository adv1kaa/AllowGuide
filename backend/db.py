"""
Database (SQLite for the hackathon).

SQLAlchemy is used so that switching to PostgreSQL only needs a different
DATABASE_URL, e.g. postgresql://user:password@host/allowguide

The synthetic CSVs are loaded into the database the first time it is created.
"""

import os

import pandas as pd
from sqlalchemy import (Column, Integer, MetaData, String, Table, create_engine,
                        inspect)

from . import config

DEFAULT_URL = os.getenv("DATABASE_URL",
                        f"sqlite:///{(config.DATA_DIR / 'allowguide.db').as_posix()}")

metadata = MetaData()

# One row per patient-donor pair that someone pressed "Initiate" on.
cases = Table(
    "cases", metadata,
    Column("case_id", Integer, primary_key=True),
    Column("patient_id", String, nullable=False),
    Column("donor_id", String, nullable=False),
    Column("hla_score", Integer, nullable=False),
    Column("stage", String, nullable=False),
    Column("status", String, nullable=False),        # "active", "completed" or "closed"
    Column("close_reason", String),
    Column("lab_id", String),                         # HLA lab for confirmatory typing
    Column("apheresis_id", String),                   # center for collection
    Column("created_at", String, nullable=False),
    Column("updated_at", String, nullable=False),
)

history = Table(
    "case_history", metadata,
    Column("id", Integer, primary_key=True),
    Column("case_id", Integer, nullable=False),
    Column("event", String, nullable=False),
    Column("at", String, nullable=False),
)


# Every consent decision is kept (never overwritten); the latest one counts.
consents = Table(
    "consents", metadata,
    Column("id", Integer, primary_key=True),
    Column("case_id", Integer, nullable=False),
    Column("donor_id", String, nullable=False),
    Column("decision", String, nullable=False),       # "given", "declined" or "withdrawn"
    Column("language", String, nullable=False),       # language it was explained in
    Column("recorded_by", String, nullable=False),    # staff ID (not verified in this demo)
    Column("at", String, nullable=False),
)


def connect(url: str = DEFAULT_URL):
    """Open the database, creating tables and loading the CSVs if needed."""
    engine = create_engine(url)
    for name in ("donors", "patients", "centers"):
        if not inspect(engine).has_table(name):
            pd.read_csv(config.DATA_DIR / f"{name}.csv").to_sql(name, engine, index=False)
    metadata.create_all(engine)
    return engine


def load_table(engine, name: str) -> pd.DataFrame:
    return pd.read_sql_table(name, engine)


def records(frame: pd.DataFrame) -> list:
    """Table -> list of dicts, with missing values as None (valid JSON)."""
    return frame.astype(object).where(frame.notna(), None).to_dict("records")
