-- Incident Copilot — minimal SQLite schema
--
-- Scope (Task 1 only):
--   * Store historical incidents
--   * Support similarity search (link each row to its vector in ChromaDB)
--   * Support traceability (stable id + machine + timestamp)

CREATE TABLE IF NOT EXISTS incidents (
    -- Stable primary key: the canonical incident identifier used for traceability.
    id            INTEGER PRIMARY KEY AUTOINCREMENT,

    -- Which machine the incident occurred on (traceability).
    machine_id    TEXT    NOT NULL,

    -- Free-text incident description. This is the text that gets embedded
    -- for similarity search.
    description   TEXT    NOT NULL,

    -- Known resolution / corrective action, if any.
    resolution    TEXT,

    -- Foreign reference to the vector stored in ChromaDB for this incident.
    -- Lets a similarity-search hit in the vector store map back to the
    -- canonical relational record (and vice versa).
    embedding_id  TEXT    UNIQUE,

    -- When the record was created (traceability / auditing).
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- Fast lookup of all incidents for a given machine.
CREATE INDEX IF NOT EXISTS idx_incidents_machine_id ON incidents (machine_id);

-- Fast resolution of a similarity-search hit back to its incident row.
CREATE INDEX IF NOT EXISTS idx_incidents_embedding_id ON incidents (embedding_id);
