"""Pydantic models for incidents."""

from pydantic import BaseModel


class Incident(BaseModel):
    """A historical incident record."""

    id: int
    machine_id: str
    description: str
    resolution: str | None = None
    embedding_id: str | None = None
    created_at: str | None = None
