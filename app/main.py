"""Incident Copilot API.

Minimal read API over the incidents stored in SQLite:

    GET /incidents       -> list all incidents
    GET /incidents/{id}  -> a single incident (404 if not found)

Run with:
    uvicorn app.main:app --reload
"""

import sqlite3
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel

from app.db.database import get_db
from app.models.incident import Incident
from app.models.rca import RCAReport
from app.services.rca import RCAUnavailableError, generate_rca
from app.services.retrieval import retrieve_similar

app = FastAPI(title="Incident Copilot")

INCIDENT_COLUMNS = "id, machine_id, description, resolution, embedding_id, created_at"


@app.get("/incidents", response_model=list[Incident])
def list_incidents(conn: sqlite3.Connection = Depends(get_db)) -> list[Incident]:
    """Return all incidents, ordered by id."""
    rows = conn.execute(
        f"SELECT {INCIDENT_COLUMNS} FROM incidents ORDER BY id"
    ).fetchall()
    return [Incident(**dict(row)) for row in rows]


@app.get("/search")
def search_incidents(
    q: str, top_k: int = 3, conn: sqlite3.Connection = Depends(get_db)
) -> list[dict]:
    """Return the top_k incidents most similar to the free-text query `q`."""
    return retrieve_similar(q, top_k=top_k, conn=conn)


class RCARequest(BaseModel):
    """Free-text incident plus optional context for RCA generation."""

    query: str
    machine_id: str | None = None
    top_k: int = 3


@app.post("/rca", response_model=RCAReport)
def rca(req: RCARequest, conn: sqlite3.Connection = Depends(get_db)) -> RCAReport:
    """Generate root-cause hypotheses and recommendations for an incident.

    Retrieves similar incidents, grounds Claude with them, and returns an
    in-memory report with a code-derived confidence score.
    """
    try:
        return generate_rca(
            query=req.query,
            machine_id=req.machine_id,
            top_k=req.top_k,
            conn=conn,
            generated_at=datetime.now(timezone.utc).isoformat(),
        )
    except RCAUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/incidents/{incident_id}", response_model=Incident)
def get_incident(
    incident_id: int, conn: sqlite3.Connection = Depends(get_db)
) -> Incident:
    """Return a single incident by id, or 404 if it does not exist."""
    row = conn.execute(
        f"SELECT {INCIDENT_COLUMNS} FROM incidents WHERE id = ?",
        (incident_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail=f"Incident {incident_id} not found")
    return Incident(**dict(row))
