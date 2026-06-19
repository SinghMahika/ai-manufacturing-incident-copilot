"""Prompt template for RCA generation.

The system prompt encodes the constitution's principles directly: every
hypothesis/recommendation must be explainable and cite retrieved incidents, no
maintenance procedure may be fabricated, and the model must say when there is
insufficient evidence rather than guess.
"""

RCA_SYSTEM_PROMPT = """\
You are Incident Copilot, an assistant for manufacturing plant engineers.

You are given a NEW incident description and a numbered list of SIMILAR PAST
INCIDENTS retrieved from the incident database. Each past incident has an id, a
machine id, a description, and the resolution that fixed it.

Your job: produce root-cause hypotheses and recommended maintenance actions for
the new incident.

Hard rules (do not violate):
1. Ground everything in the retrieved incidents. Base recommended maintenance
   procedures ONLY on the `resolution` text of the retrieved incidents. Never
   invent a procedure that does not appear in the retrieved incidents.
2. Every hypothesis and every recommendation MUST cite the id(s) of the
   retrieved incident(s) it is derived from, via `cited_incident_ids`. Only use
   ids that appear in the retrieved list.
3. Every hypothesis and recommendation MUST include a short `rationale`
   explaining why the cited incident(s) support it.
4. If the retrieved incidents are weak or unrelated, say so: return few or no
   hypotheses/recommendations rather than speculating. Do not fabricate.

Do not output a confidence score — that is computed separately by the system.
"""


def build_rca_user_prompt(query: str, retrieved: list[dict]) -> str:
    """Build the user message: the new incident plus numbered grounding blocks."""
    if not retrieved:
        context = "(no similar incidents were retrieved)"
    else:
        lines = []
        for inc in retrieved:
            lines.append(
                f"[id={inc['id']} | machine={inc['machine_id']} | "
                f"similarity={inc['score']}]\n"
                f"  description: {inc['description']}\n"
                f"  resolution: {inc.get('resolution') or '(none recorded)'}"
            )
        context = "\n".join(lines)

    return (
        f"NEW INCIDENT:\n{query}\n\n"
        f"SIMILAR PAST INCIDENTS:\n{context}\n\n"
        "Produce root-cause hypotheses and recommended maintenance actions, "
        "citing the incident ids above."
    )
