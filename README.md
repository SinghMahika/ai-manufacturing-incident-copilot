AI Manufacturing Incident Copilot

An AI-powered incident analysis system built using Spec-Driven Development (SDD) and Claude Code. The application helps manufacturing engineers analyze operational incidents by retrieving similar historical incidents and generating grounded root-cause hypotheses and maintenance recommendations.

Overview

Manufacturing organizations accumulate large volumes of incident reports, maintenance logs, and troubleshooting records. Finding relevant historical incidents and extracting actionable insights is often time-consuming.

This project demonstrates how AI can assist engineers by:

* Retrieving similar historical incidents
* Generating root-cause hypotheses
* Recommending maintenance actions
* Providing confidence scores
* Ensuring traceability through citation-based grounding

The project was developed using a specification-first workflow where requirements, architecture, and implementation tasks were defined before code generation.

⸻

Architecture

User Incident Description
↓
FastAPI API Layer
↓
Incident Retrieval Service
↓
SQLite Incident Database
↓
Top-K Similar Incidents
↓
Claude-Powered RCA Service
↓
Root Cause Analysis + Recommendations

⸻

Features

Incident Retrieval

* Stores historical incidents in SQLite
* Retrieves top similar incidents using TF-IDF and cosine similarity
* Returns similarity scores for explainability

Root Cause Analysis (RCA)

* Generates root-cause hypotheses
* Produces maintenance recommendations
* Uses retrieved incidents as grounding context

Explainability & Traceability

* Citation-based recommendations
* Confidence scoring
* Anti-hallucination validation
* Full incident provenance

Testing

* Mocked Anthropic client tests
* Citation validation tests
* Confidence scoring tests
* No-retrieval edge case coverage

⸻

Spec-Driven Development Workflow

This project follows a specification-first development process:

1. Constitution
    * Defines system guardrails and principles
2. Specification
    * Defines product requirements
3. Plan
    * Defines architecture and implementation approach
4. Tasks
    * Breaks requirements into executable development tasks
5. Claude Code
    * Generates implementation from structured specifications

⸻

Tech Stack

* Python
* FastAPI
* SQLite
* Claude Code
* Anthropic API
* TF-IDF Retrieval
* scikit-learn
* Pydantic
* Pytest / unittest

⸻

Project Structure

incident-copilot/
├── app/
│   ├── agents/
│   ├── api/
│   ├── db/
│   ├── models/
│   ├── services/
│   └── main.py
│
├── data/
├── specs/
│   ├── constitution.md
│   ├── spec.md
│   ├── plan.md
│   └── tasks.md
│
├── tests/
├── README.md
└── requirements.txt

⸻

Running the Project

Install dependencies:

pip install -r requirements.txt

Set Anthropic API key:

export ANTHROPIC_API_KEY="your-api-key"

Run FastAPI:

python -m uvicorn app.main:app --reload

Open:

http://127.0.0.1:8000/docs

⸻

Key Learnings

* Specification quality significantly impacts AI-generated implementations.
* AI-assisted development works best when requirements, constraints, and acceptance criteria are explicitly defined.
* Retrieval-based grounding improves reliability and reduces hallucinations.
* Confidence scoring and citation validation increase trust in AI-generated recommendations.

⸻

Future Enhancements

* Semantic retrieval using sentence-transformers
* ChromaDB / Vector Database integration
* Multi-agent RCA workflows
* PostgreSQL support
* Manufacturing knowledge graph integration
* Real-time incident monitoring