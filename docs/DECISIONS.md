# Bybe — Architecture and Decision Register

**Project:** Bybe  
**Primary reference:** Bybe Research Paper, Draft v0.7  
**Status:** Living development document

## 1. Purpose

This document tracks Bybe's architectural requirements, development decisions, proposed revisions, and unresolved questions.

AI coding agents must not treat proposed features as approved requirements.

### Classifications

- **Research requirement:** A requirement attributed to the research paper.
- **Working decision:** A direction selected for current development.
- **Working design direction:** A selected design approach subject to later refinement.

Classification describes the kind or source of an entry. Record approval separately in its decision status.

### Decision statuses

- **Proposed:** Discussed but not formally approved.
- **Accepted:** Approved by the project owner or established by a verified approved governing specification; record the approval source.
- **Rejected:** Considered and declined.
- **Deferred:** Postponed for later consideration.
- **Superseded:** Replaced by another recorded decision.

For existing entries without an explicit approval record, use `Not recorded` as a placeholder. It identifies missing approval history, not a new lifecycle state. Preserve the existing requirement or working direction and verify its governing source before implementation.

The existing entries below retain their previous classifications. Their approval history has not been explicitly recorded; this metadata migration does not itself establish approval.

### Implementation statuses

- **Not Started:** Implementation has not begun.
- **In Progress:** Implementation has started.
- **Implemented:** Required behavior has been verified.
- **Blocked:** Implementation cannot proceed until a dependency or decision is resolved.

Track implementation separately from classification and decision status. Record an implementation status only after inspecting the relevant work; approval alone does not establish implementation.

---

## 2. Established Requirements

### DEC-001 — Technology Stack
**Classification:** Research requirement

**Decision status:** Not recorded

- Backend: Python and Flask
- Database: MySQL
- ORM: Flask-SQLAlchemy
- AI: Google Gemini
- Frontend: HTML, CSS, JavaScript
- PDF extraction: pymupdf
- Flowcharts: Mermaid.js

Do not replace these technologies without explicit approval.

### DEC-002 — Learning Modes
**Classification:** Research requirement

**Decision status:** Not recorded

Bybe supports five learning modes:

1. Feynman Essay
2. Socratic Back-and-Forth
3. Lino's Mind Trace
4. Analogy Craft
5. Jargon Flashcards

### DEC-003 — PDF Import Restrictions
**Classification:** Research requirement

**Decision status:** Not recorded

The original paper specifies:

- Maximum file size: 5 MB
- Maximum pages: 100
- Extracted text: 100–10,000 words
- English-language PDFs

### DEC-004 - PDF Parsing

**Classification:** Research requirement

**Decision status:** Not recorded

The user uploaded pdf goes through a parser file in this project that turns the PDF into a structured JSON file. An AI (Gemini) then checks if the context of the whole PDF (turned to json for efficiency) is within the bounds or relevant to CS or IT. If Gemini is not available it goes through a local heuristic evaluator by comparing segments to a large dictionary of words and jargon related to CS or IT. Modules who pass this are deemed approved and rejected otherwise.

Approved modules are then run through the AI again to be segmented into topics within the PDF.

The final converted User-uploaded PDF to Bybe Module is then shown to the user for confirmation, and is able to be edited (editable content, title, etc.), the final Bybe Module includes the title of the module, overview / description of the module, concept count, and the actual concepts found within the module.

### DEC-005 — Submission Validation
**Classification:** Research requirement

**Decision status:** Not recorded

Tier 1 uses deterministic local validation:

- Minimum explanation length
- Profanity filtering
- Segment-based copy-paste similarity detection

For Feynman Essay, the minimum is 25 words.

Tier 2 uses an AI (Gemini) to check whether the explanation or answer of the user correctly answers the current question.

### DEC-006 — AI Evaluation and Fallback
**Classification:** Research requirement

**Decision status:** Not recorded

Google Gemini performs semantic evaluation and generates feedback.

When the AI service is unavailable, Bybe uses a local heuristic evaluator.

### DEC-007 — Active Pool
**Classification:** Research requirement

**Decision status:** Not recorded

The Active Pool consists of a concept cap of 15.

A module must be successfully taught at least once before entering the Active Pool.

### DEC-008 — Non-Punitive Progression
**Classification:** Research requirement

**Decision status:** Not recorded

Bybe includes XP, currency, streaks, pet evolution, spaced repetition, and a daily soft-capped XP bonus.

Students must never be prevented from continuing to study simply because their daily bonus has ended.

---

## 3. Working Development Decisions

### DEC-009 — Incremental Implementation
**Classification:** Working decision

**Decision status:** Not recorded

