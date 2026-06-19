"""Tests for the RCA service, with the Anthropic client mocked.

Runs under both `pytest` and `python -m unittest` (stdlib only). The Claude
call is replaced with a fake so no API key or network is needed; the SQLite
backend is an in-memory database seeded per test.
"""

import sqlite3
import unittest
from unittest import mock

from app.db.init_db import SCHEMA_PATH
from app.models.rca import Hypothesis, RCAAnalysis, Recommendation
from app.services import rca

SAMPLE_INCIDENTS = [
    (1, "M101", "Temperature spikes every 15 minutes", "Replaced faulty sensor"),
    (2, "M102", "Unexpected motor vibration", "Bearing replacement"),
]


def make_conn() -> sqlite3.Connection:
    """In-memory DB with schema applied and a couple of incidents loaded."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA_PATH.read_text())
    conn.executemany(
        "INSERT INTO incidents (id, machine_id, description, resolution) "
        "VALUES (?, ?, ?, ?)",
        SAMPLE_INCIDENTS,
    )
    conn.commit()
    return conn


def fake_client_returning(analysis: RCAAnalysis):
    """Build a stand-in Anthropic client whose messages.parse() returns `analysis`."""
    client = mock.Mock()
    client.messages.parse.return_value = mock.Mock(parsed_output=analysis)
    return client


class RCAServiceTest(unittest.TestCase):
    def test_grounded_rca_enforces_citations_and_scores(self):
        conn = make_conn()
        # The model cites a real incident (2) and a fabricated one (999).
        analysis = RCAAnalysis(
            hypotheses=[
                Hypothesis(
                    statement="Worn motor bearing",
                    cited_incident_ids=[2, 999],
                    rationale="Matches incident 2.",
                )
            ],
            recommendations=[
                Recommendation(
                    action="Replace the motor bearing",
                    cited_incident_ids=[2],
                    rationale="Resolution of incident 2.",
                )
            ],
        )

        with mock.patch.object(
            rca, "_get_client", return_value=fake_client_returning(analysis)
        ):
            report = rca.generate_rca(
                query="motor is vibrating badly",
                machine_id="M999",
                conn=conn,
                generated_at="2026-06-19T00:00:00Z",
            )

        # Fabricated citation 999 is dropped (traceability / no fabrication).
        self.assertEqual(report.hypotheses[0].cited_incident_ids, [2])
        # Grounded result -> positive, in-range, code-derived confidence.
        self.assertGreater(report.confidence, 0.0)
        self.assertLessEqual(report.confidence, 1.0)
        self.assertIn("Top match", report.confidence_basis)
        self.assertEqual(report.model, "claude-opus-4-8")
        self.assertEqual(report.generated_at, "2026-06-19T00:00:00Z")
        # Incident 2 (motor vibration) should be among the grounding incidents.
        self.assertIn(2, [inc.id for inc in report.retrieved_incidents])

    def test_no_retrieval_returns_zero_confidence_without_calling_claude(self):
        conn = make_conn()
        with mock.patch.object(rca, "_get_client") as get_client:
            report = rca.generate_rca(
                query="zzzz qqqq totally unrelated nonsense",
                conn=conn,
                generated_at="2026-06-19T00:00:00Z",
            )
        # No similar incident -> no Claude call, honest zero confidence.
        get_client.assert_not_called()
        self.assertEqual(report.confidence, 0.0)
        self.assertEqual(report.hypotheses, [])
        self.assertEqual(report.recommendations, [])
        self.assertEqual(report.retrieved_incidents, [])

    def test_unavailable_client_propagates(self):
        conn = make_conn()
        with mock.patch.object(
            rca, "_get_client", side_effect=rca.RCAUnavailableError("no key")
        ):
            with self.assertRaises(rca.RCAUnavailableError):
                rca.generate_rca(
                    query="motor is vibrating badly",
                    conn=conn,
                    generated_at="2026-06-19T00:00:00Z",
                )


if __name__ == "__main__":
    unittest.main()
