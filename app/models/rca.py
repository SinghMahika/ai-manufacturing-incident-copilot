"""Pydantic models for root-cause analysis (RCA).

Two layers:
  * `RCAAnalysis` is what the LLM returns (forced via structured output) —
    hypotheses and recommendations, each citing retrieved incident ids.
  * `RCAReport` is the final assembled response: the analysis plus the
    grounding incidents, a code-derived confidence score, and provenance.
"""

from pydantic import BaseModel, Field


class Hypothesis(BaseModel):
    """A candidate root cause, grounded in retrieved incidents."""

    statement: str = Field(description="The proposed root cause, stated plainly.")
    cited_incident_ids: list[int] = Field(
        default_factory=list,
        description="IDs of retrieved incidents this hypothesis is based on.",
    )
    rationale: str = Field(
        description="Why the cited incidents support this hypothesis."
    )


class Recommendation(BaseModel):
    """A recommended maintenance action, grounded in retrieved incidents."""

    action: str = Field(description="The recommended action.")
    cited_incident_ids: list[int] = Field(
        default_factory=list,
        description="IDs of retrieved incidents whose resolution backs this action.",
    )
    rationale: str = Field(description="Why this action follows from the citations.")


class RCAAnalysis(BaseModel):
    """The structured output produced by Claude."""

    hypotheses: list[Hypothesis]
    recommendations: list[Recommendation]


class RetrievedIncident(BaseModel):
    """A grounding incident echoed back for full traceability."""

    id: int
    machine_id: str
    description: str
    resolution: str | None = None
    score: float


class RCAReport(BaseModel):
    """The final, in-memory RCA response returned by the API."""

    query: str
    machine_id: str | None = None
    hypotheses: list[Hypothesis]
    recommendations: list[Recommendation]
    retrieved_incidents: list[RetrievedIncident]
    confidence: float = Field(ge=0.0, le=1.0)
    confidence_basis: str
    generated_at: str
    model: str