Build the application in small, testable milestones.

Begin with Flask, database persistence, study-material import, and Feynman Essay before expanding to other learning modes.

### DEC-010 — Shared AI Development Instructions
**Classification:** Working decision

**Decision status:** Not recorded

- `AGENTS.md` provides shared instructions for coding agents.
- `CLAUDE.md` imports `AGENTS.md`.
- `docs/PROJECT_CONTEXT.md` describes the application.
- `docs/DECISIONS.md` records decisions and unresolved changes.
- `docs/ROADMAP.md` tracks implementation progress.

Git is the version-control system, and GitHub hosts the remote repository.

### DEC-011 — Mascot Animation
**Classification:** Working design direction

**Decision status:** Not recorded

Use SVG for Lino's initial animations.

Rive remains under consideration and is not an approved replacement.

### DEC-012 — Application Structure
**Classification:** Working decision

**Decision status:** Accepted

**Approval source:** Project owner, explicit `APPROVE: DEC-012`, 2026-11-16.

**Implementation status:** Implemented — verified 2026-11-16 (`pytest` passes; `flask --app bybe routes` lists `/health`; `GET /health` returns 200).

**Context:** The single-file `app.py` from Phase 0 does not scale to Bybe's planned routes, models, and services.

**Decision:**

- Application code lives in the `bybe/` package.
- `bybe/__init__.py` defines the application factory `create_app()`.
- Related routes are grouped into Flask blueprints under `bybe/routes/` and registered in `create_app()`.
- JSON API routes use the `/api/` prefix.
- Service modules (e.g., `ModuleImporter`) are added when first needed, not in advance.
- Tests obtain the app through `create_app()` via shared fixtures in `tests/conftest.py`.

**Rationale:** Flask's officially recommended pattern; lets tests build isolated app instances with test settings; keeps code organized by topic.

**Alternatives considered:** Keep a single `app.py` (does not scale); full layered architecture up front (speculative, adds empty structure).

**Consequences:** The server starts with `flask --app bybe run`. Names of future services and models should be checked against the research paper's documented architecture when available.

### DEC-013 — Configuration and Secrets
**Classification:** Working decision

**Decision status:** Accepted

**Approval source:** Project owner, explicit `APPROVE: DEC-013`, 2026-11-16.

**Implementation status:** Implemented — verified 2026-11-18 (commit `af3a8d4`; `pytest` 3 passed; `flask run` with no CLI options loads `.flaskenv` and `.env`, starts in debug mode on port 5001, and `GET /health` returns 200; `.env` is ignored and has never been committed).

**Context:** Bybe needs private values (Flask `SECRET_KEY` now; MySQL credentials and the Gemini API key later). Project rules forbid hardcoding or committing credentials.

**Decision:**

- Load settings from environment variables using `python-dotenv` (adds a dependency; replaces no DEC-001 technology).
- `.env` holds real, private, machine-specific values and is ignored by Git.
- `.env.example` is committed and lists every required setting with placeholder values.
- `.flaskenv` is committed and holds only non-secret, shared Flask CLI settings (e.g., `FLASK_APP`).
- `bybe/config.py` defines a shared `Config` base class plus `DevelopmentConfig` and `TestingConfig`; `create_app()` accepts the config class to use.
- Tests use `TestingConfig` and must not depend on a developer's `.env`.

**Rationale:** Keeps secrets out of source control; documents required settings for teammates and coding agents; lets tests run with isolated settings through the application factory (DEC-012).

**Alternatives considered:** Hardcoded values in code (forbidden); manually set operating-system environment variables (tedious and inconsistent across machines).

**Consequences:** Each developer creates their own `.env` from `.env.example`. Changes to `.env` or `.flaskenv` require restarting the Flask server.

### DEC-014 — MySQL Driver and Database Account
**Classification:** Working decision

**Decision status:** Accepted

**Approval source:** Project owner, explicit `APPROVE: DEC-014 and DEC-016`, 2026-11-18.

**Implementation status:** Implemented — verified 2026-11-18 (step 1.3, not yet committed at verification). `bybe_dev` and `bybe_test` created with `utf8mb4`; `bybe_user@localhost` has privileges on those two databases only; Flask connects through `mysql+pymysql` and `flask shell` returns `('bybe_dev', 'bybe_user@localhost', 'utf8mb4')`; `PyMySQL`, `cryptography`, `Flask-SQLAlchemy`, and `SQLAlchemy` are pinned; no real credentials are tracked by Git.

**Context:** Flask-SQLAlchemy (DEC-001) requires a database driver to connect to MySQL. The development machine runs MySQL Server 8.0 on Windows with Python 3.14.

