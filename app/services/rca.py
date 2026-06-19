"""RCA generation service.

Pipeline: retrieve similar incidents -> ground Claude with them -> force a
structured RCAAnalysis -> validate citations -> compute a code-derived
confidence score -> assemble an in-memory RCAReport.

Confidence is computed deterministically in code (never asked of the LLM), so
it is reproducible and explainable. Nothing is persisted — the report is
returned to the caller and discarded.
"""

import sqlite3

from app.models.rca import (
    Hypothesis,
    RCAAnalysis,
    RCAReport,
    Recommendation,
    RetrievedIncident,
)
from app.services.prompts import RCA_SYSTEM_PROMPT, build_rca_user_prompt
from app.services.retrieval import retrieve_similar

MODEL = "claude-opus-4-8"
MAX_TOKENS = 4096

# A retrieved incident must clear this cosine similarity to count as "support".
SUPPORT_THRESHOLD = 0.1

# Confidence weights (sum to 1.0): top match dominates, then breadth of support,
# then how well the generated output is actually grounded in citations.
_W_TOP_SCORE = 0.6
_W_SUPPORT = 0.2
_W_COVERAGE = 0.2


class RCAUnavailableError(RuntimeError):
    """Raised when the Claude SDK or API key is not available."""


def _get_client():
    """Lazily import and construct the Anthropic client.

    Imported lazily so the rest of the app runs without the `anthropic`
    package installed; only RCA needs it.
    """
    try:
        import anthropic
    except ImportError as exc:  # pragma: no cover - environment dependent
        raise RCAUnavailableError(
            "The 'anthropic' package is not installed. Run `pip install anthropic`."
        ) from exc

    try:
        return anthropic.Anthropic()
    except Exception as exc:  # missing/!invalid ANTHROPIC_API_KEY, etc.
        raise RCAUnavailableError(
            "Could not initialize the Anthropic client. Is ANTHROPIC_API_KEY set?"
        ) from exc


def _valid_ids(retrieved: list[dict]) -> set[int]:
    return {inc["id"] for inc in retrieved}


def _enforce_citations(analysis: RCAAnalysis, retrieved: list[dict]) -> RCAAnalysis:
    """Drop any cited id that is not in the retrieved set.

    Guards traceability (Principle 4) and prevents fabricated citations
    (Principle 2): a recommendation can only point at incidents we actually
    retrieved.
    """
    allowed = _valid_ids(retrieved)

    def clean(ids: list[int]) -> list[int]:
        return [i for i in ids if i in allowed]

    return RCAAnalysis(
        hypotheses=[
            Hypothesis(
                statement=h.statement,
                cited_incident_ids=clean(h.cited_incident_ids),
                rationale=h.rationale,
            )
            for h in analysis.hypotheses
        ],
        recommendations=[
            Recommendation(
                action=r.action,
                cited_incident_ids=clean(r.cited_incident_ids),
                rationale=r.rationale,
            )
            for r in analysis.recommendations
        ],
    )


def _compute_confidence(
    analysis: RCAAnalysis, retrieved: list[dict]
) -> tuple[float, str]:
    """Deterministic confidence in [0, 1] plus a human-readable basis.

    confidence = 0.6*top_score + 0.2*support_ratio + 0.2*citation_coverage
    """
    if not retrieved:
        return 0.0, "No similar incidents were retrieved; cannot ground an analysis."

    top_score = max(inc["score"] for inc in retrieved)
    supporting = sum(1 for inc in retrieved if inc["score"] >= SUPPORT_THRESHOLD)
    support_ratio = supporting / len(retrieved)

    items = list(analysis.hypotheses) + list(analysis.recommendations)
    if items:
        cited = sum(1 for it in items if it.cited_incident_ids)
        coverage = cited / len(items)
    else:
        # Nothing was generated — treat as no grounding from the output side.
        coverage = 0.0

    confidence = (
        _W_TOP_SCORE * top_score
        + _W_SUPPORT * support_ratio
        + _W_COVERAGE * coverage
    )
    confidence = round(max(0.0, min(1.0, confidence)), 4)

    basis = (
        f"Top match {round(top_score, 4)}; "
        f"{supporting}/{len(retrieved)} retrieved incidents above the "
        f"{SUPPORT_THRESHOLD} similarity threshold; "
        f"{int(coverage * 100)}% of generated items cite a retrieved incident."
    )
    return confidence, basis


def generate_rca(
    query: str,
    machine_id: str | None = None,
    top_k: int = 3,
    conn: sqlite3.Connection | None = None,
    generated_at: str = "",
) -> RCAReport:
    """Generate an in-memory RCA report for a free-text incident `query`.

    `generated_at` is injected by the caller (an ISO timestamp) so this stays
    deterministic and easy to test.
    """
    retrieved = retrieve_similar(query, top_k=top_k, conn=conn)

    if not retrieved:
        # Honest low-confidence path (Principle 5): refer to similar incidents
        # when available — here none are, so we don't speculate.
        analysis = RCAAnalysis(hypotheses=[], recommendations=[])
    else:
        client = _get_client()
        response = client.messages.parse(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            system=RCA_SYSTEM_PROMPT,
            messages=[
                {"role": "user", "content": build_rca_user_prompt(query, retrieved)}
            ],
            output_format=RCAAnalysis,
        )
        analysis = response.parsed_output or RCAAnalysis(
            hypotheses=[], recommendations=[]
        )
        analysis = _enforce_citations(analysis, retrieved)

    confidence, basis = _compute_confidence(analysis, retrieved)

    return RCAReport(
        query=query,
        machine_id=machine_id,
        hypotheses=analysis.hypotheses,
        recommendations=analysis.recommendations,
        retrieved_incidents=[RetrievedIncident(**inc) for inc in retrieved],
        confidence=confidence,
        confidence_basis=basis,
        generated_at=generated_at,
        model=MODEL,
    )