**Decision:**

- Use PyMySQL as the MySQL driver (connection URL scheme `mysql+pymysql://`).
- Install `cryptography` alongside PyMySQL to support MySQL 8's default `caching_sha2_password` authentication.
- Use the `utf8mb4` character set for databases and connections.
- The application connects through a dedicated MySQL account (e.g., `bybe_user`) with privileges limited to Bybe's databases, never as `root`.
- The connection URL, including credentials, is stored in `.env` as `DATABASE_URL` (DEC-013).

**Rationale:** PyMySQL is pure Python and installs reliably on Windows and new Python versions; `utf8mb4` stores the full Unicode range; a least-privilege account limits damage if credentials leak.

**Alternatives considered:** `mysqlclient` (fastest, but C-based and harder to install on Windows/new Python versions); `mysql-connector-python` (official Oracle driver, historically less smooth with SQLAlchemy); connecting as `root` (excessive privileges).

**Consequences:** Adds `PyMySQL` and `cryptography` dependencies (no DEC-001 technology replaced). Each developer creates the database and account locally. Special characters in the database password must be URL-encoded in `DATABASE_URL`.

### DEC-015 — Database Migrations
**Classification:** Working decision

**Decision status:** Accepted

**Approval source:** Project owner, explicit `APPROVE: DEC-015`, 2026-11-18.

**Implementation status:** Implemented — verified 2026-11-18 (step 1.4, not yet committed at verification). `Flask-Migrate==4.1.0` and `alembic==1.20.1` pinned; `migrate.init_app(app, db)` registered in `create_app()`; `migrations/` initialized with `flask db init` (`versions/` kept in Git via `.gitkeep`); `flask db current` connects to MySQL (`MySQLImpl`) and reports no revisions; `flask db` commands available; `pytest` 6 passed; migration files contain no credentials (the URL is read from the app at runtime). No migration scripts exist yet — the first is planned with the `StudyModule` model.

**Context:** Bybe's database schema will change throughout development (e.g., `StudyModule` in Phase 1, concepts in Phase 3, ownership and progression in Phase 5). Every developer database must reach the same schema without losing existing data.

**Decision:**

- Use Flask-Migrate (built on Alembic, SQLAlchemy's migration tool) to manage schema changes.
- Migration scripts live in `migrations/` and are committed to Git.
- Schema changes to MySQL databases are made only through migrations (`flask db migrate`, review the generated script, `flask db upgrade`), not by editing tables manually.
- Generated migration scripts are reviewed before being applied, because automatic change detection can miss or misinterpret some changes (e.g., renames).

**Rationale:** Versioned, repeatable schema changes that preserve data and keep every copy of the database consistent across developers and coding agents.

**Alternatives considered:** `db.create_all()` (cannot alter existing tables; recreating tables destroys data); manual SQL changes in MySQL Workbench (not repeatable or tracked).

**Consequences:** Adds `Flask-Migrate` and `Alembic` dependencies; extends DEC-001 (adds a tool; replaces no technology). Developers run `flask db upgrade` after pulling changes that include new migrations. Automated tests may create tables directly from the models on the throwaway SQLite test database (DEC-016); migrations govern the MySQL databases.

### DEC-016 — Test Database Strategy
**Classification:** Working decision

**Decision status:** Accepted

**Approval source:** Project owner, explicit `APPROVE: DEC-014 and DEC-016`, 2026-11-18.

**Implementation status:** Implemented — verified 2026-11-18 (step 1.5, not yet committed at verification). `TestingConfig` uses in-memory SQLite; the `app` fixture creates and drops tables per test. The `mysql` marker is registered in `pytest.ini`; the `mysql_app` fixture reads `TEST_DATABASE_URL` (environment first, then `.env`), skips when it is unset, and refuses any database whose name does not end in `_test`. Verified: `pytest` 9 passed (`-m "not mysql"`: 8 passed; `-m mysql`: 1 passed against `bybe_test`); `bybe_test` contains no tables after the run; a `bybe_dev` URL is rejected by the guard before connecting. The skip path was verified at the URL-lookup level (returns `None` when unset), not by running the full suite without the variable.

**Context:** Once Flask-SQLAlchemy is configured, every app instance, including test apps, requires a database. Tests must never touch development data and should run on any machine, including coding-agent environments without MySQL.

**Decision:**

- `TestingConfig` uses an in-memory SQLite database by default; each test app starts with an empty database.
- Tests that depend on MySQL-specific behavior are marked `mysql` and run against a dedicated MySQL test database configured through `TEST_DATABASE_URL`.
- Tests marked `mysql` are skipped automatically when `TEST_DATABASE_URL` is not set.
- SQLite is used for tests only. The application database remains MySQL (DEC-001).

**Rationale:** Fast, isolated tests with no setup for most of the suite, while still verifying MySQL-specific behavior (e.g., column types and text-length limits) where it matters.

**Alternatives considered:** SQLite only (simplest, but misses MySQL-specific bugs); MySQL only (accurate, but slower and requires MySQL configuration for every test run and agent).

**Consequences:** Code should avoid database-specific features unless covered by `mysql`-marked tests. Developers who want full coverage create a separate MySQL test database and set `TEST_DATABASE_URL`.

### DEC-017 — Initial StudyModule Model
**Classification:** Working decision

**Decision status:** Accepted

**Approval source:** Project owner, explicit `APPROVE: DEC-017`, 2026-11-18. Concept table name `Concept` chosen by the project owner in the same message.

**Implementation status:** Implemented — 2026-11-18: Phase 1 endpoints implemented (step 1.6). `bybe/routes/modules.py` provides `POST /api/modules` (201 / 400), `GET /api/modules/<id>` (200 / 404), and `GET /api/modules` (200); verified by 8 route tests (`pytest`: 17 passed) and a manual create/retrieve against `bybe_dev`. Earlier, 2026-11-18: model implemented (step 1.5). `StudyModule` in `bybe/models.py` with the six Phase 1 fields; first migration `538e37856dec` ("Create study_module table") reviewed and applied to `bybe_dev` (`flask db current`: `538e37856dec (head)`; MySQL columns `title varchar(200) NOT NULL`, `description text NULL`, `content mediumtext NOT NULL`, `created_at`/`updated_at datetime NOT NULL`). Tests verify save/load, required title, and 100,000-character content on MySQL. The Phase 3 `Concept` table and the deferred fields remain future work, as stated below.

**Context:** Phase 1 requires an initial `StudyModule` model with creation and retrieval. DEC-004 defines a final module as a title, overview/description, concept count, and concepts; DEC-007 caps the Active Pool by concepts; modules are private (PROJECT_CONTEXT). Concept segmentation (Phase 3), import (Phase 2), and user accounts (Phase 5) do not exist yet.

**Decision:**

- Phase 1 `StudyModule` fields:
  - `id` — integer primary key.
  - `title` — string, maximum 200 characters, required.
  - `description` — long text, optional (the DEC-004 "overview").
  - `content` — long text, required; stored as `MEDIUMTEXT` on MySQL.
  - `created_at`, `updated_at` — UTC timestamps, set automatically.
- Phase 1 endpoints (JSON, per DEC-012):
  - `POST /api/modules` — create; `201 Created` with the module, or `400` when `title` or `content` is missing.
  - `GET /api/modules/<id>` — retrieve; `200`, or `404` when not found.
  - `GET /api/modules` — list; `200`.
- Target design for concepts: a separate `Concept` table with a one-to-many relationship from `StudyModule`, added by migration in Phase 3. Concept count is derived by counting concepts, never stored.
- Deferred: owner/`user_id` (Phase 5), source type (Phase 2), first-teach status (Phase 5), word-count validation (Phase 2).

**Rationale:** Implements only what Phase 1 requires while keeping the Phase 3 concept design compatible; migrations (DEC-015) make later additions routine. `MEDIUMTEXT` is required because MySQL `TEXT` (~64 KB) can truncate or reject long modules.

**Alternatives considered:** Concepts stored as a JSON list in `StudyModule` (poor fit for per-concept progress and the concept-capped Active Pool); a `Concept` table in Phase 1 (speculative before segmentation exists).

**Consequences:**

- Phase 1 endpoints have no authentication or ownership checks; they are for local development only and must not be deployed before Phase 5 adds ownership.
- Content length is verified on MySQL by a `mysql`-marked test (DEC-016).
- Open item: the research paper's naming for the concept entity (`Concept` vs. `StudyTopic`; DEC-004 uses both "topics" and "concepts") has not been verified. Confirm before Phase 3 and record any conflict.
- Open item: the extracted-text word limit (8,000 vs. 10,000 words) remains unresolved and must be settled before Phase 2 validation.

---

## 4. Proposed Architectural Changes

## 5. Unresolved Decisions

---

## 6. Instructions for Coding Agents

Before implementing a feature:

1. Check its classification, decision status, approval source, and any recorded implementation status in this document.
2. Do not implement proposed features as established requirements.
3. Report contradictions between documents.
4. Request a decision before making substantial architectural changes.
5. Update this register only after a decision has been explicitly confirmed.

A proposal appearing in this file does not constitute approval.
