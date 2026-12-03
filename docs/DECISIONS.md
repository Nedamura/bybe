# Bybe — Architecture and Decision Register

**Project:** Bybe  
**Reference material:** Bybe Research Paper, Draft v0.7 (not binding; see DEC-019)  
**Status:** Living development document

## 1. Purpose

This document tracks Bybe's architectural requirements, development decisions, proposed revisions, and unresolved questions.

AI coding agents must not treat proposed features as approved requirements.

### Classifications

- **From research paper:** An idea or requirement taken from the research paper. Not binding until the project owner accepts it (DEC-019).
- **Working decision:** A direction selected for current development.
- **Working design direction:** A selected design approach subject to later refinement.

Classification describes the kind or source of an entry. Record approval separately in its decision status.

### Decision statuses

- **Proposed:** Discussed but not formally approved.
- **Accepted:** Explicitly approved by the project owner; record the approval source.
- **Rejected:** Considered and declined.
- **Deferred:** Postponed for later consideration.
- **Superseded:** Replaced by another recorded decision.

For existing entries without an explicit approval record, use `Not recorded` as a placeholder. It identifies missing approval history, not a new lifecycle state. Preserve the existing requirement or working direction and confirm it with the project owner before implementation.

The existing entries below retain their previous classifications. Their approval history has not been explicitly recorded; this metadata migration does not itself establish approval.

### Implementation statuses

- **Not Started:** Implementation has not begun.
- **In Progress:** Implementation has started.
- **Implemented:** Required behavior has been verified.
- **Blocked:** Implementation cannot proceed until a dependency or decision is resolved.

Track implementation separately from classification and decision status. Record an implementation status only after inspecting the relevant work; approval alone does not establish implementation.

---

## 2. Requirements Drawn from the Research Paper

These entries were taken from the research paper or recorded early in the project. Under DEC-019 they are not binding: each must be confirmed by the project owner before implementation, and may be changed on its merits.

### DEC-001 — Technology Stack
**Classification:** From research paper

**Decision status:** Not recorded

- Backend: Python and Flask
- Database: MySQL
- ORM: Flask-SQLAlchemy
- AI: Google Gemini
- Frontend: HTML, CSS, JavaScript *(amended by DEC-032, Accepted 2026-11-30: frontend scripts are written in TypeScript and compiled to JavaScript with `tsc`, no framework)*
- PDF extraction: pymupdf
- Flowcharts: Mermaid.js

Do not replace these technologies without explicit approval.

### DEC-002 — Learning Modes
**Classification:** From research paper

**Decision status:** Accepted, as refined by DEC-027 and DEC-031

**Approval source:** Project owner, explicit `APPROVE DEC-031 and DEC-027`, 2026-11-29. DEC-027 says that accepting it confirms this set with its refinements.

The research paper's five learning modes were Feynman Essay, Socratic Back-and-Forth, Lino's Mind Trace, Analogy Craft, and Jargon Flashcards. Bybe's five lesson types, as accepted:

1. **Teach Lino:** the Feynman Essay and Socratic Back-and-Forth merged (DEC-031).
2. **Knowledge Check:** new. Once per session, before seatwork, the student asks Lino one question (DEC-031).
3. **Lino's Mind Trace**, broadened to "Lino tries it" (DEC-027; the name is still open).
4. **Analogy Craft**, with a clarification step used only when Lino needs it (DEC-027).
5. **Jargon Buster**, renamed from Jargon Flashcards (DEC-027).

### DEC-003 — PDF Import Restrictions
**Classification:** From research paper

**Decision status:** Not recorded

Research paper Draft v0.7 (Scope section, Operation 4, and Table 3.1) specifies:

- Maximum file size: 5 MB
- Maximum pages: 20
- Extracted text: 100–8,000 words
- Text-based, English-language PDFs

Current project direction:

- Maximum file size: 5 MB
- Maximum pages: 100 — accepted in DEC-020.
- Extracted text: 100–10,000 words — the 10,000-word maximum is accepted in DEC-018; the 100-word minimum is not yet confirmed.
- Text-based, English-language PDFs

Differences from the paper are listed under "Paper Revisions Needed".

### DEC-004 - PDF Parsing

**Classification:** Working design direction — a project-group addition; research paper Draft v0.7 does not describe the JSON conversion or AI concept segmentation.

**Decision status:** Not recorded

The user uploaded pdf goes through a parser file in this project that turns the PDF into a structured JSON file. An AI (Gemini) then checks if the context of the whole PDF (turned to json for efficiency) is within the bounds or relevant to CS or IT. If Gemini is not available it goes through a local heuristic evaluator by comparing segments to a large dictionary of words and jargon related to CS or IT. Modules who pass this are deemed approved and rejected otherwise.

Approved modules are then run through the AI again to be segmented into topics within the PDF.

The final converted User-uploaded PDF to Bybe Module is then shown to the user for confirmation, and is able to be edited (editable content, title, etc.), the final Bybe Module includes the title of the module, overview / description of the module, concept count, and the actual concepts found within the module.

**Implemented design (DEC-021, Accepted 2026-11-22):** DEC-021 accepts and specifies the domain check, concept segmentation, and confirmation step described here. Differences from the text above: concept content is the exact source text (no AI-written content); the module description is optional and written by the student, not generated; students may rename and delete but not rewrite concept text.

### DEC-005 — Submission Validation
**Classification:** From research paper

**Decision status:** Superseded by DEC-028 (Accepted 2026-11-25, project owner's `APPROVE: dec 26 and dec 28`). The text below is kept as the research paper's original requirement.

Tier 1 uses deterministic local validation:

- Minimum explanation length
- Profanity filtering
- Segment-based copy-paste similarity detection

For Feynman Essay, the minimum is 25 words.

Tier 2 uses an AI (Gemini) to check whether the explanation or answer of the user correctly answers the current question.

**Replaced by DEC-028 (Accepted 2026-11-25):** Tier 1 of 25–600 words, a profanity list, and a 3-word-phrase copy check (0.40); Tier 2 as "on topic and in English", judged in Lino's listening request.

### DEC-006 — AI Evaluation and Fallback
**Classification:** From research paper

**Decision status:** Superseded by DEC-026 and DEC-028 (both Accepted 2026-11-25, project owner's `APPROVE: dec 26 and dec 28`). The text below is kept as the research paper's original requirement.

Google Gemini performs semantic evaluation and generates feedback.

When the AI service is unavailable, Bybe uses a local heuristic evaluator.

**Replaced by DEC-026 (Accepted 2026-11-25):** per-submission scoring becomes Lino listening after each lesson and grading Lino's seatwork at the end of each session.

**Replaced by DEC-028 (Accepted 2026-11-25):** for Phase 4 lessons, no local heuristic evaluator: lessons are unavailable while Gemini is unavailable, and finished work is never lost. Importing keeps its offline fallbacks (DEC-021).

### DEC-007 — Active Pool
**Classification:** From research paper

**Decision status:** Superseded by DEC-025 and DEC-029 (both Accepted 2026-11-28; Project owner, explicit `APPROVE dec 025 and dec 029`, 2026-11-28). The text below is kept as the research paper's original requirement and the earlier direction.

The Active Pool consists of a concept cap of 15.

A module must be successfully taught at least once before entering the Active Pool.

**Direction update (DEC-021, Accepted 2026-11-22):** the Active Pool is the spaced-repetition review list and holds up to 15 **individually chosen concepts** rather than whole modules. A student may take a first lesson on any concept at any time; a concept must be taught once before it can enter the pool; students swap concepts in and out. Details are finalized in Phase 5.

**Replaced by DEC-025 and DEC-029 (Accepted 2026-11-28):** a module-based Active Pool of up to 3 modules and a session builder that introduces new concepts in module order; the first-teach rule and the concept-based pool of 15 are dropped.

### DEC-008 — Non-Punitive Progression
**Classification:** From research paper

**Decision status:** Accepted, refined by DEC-029 item 1 (Project owner, explicit `APPROVE dec 025 and dec 029`, 2026-11-28). The principle below is confirmed and written out as eight non-punitive design principles for every phase; the daily soft-capped bonus is replaced by double XP for the first session of each day (DEC-029 item 3).

Bybe includes XP, currency, streaks, pet evolution, spaced repetition, and a daily soft-capped XP bonus.

Students must never be prevented from continuing to study simply because their daily bonus has ended.

**Refined by DEC-029 (Accepted 2026-11-28):** see DEC-029 item 1 for the principles and the checklist every new feature must pass.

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

**Consequences:** The server starts with `flask --app bybe run`. The research paper's class names (for example, `ModuleImporter` and `DomainClassifier`) may be reused where they fit, but are not required (DEC-019).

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

**Implementation status:** Implemented — 2026-11-18: Phase 1 endpoints implemented (step 1.6). `bybe/routes/modules.py` provides `POST /api/modules` (201 / 400), `GET /api/modules/<id>` (200 / 404), and `GET /api/modules` (200); verified by 8 route tests (`pytest`: 17 passed) and a manual create/retrieve against `bybe_dev`. Earlier, 2026-11-18: model implemented (step 1.5). `StudyModule` in `bybe/models.py` with the six Phase 1 fields; first migration `538e37856dec` ("Create study_module table") reviewed and applied to `bybe_dev` (`flask db current`: `538e37856dec (head)`; MySQL columns `title varchar(200) NOT NULL`, `description text NULL`, `content mediumtext NOT NULL`, `created_at`/`updated_at datetime NOT NULL`). Tests verify save/load, required title, and 100,000-character content on MySQL. The deferred fields remain future work, as stated below. The Phase 3 `Concept` table was added on 2026-11-23 under DEC-021 (step 3.4, migration `f0276b1ccf34`). The concept count is derived by a query, as this decision requires.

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
- Resolved 2026-11-18: concept entity naming. Research paper Draft v0.7 uses neither `Concept` nor `StudyTopic` as an entity name; the project owner's choice, `Concept`, stands.
- Resolved 2026-11-18: the extracted-text word limit is 10,000 words (DEC-018).

### DEC-018 — Extracted-Text Word Limit
**Classification:** Working decision

**Decision status:** Accepted

**Approval source:** Project owner, explicit `APPROVE: word limit 10,000 — paper Draft v0.7 says so`, 2026-11-18. Correction, same day: the copy of research paper Draft v0.7 in the project owner's files states 100 to 8,000 words, not 10,000. Under DEC-019 (also approved 2026-11-18) the paper is reference material, so the project owner's 10,000-word decision stands as a deliberate change from the paper.

**Implementation status:** Implemented — 2026-11-22: `MODULE_MAX_WORDS = 10_000` in `bybe/config.py`, enforced by `validate_word_count` in `bybe/importing/text_validator.py` for both PDFs and pasted text; verified by tests (`TOO_MANY_WORDS`).

**Context:** An earlier version of this document contained PROP-001, which stated the paper's limit as 8,000 words and proposed raising it to 10,000 pending approval and a paper revision. PROP-001 was later removed and DEC-003, `PROJECT_CONTEXT.md`, and `ROADMAP.md` were changed to 10,000 without a recorded approval. DEC-017 listed the conflict as an open item.

**Decision:** The maximum length of extracted study-material text is **10,000 words**.

**Scope:** This entry covers the maximum only. The 100-word minimum and the other DEC-003 restrictions (5 MB, page limit, English-language PDFs) are not changed by this entry.

**Rationale:** The project owner's chosen limit, consistent with the existing project documentation. It allows longer study materials than the paper's 8,000 words.

**Consequences:**

- Phase 2 implements the 10,000-word maximum.
- The research paper's 8,000-word limit is listed under "Paper Revisions Needed".
- How words are counted (for example, splitting on whitespace) is not yet defined and should be settled in the Phase 2 design.

### DEC-019 — Role of the Research Paper
**Classification:** Working decision

**Decision status:** Accepted

**Approval source:** Project owner, explicit `APPROVE: research paper is a reference, not authority — update AGENTS.md and docs`, 2026-11-18.

**Implementation status:** Implemented — 2026-11-18: `AGENTS.md`, `docs/DECISIONS.md`, `docs/ROADMAP.md`, and `docs/PROJECT_CONTEXT.md` updated to the new source-of-truth hierarchy.

**Context:** The research paper (Draft v0.7) was written for a course submission before development began, with AI assistance and without prior app-building experience. The project documentation previously ranked it as the highest source of truth, which made reasonable development choices (such as the word and page limits) appear blocked.

**Decision:**

- The research paper is reference material, not a binding specification.
- Source-of-truth order: (1) the project owner's accepted decisions in this document; (2) project documentation and roadmap; (3) the research paper; (4) existing source code as evidence of implementation.
- Development decisions are discussed on their merits: options and trade-offs are presented, a recommendation is made, and the project owner chooses. Good designs from the paper may be adopted through that process.
- A difference from the paper never blocks implementation. It is recorded under "Paper Revisions Needed".
- The paper will be revised after the application is built to match the decisions actually made.
- The classification "Research requirement" is renamed "From research paper" and describes where an idea came from, not whether it is binding.

**Alternatives considered:** Keeping the paper as the top authority and revising it before every change (slows development and locks in untested designs).

**Consequences:**

- Entries DEC-001 to DEC-008 remain `Not recorded` and must be confirmed by the project owner before implementation.
- Both coding agents (Codex and Claude Code) follow the updated hierarchy in `AGENTS.md`.

### DEC-020 — Phase 2 Import Pipeline (Extraction and Validation)
**Classification:** Working decision

**Decision status:** Accepted

**Approval source:** Project owner, explicit `APPROVE: DEC-020`, 2026-11-22, following `PROPOSE: Phase 2` and discussion on 2026-11-18 to 2026-11-22. In that discussion the project owner chose the 100-page limit and stated that no existing PDF extraction code exists and that they will write the extractor themselves.

**Implementation status:** Implemented — 2026-11-22: `bybe/importing/` (`exceptions.py`, `text_validator.py`, `pdf_extractor.py`) and `POST /api/modules/extract` built as specified; verified by 41 passing tests (23 new across word validation, the extractor, and the endpoint, including JSON 413 and "saves nothing") and a live `curl.exe` upload to the dev server. One addition beyond the original text: pasted text that is missing or blank returns error code `NO_MATERIAL`, raised as the shared base class `StudyMaterialError`.

**Context:** Phase 2 turns student-supplied material (an uploaded PDF or pasted text) into validated text. The roadmap listed the Gemini relevance check in both Phase 2 and Phase 3, while Phase 2's completion criteria require no external AI call. Saving modules before the CS/IT domain check would store unchecked material, contradicting Phase 3's rule that rejected material does not create a module.

**Decision:**

- **Scope:** Phase 2 is AI-free: file validation, local text extraction, and word-count validation. The Gemini domain check, the keyword fallback, concept segmentation, and module creation from imported material belong to Phase 3.
- **Extract-only preview endpoint:** `POST /api/modules/extract` accepts either a PDF upload (`multipart/form-data`) or pasted text. It returns a preview and **saves nothing**. Until Phase 3, modules are still saved through `POST /api/modules`.
- **Success response (200):** `source` (`"pdf"` or `"text"`), `filename`, `page_count`, `word_count`, `text` (all pages joined), and `pages` (a list of `{number, text}`). For pasted text, `page_count` is `null` and `pages` is empty.
- **Error response:** `{"error_code": "<FIXED_LABEL>", "error": "<human-readable message>"}` with `400`, or `413` for an oversized upload.
- **Code structure:** a new `bybe/importing/` package containing `exceptions.py` (`InvalidFileException`, `UnreadableDocumentException`), `text_validator.py` (word counting and limits, shared by PDF and pasted text), and `pdf_extractor.py` (`PdfExtractor`, returning an `ExtractionResult` dataclass). Routes only handle HTTP.
- **Extraction library:** pymupdf (DEC-001). The extractor is written for Bybe by the project owner; there is no existing code to integrate.
- **Limits** are configuration values in `bybe/config.py`: maximum upload 5 MB, maximum 100 pages, 100–10,000 words (maximum per DEC-018).
- **Word counting:** split the text on whitespace (`len(text.split())`).
- **Checks:** the file must start with the `%PDF-` signature; encrypted (password-protected) and corrupted files are rejected; oversized uploads are rejected through Flask's `MAX_CONTENT_LENGTH` (413) and by the extractor; the page count must not exceed the limit; the word count must be within limits.
- **Deferred:** English-language detection (no simple, reliable check; the Phase 3 domain check is expected to catch most non-English material).
- **Testing:** tests generate their PDFs in code with pymupdf (valid, too many pages, encrypted); corrupted and non-PDF inputs use plain bytes. No binary test files are committed.

**Rationale:** Keeps Phase 2 small, offline, and fully testable; avoids persisting unclassified material; keeps PDF logic testable without HTTP; and gives Phase 3 page boundaries to help with concept segmentation. The preview step fits DEC-004's user-confirmation step.

**Alternatives considered:**

- Import and save in Phase 2 (rejected: persists material before the domain check and would need rework in Phase 3).
- pypdf instead of pymupdf (permissive licence, but weaker extraction; pymupdf is the established stack).
- Returning only `text` without `pages` (simpler, but loses page boundaries).
- A 20-page limit, as in the research paper (rejected: lecture slide decks often have many pages but few words; the word limit already caps content).

**Consequences:**

- pymupdf is licensed under the AGPL. If Bybe is deployed publicly, its source code must be made available; a public repository satisfies this.
- Phase 3 composes extract → domain check → concept segmentation → save, likely in a `ModuleImporter`.
- The roadmap's Phase 2 Gemini tasks move to Phase 3.
- Open for Phase 3 design: the `Concept` table and segmentation tasks are not yet in the roadmap; the contents of a `Concept`; and segmentation behaviour when Gemini is unavailable. (Resolved by DEC-021.)

### DEC-021 — Phase 3 Domain Validation and Concept Segmentation
**Classification:** Working decision

*Amended by DEC-034 (Accepted 2026-11-30): a concept must explain something; icebreakers, discussion prompts, and similar parts are skipped; Gemini also answers per concept whether it explains something, and code moves those that don't to the skipped parts; the student can leave concepts out on the import review screen.*

**Decision status:** Accepted

**Approval source:** Project owner, explicit `APPROVE: DEC-021 and DEC-022`, 2026-11-22, following `PROPOSE: Phase 3` and a decision-by-decision discussion the same day. The project owner chose grounded concepts with labelled sections, no fixed concepts-per-module cap with a concept-level Active Pool, the offline draft, and the analyse-then-save flow, and accepted the recommendations on Gemini setup, the domain check, testing, the edit rules, rejecting off-topic material, and the save-bypass limitation. **Amended** by the project owner, explicit `APPROVE: DEC-021 amendment (line numbers, 30-concept merge, bookmark rules, 60 s timeout) and DEC-023 parts 1 and 2 (per-task models; backup model list moving on only after 503/429)`, 2026-11-23, after a real-Gemini experiment the same day (see "Amendment (2026-11-23)" below). **Amended again** by the project owner, explicit `APPROVE: DEC-021 offline draft amendment (200-word page groups that break and title at meaningful bookmarks, heading-like titles or "Pages X-Y", file name as module title for PDFs)`, 2026-11-23, after an offline-draft prototype on five real PDFs (see "Second amendment (2026-11-23)" below). **Amended a third time** by the project owner, explicit `APPROVE: DEC-021 amendment (concept content as ordered exact passages; per-passage grounding guard; option A′)`, 2026-11-23, following `PROPOSE: Refactor Bybe's concept grouping to use source references instead of concatenated text` the same day (see "Third amendment (2026-11-23)" below).

**Implementation status:** Implemented (steps 3.1, the offline keyword domain check, and 3.2, the Gemini client, verified 2026-11-22; step 3.3, the Gemini domain classifier with keyword fallback and `OFF_TOPIC` rejection, step 3.4, the `Concept` model, migration, and concepts in module retrieval, verified 2026-11-23; step 3.5a, the segmentation core with line-number marks, step 3.5b, the 60-second timeout with per-task models, step 3.5c, the Gemini segmenter with line-numbered material, step 3.5d, the offline draft, step 3.5e, the fallback segmenter with `offline_mode`, verified 2026-11-23; step 3.5 complete; step 3.6, `POST /api/modules/analyze` through `ModuleImporter`, verified 2026-11-23; step 3.7a, passages kept in source order per the third amendment, and step 3.7b, the per-passage grounding guard, verified 2026-11-23; step 3.7c, saving a module with its concepts in one transaction behind the grounding guard, verified 2026-11-23, including a live run on the development server. Phase 3 is complete.)

**Context:** Phase 3 turns extracted text (DEC-020) into a CS/IT-approved module split into concepts. The project owner requires that concepts stay strictly faithful to the student's material: Bybe uses the Feynman technique, so the student, not the AI, does the simplifying. A local experiment on 2026-11-22 (a 19-page, 776-word lecture deck, with Claude standing in for Gemini) confirmed the grounded design: naive quote matching found 0 of 20 section starts, normalised in-order matching found 19 of 20 with the one planted fake rejected, revisited topics were grouped, and the recap and references were skipped.

**Decision:**

1. **Gemini setup**
   - The `google-genai` SDK; `GEMINI_API_KEY` (in `.env`) and `GEMINI_MODEL` (a Flash model) in configuration. The model name is chosen when the key is created, not hardcoded. *(Amended 2026-11-23: each task may have its own model setting, which can list backup models; see DEC-023.)*
   - The application starts without a key; Gemini is then treated as unavailable and fallbacks run.
   - Structured JSON output is requested and always validated. A 429 response, a timeout, invalid or schema-violating JSON, or a missing key raises a single `AIServiceUnavailable` error. *(Amended 2026-11-23: after a 503 or 429, the next model in the task's list is tried first; `AIServiceUnavailable` is raised once no model can answer. See DEC-023.)*
   - *(Added 2026-11-23)* The request timeout is 60 seconds. Segmentation with `gemini-3.6-flash` took 13–24 seconds in the experiment, too close to the original 30.
   - Code lives in a new `bybe/ai/` package.
2. **Domain check** (adopted from the research paper)
   - `DomainClassifier` with `GeminiDomainClassifier` and `KeywordDomainClassifier`, wrapped by `FallbackDomainClassifier`, which uses the keyword version when Gemini is unavailable.
   - Gemini receives a delimited sample of the page text and is instructed to treat it strictly as data (prompt-injection safeguard); it returns `is_cs_it` and a short `reason`.
   - The keyword fallback uses a CS/IT term dictionary (including multi-word terms) with lenient thresholds in configuration.
   - Off-topic material is rejected with error code `OFF_TOPIC`; no override.
3. **Concept content: grounded, with labelled sections**
   - *(Amended 2026-11-23: line numbers instead of quotes.)* Gemini receives the text with every non-empty line numbered (for example `L12: ...`). It walks the text in order and returns sections. Each section has:
     - `start_line`, the number of the line where it begins
     - `first_words`, the first few words of that line, used as a cross-check
     - either a concept title or `skip` (for covers, recaps, references, and similar filler)
   - Each section ends where the next begins.
   - Code checks each section's `first_words` against its line, after normalising both. A line number off by up to 3 lines is corrected by finding the line that matches `first_words`. Sections that cannot be matched, or that are out of order, are rejected.
   - Code then cuts the original text at the line starts and groups sections by concept, so a revisited topic collects all of its sections.
   - *(Original wording, replaced:)* each section had a verbatim `starts_with` quote (6+ words), and code searched for the normalised quote in order.
   - A concept's `content` is the exact source text. There is no AI-written summary. The concept `title` is the only AI-written field and is a short label.
   - *(Amended 2026-11-23, third amendment)* Precisely, a concept's `content` is one or more exact passages of the module text, **in source order**, separated by a blank line. A revisited topic, and concepts merged to meet the concept limit, keep their passages in source order. Section positions are used only in memory while splitting; they are not stored or returned.
   - `key_terms` must be copied exactly from the concept's text; code drops any that do not appear in it.
4. **Concepts per module**
   - No fixed cap. Gemini follows the material's natural topics with size guidance (each concept explainable in one sitting). A safety limit of 30 concepts (configuration) guards against over-splitting. *(Amended 2026-11-23)* When Gemini returns more than 30 concepts, code repeatedly merges the smallest concept with its smaller neighbour until 30 remain. The merged content stays exact source text, and the student can rename the result in the preview.
   - Phase 5 direction (updates DEC-007): the Active Pool is the spaced-repetition review list of up to 15 individually chosen concepts. First lessons are open on any concept; a concept must be taught once before entering the pool; students swap concepts in and out. *(Superseded by DEC-025 and DEC-029, Accepted 2026-11-28: a module-based pool of up to 3 modules with a session builder; no first-teach rule.)*
5. **When Gemini is unavailable during segmentation: offline draft**
   - *(Amended 2026-11-23, second amendment; replaces the rule below)* **Always group into chunks of about 200 words** (`OFFLINE_DRAFT_WORDS`):
     - **Units:** pages for a PDF with more than one page; otherwise paragraphs (for example pasted text). A page or paragraph is never split. A very small last chunk (under half the target) joins the chunk before it.
     - **Breaks at bookmarks:** a new chunk starts when the current one reaches the target, or at a page with a meaningful bookmark once the current chunk holds at least half the target.
     - **Chunk titles:** a chunk that starts at a meaningful bookmark takes its name. Otherwise it takes the first heading-like line among its first three lines (at most 8 words, starting with a capital letter or digit, containing a real word). Otherwise it is titled "Page N" or "Pages X-Y".
     - **Module title:** for PDFs, the suggested module title is the file name (set in step 3.6, where the file name is known). For pasted text, it is the first heading-like line.
   - *(Original wording, replaced:)* split at the PDF's bookmarks when they are meaningful (generic names such as "Slide 1" are ignored); otherwise group pages into chunks of a few hundred words, titled from each chunk's first real line; for pasted text, group paragraphs.
   - *(Added 2026-11-23, still applies)* Bookmark rules, deciding which bookmarks are meaningful:
     - Remove a leading `Slide N:` prefix.
     - Ignore a bookmark whose name is empty after that, or longer than 10 words.
     - Merge consecutive bookmarks with the same name.
     - *(Replaced by the second amendment)* ~~Use bookmarks only if at least 3 meaningful ones remain; otherwise group pages.~~
   - Content remains exact text; key terms come from the CS/IT dictionary and must appear in the chunk. The response is marked `offline_mode: true`.
   - The interface offers to organize again (which calls `/analyze` again). User-facing wording is plain, friendly UI text with no technical or AI jargon (preferred draft: "We couldn't organize this into topics right now, so we've grouped it by pages. You can edit it below, or try again." with an "Organize again" button), finalised in Phase 7.
6. **Flow: analyse, then save**
   - `POST /api/modules/analyze` accepts a PDF upload or pasted text and runs extract → domain check (stops if off-topic) → segmentation through `ModuleImporter`. It returns a preview (`source`, `filename`, `word_count`, `text`, `suggested_title`, `domain`, `offline_mode`, `concepts` with `position`, `title`, `content`, `key_terms`, `pages`, and `skipped`) and saves nothing. `suggested_title` is a short label; the description is optional and written by the student.
   - Allowed preview edits: rename the module or concepts, write a description, delete concepts, remove key terms, organize again. Merging and reordering are deferred to Phase 7. Concept text is never rewritten.
   - `POST /api/modules` accepts an optional `concepts` list and saves the module and its concepts in one transaction. A server-side **grounding guard** rejects any concept whose content is not found in the module content, or any key term not found in its concept's content (normalised matching). *(Amended 2026-11-23, third amendment:)* the content is split at blank lines, and every non-empty passage, after normalisation, must appear in the normalised module content. Passage order and repetition are not enforced. Concept titles are required, at most 200 characters; at most 30 concepts.
   - `GET /api/modules/<id>` returns the module with its ordered concepts; `GET /api/modules` includes a derived `concept_count`.
7. **Testing:** Gemini clients are injected; tests use fake clients and never call the real API. An optional `gemini`-marked live test runs only when a key is set.

**Data model:** a new `Concept` table: `id`, `study_module_id` (foreign key to `study_module`), `position`, `title` (string, max 200), `content` (long text), `key_terms` (list), created by migration. The concept count is derived (DEC-017).

**Rationale:** Keeps every word of teaching material faithful to the student's source, which suits the Feynman approach and gives Phase 4 exact reference text for evaluation and anti-copy checks; verification by code turns grounding into an enforced rule. The fallbacks keep imports working when the Gemini free tier is rate-limited. Analyse-then-save preserves DEC-004's confirmation step.

**Alternatives considered:**

- AI-written summaries or key-term-only concepts (rejected: AI can introduce information not in the source).
- `starts_with` only, without labelled sections (rejected after discussion: end-of-document recaps and revisited topics would be misfiled).
- A cap of 10 or 15 concepts per module (rejected: forces merging and coarse concepts for large uploads).
- Blocking imports when Gemini is unavailable; saving now and segmenting later with background jobs.
- One-shot import without preview; re-checking the domain on save; a server-side import-draft table.
- Allowing "save anyway" for off-topic material.

**Consequences:**

- Known limitation: saving directly through `POST /api/modules` skips the CS/IT check. This affects only the user's own private module; revisit in Phase 5 (accounts) or Phase 8 (publishing).
- The roadmap's Phase 3 tasks are replaced with steps 3.0–3.7, including the `Concept` table and segmentation.
- A Gemini API key is needed from step 3.2. Solo development is expected to fit the free tier; many concurrent users (Phase 9 usability testing) may need billing or credits.
- Research-paper differences are listed under "Paper Revisions Needed".

**Implementation notes (domain check, steps 3.1 and 3.3):**

- **Scope of CS/IT** (project owner's ruling in chat, 2026-11-22): material about information technology in society counts as CS/IT. The example was an IT-and-society course handout ("Living in the IT Era"). The Gemini instructions say so, and a live test covers it. Material that only mentions computers in passing does not count.
- **Gemini sample** (project owner's choice in chat, 2026-11-23): Gemini receives up to 1,500 words (`DOMAIN_SAMPLE_WORDS`), taken as three 500-word pieces from the start, middle, and end. Shorter text is sent whole.
- **Prompt-injection safeguard:** the sample is placed between `<study_material>` tags, any copies of those tags inside the material are removed, and the instructions say the material is never instructions.
- **Where the rejection happens** (project owner's choice in chat, 2026-11-23): step 3.3 provides `check_domain`, which raises `OffTopicMaterialException` with code `OFF_TOPIC`. It is connected to `POST /api/modules/analyze` in step 3.6. `POST /api/modules/extract` stays a plain text preview.
- **Messages and logging:** the user sees a plain, friendly message. Gemini's or the keyword check's reason is logged, not shown.
- **Addition:** `DomainResult` records which check decided (`checked_by`: `"gemini"` or `"keyword"`), for logging, tests, and the preview's `domain` field.

**Implementation notes (`Concept` table, step 3.4):**

- **Storage choices** (project owner's choices in chat, 2026-11-23):
  - `key_terms` is a JSON column.
  - `concept_count` in `GET /api/modules` comes from a single count query (outer join, group by). It is not stored, and concepts are not loaded to count them.
- **Additions to the data model above:**
  - A unique constraint on (`study_module_id`, `position`).
  - Deleting a module deletes its concepts, both in SQLAlchemy (`cascade="all, delete-orphan"`) and in MySQL (`ON DELETE CASCADE`).
  - `key_terms` defaults to an empty list.
- **Response shape:** the `POST /api/modules` response matches `GET /api/modules/<id>` and includes `concepts`.
- **Migration:** `f0276b1ccf34`.

**Amendment (2026-11-23): segmentation mechanism, concept limit, bookmarks, timeout**

- **Approval source:** project owner, explicit `APPROVE:` (quoted under "Approval source" above), 2026-11-23. It followed a scratch-only experiment with real Gemini, run by Claude Code at the project owner's request, and the project owner's choices in chat the same day.
- **Experiment.**
  - **Material:** five real documents, extracted with the step 3.0 extractor:
    - three lecture slide decks (704, 1,542, and 1,712 words)
    - the first 7,966 words of a set of C lecture notes
    - the IT-and-society handout (3,837 words)
  - **Method:** both mechanisms ran on `gemini-3.5-flash-lite` for all five documents. Line numbers also ran on `gemini-3.6-flash` for all five, and quotes on `gemini-3.6-flash` for two.
  - **Quotes:** 157 sections returned and 13 lost (5 on Flash-Lite, 8 on 3.6 Flash). A further 7 were found only by a space-ignoring retry. Models "tidied" quotes: they dropped bullet symbols, shortened quotes to a single word, and skipped odd characters. Each lost section was silently filed under the previous concept.
  - **Line numbers:** 139 sections returned and 0 lost. 8 line numbers were off by 1–3 lines and were corrected by the `first_words` check.
  - **Grounding:** every concept's content was an exact slice of the extracted text in every run.
  - **3.6 Flash** gave consistently sensible splits, taking 13.5–24.0 seconds.
  - **Flash-Lite** took 2.9–8.0 seconds but was less consistent. It once merged six DBMS types into one 758-word concept, and once split the handout into 39 concepts (over the limit of 30).
- **Changes:** items 1, 3, 4, and 5 above, each marked "Amended" or "Added" with its date.
- **Unchanged:**
  - a concept's content is exact source text, and titles are the only AI-written field
  - `key_terms` must appear in the concept's text
  - the server-side grounding guard on save (step 3.7)
  - the offline draft as the last fallback
- **Model choice (with DEC-023):** segmentation uses `gemini-3.6-flash`, with `gemini-3.5-flash-lite` as its backup. The domain check uses `gemini-3.5-flash-lite`.

**Second amendment (2026-11-23): offline draft grouping and titles**

- **Approval source:** the second `APPROVE:` quoted under "Approval source" above.
- **Evidence:** a scratch-only prototype of the approved rules on the same five real documents as the first amendment, with no AI.
  - **Database deck:** only 4 of its 31 bookmarks were meaningful ("Fundamentals of Database System", "Opening Prayer", "Closing Prayer", "THANK YOU!"), so all the DBMS content became one 1,522-word concept titled "Opening Prayer".
  - **IT-and-society handout:** section-level bookmarks gave concepts of 12 to 1,768 words.
  - **Inheritance deck:** 300-word page groups gave only 2 concepts.
  - **C notes:** "first real line" titles were often mid-sentence fragments ("statements", "- subtraction").
  - **Module title:** the first line gave titles such as "Fundamentals of", and in one case a person's name from a cover page.
  - **The approved replacement:** across the five documents it gave 3 to 27 concepts of 101 to 527 words, titled from bookmarks or headings where possible and otherwise "Page N" or "Pages X-Y".
  - Every concept was exact text in both versions.
- **Why it matters:** the preview allows renaming and deleting concepts but not splitting or merging them (deferred to Phase 7), so oversized offline concepts could not be fixed by the student.
- **Known rough edges:** some titles repeat (from a heading repeated on many slides), and lecture notes get several "Page N" titles. Students can rename them, and "Organize again" replaces the draft once Gemini answers.

**Third amendment (2026-11-23): concept content as ordered exact passages; per-passage grounding**

- **Approval source:** the third `APPROVE:` quoted under "Approval source" above. The project owner chose option A′ from the `PROPOSE:` analysis.
- **Findings** (an in-memory demonstration with the code as of commit `d64773b`):
  1. A concept grouping a revisited topic (sections A and C, with B between them) is not one continuous slice of the module text, although each blank-line-separated part is exact text. A guard following item 6's original wording would have rejected valid concepts. One such concept appeared in the live step 3.6 check on a real PDF.
  2. When `merge_down_to` merged a grouped concept (A + C) with the concept between its parts (B), the result read A, C, B: exact text, but out of source order.
- **Decision (option A′):**
  - Keep concept content as joined text, with no schema change.
  - Track each section's start position in memory during splitting, so grouped and merged concepts join their passages in source order.
  - The guard checks each passage.
- **Alternatives considered:**
  - **Stored source ranges** (character offsets into the module content, with concept text built from them). Not adopted:
    - At save time the module text comes back from the client in the stateless analyse-then-save flow, so any change to it silently shifts every offset.
    - Python counts code points while JavaScript counts UTF-16 units.
    - Editable module text would invalidate the offsets.
    - The guarantee is no stronger, because the saved module text is client-supplied either way.
    - This may be revisited if a feature needs to point back into the module.
  - **Storing both text and ranges.** Not adopted: two sources of truth that must agree, and more checks.
- **Consequences:** no migration. The API shape is unchanged; the content format is documented. Merged concepts read in source order. The guard accepts passages from anywhere in the module, in any order, which is harmless for a private module (see the save-bypass limitation above) and leaves room for Phase 7 merging and reordering.

### DEC-022 — PDF Extractor Improvements: Headers, Footers, and Code Indentation
**Classification:** Working decision

**Decision status:** Accepted

**Approval source:** Project owner, explicit `APPROVE: DEC-021 and DEC-022`, 2026-11-22.

**Implementation status:** Implemented (step 3.0, verified 2026-11-22)

**Context:** The 2026-11-22 segmentation experiment showed two problems with plain page-text extraction (DEC-020): every section ended with the next page's running header and page number (for example, "Inheritance and Polymorphism 05"), which would also make offline-draft titles useless; and Python code lost all of its indentation, which changes its meaning. Inspection showed that pymupdf's detailed text mode reports each line's horizontal position (82, 101, and 120 points on the test PDF), from which indentation can be rebuilt.

**Decision:**

- Strip repeated headers and footers: remove lines that repeat on most pages (such as running titles and page numbers), using a threshold in configuration.
- Preserve indentation: rebuild each line's leading indentation from its horizontal position using pymupdf's detailed text mode.
- Implemented as an amendment to the Phase 2 extractor (step 3.0), before the Phase 3 segmentation work.

**Rationale:** Cleaner concept content and offline-draft titles, and code examples that keep their meaning for students and for evaluation.

**Alternatives considered:** Leaving extraction unchanged (headers pollute every concept; code loses meaning); asking Gemini to ignore headers (does not fix stored content or offline mode).

**Consequences:**

- Bullet points also keep their indentation (harmless).
- A line that is genuine content but repeats on most pages could rarely be removed; the threshold keeps this unlikely.
- Existing extractor tests are extended to cover both behaviours.

**Implementation notes (2026-11-22):** Testing on five real lecture PDFs before implementation refined the details:

- Header/footer removal uses both position and repetition. A line is removed only if it lies in the top or bottom 15% of the page and repeats on at least 50% of the pages (`PDF_REPEATED_LINE_SHARE = 0.5`). Lines that differ only by numbers, such as "Page 3" and "Page 12", count as the same line. Documents under 3 pages are left unchanged. Repetition alone was not enough: it removed a list number "1" from the body of slides. A 10% band missed page numbers at 89.8% of the page height, and a 0.6 share missed a footer on 58% of pages.
- Indentation is rebuilt only after a line ending in `:` or `{`. Indenting by position alone also indented centred subtitles and two-column slides. Treating `)` as a block opener indented prose and was rejected. This updates the consequence above: most bullet points are no longer indented. Lines that follow prose ending in ":", such as "...are:" followed by a list, are still indented (a minor, accepted quirk).
- Two additions, approved by the project owner in chat on 2026-11-22: icon-font (Unicode private-use) characters and the unknown-character symbol are removed, after one PDF's bullet icons appeared as garbage characters; and a PDF with no extractable text but with images is rejected as `IMAGE_ONLY_PDF`, with a friendly message suggesting a text-based PDF or pasted text. OCR was not added, because it needs Tesseract installed.

### DEC-023 — Per-Task Gemini Models and a Backup Model List
**Classification:** Working decision

**Decision status:** Accepted (parts 1 and 2)

**Approval source:** Project owner, explicit `APPROVE: DEC-021 amendment (line numbers, 30-concept merge, bookmark rules, 60 s timeout) and DEC-023 parts 1 and 2 (per-task models; backup model list moving on only after 503/429)`, 2026-11-23. First recorded as a proposal on 2026-11-23 (`RECORD PROPOSAL: per-task models and backup model list`); the project owner raised both ideas. Part 2 was brought forward from "before Phase 4" to step 3.5 at the project owner's request, because 3.6 Flash allows only 20 requests a day.

**Implementation status:** Implemented (step 3.5b, verified 2026-11-23: `GEMINI_DOMAIN_MODEL` and `GEMINI_SEGMENT_MODEL` with fallback to `GEMINI_MODEL`; `GeminiClient` tries a model list in order, moving on only after 429 or 503, and logs the model that answered. Verified by 19 client tests and a live check in which `gemini-3.8-flash` returned 503 and `gemini-3.5-flash-lite` answered. Step 3.6, verified 2026-11-23: `create_module_importer` gives the domain check `GEMINI_DOMAIN_MODEL` (falling back to `GEMINI_MODEL`) and splitting `GEMINI_SEGMENT_MODEL`. Live `/analyze` runs answered with Flash-Lite for both, and when Flash-Lite returned 503 the splitter moved on to `gemini-3.6-flash`, which answered.)

**Amended by DEC-028 (Accepted 2026-11-25, project owner's `APPROVE: dec 26 and dec 28`):** three new task settings (`GEMINI_LISTEN_MODEL`, `GEMINI_QUESTION_MODEL`, `GEMINI_GRADE_MODEL`); `GeminiClient` retries the same model once after a 503, after a short pause, before moving to the next model, for every task (DEC-023 had no retries; see "Retrying the same model with a delay" under its alternatives); per-task timeouts (importing keeps 60 seconds). Implementation status of the amendment: Implemented (step 4.3, verified 2026-11-25: `send_with_one_retry` with a 3-second pause, 429 moving on without a pause, per-task timeouts with importing at 60 s, and the three settings, which are first used from step 4.4; 34 tests and the live domain-check tests pass).

**Context:** DEC-021 sets a single `GEMINI_MODEL` for every Gemini task. Checks on 2026-11-22 and 2026-11-23 showed three things:

- **Availability changes from hour to hour, and the newest models fail most.** On 2026-11-22, `gemini-3.8-flash`, `gemini-3.7-flash`, `gemini-3.6-flash`, and `gemini-3.5-flash` returned 503 "high demand", 504, or timed out, while `gemini-3.5-flash-lite` answered. On 2026-11-23, `gemini-3.8-flash` and `gemini-3.7-flash` returned 503, while `gemini-3.6-flash` (3.1 s), `gemini-3.5-flash` (3.6 s), and `gemini-3.5-flash-lite` (1.9 s) answered. `gemini-3.8-flash` also returned 429 (quota exceeded) once.
- **Free-tier rate limits are set per model and are much lower for full Flash models.** The project owner's AI Studio rate limit page on 2026-11-23 showed:

  | Model | Requests per minute | Tokens per minute | Requests per day |
  |---|---|---|---|
  | Gemini 3.8 Flash | 5 | 250K | 20 |
  | Gemini 3.6 Flash | 5 | 250K | 20 |
  | Gemini 3.5 Flash Lite | 15 | 250K | 500 |

  - Peak use over the previous 28 days reached 7 of 5 requests per minute on 3.8 Flash, during a quick run of 8 test requests. This explains the 429 seen on 2026-11-22.
  - Limits apply per Google Cloud project, not per API key, so all users of a deployment share them. The daily count resets at midnight Pacific time.
  - Google can change free-tier limits.
  - At 20 requests per day, a full Flash model supports about 10 imports a day and would not cover Phase 4 sessions even for one active user. Flash Lite's 500 per day fits a few test users.
- **Tasks differ in difficulty.**
  - The CS/IT domain check (step 3.3) is a yes/no question. `gemini-3.5-flash-lite` judged all real test materials correctly, usually in about 1 second.
  - Grounded segmentation (step 3.5) and teaching sessions (Phase 4) are harder and may need a stronger model.
- **The cost of Gemini being unavailable differs by task.**
  - The domain check has a good offline backup (the keyword check).
  - Segmentation has a weaker one (the offline draft).
  - Phase 4 evaluation is not yet designed and may have no comparable backup.

**Decision** (as proposed; the answers to the open questions follow under "Resolved at approval"):

1. **A model setting for each task.**
   - Each Gemini task reads its own model setting: the domain check, segmentation, and later each Phase 4 task.
   - A task without its own setting uses `GEMINI_MODEL`, so a single-model `.env` keeps working.
   - Proposed timing: step 3.5, when a second Gemini task exists. The segmentation model is chosen by comparing candidate models on real PDFs, counting how many `starts_with` quotes are found in order.
2. **A backup model list.**
   - A task's setting can list models in order of preference.
   - `GeminiClient.generate_json` tries the next model only after a fast "unavailable" error: 503 (overloaded) or 429 (quota exceeded).
   - It does not move on after a timeout, a connection failure, or an invalid answer. Moving on after timeouts could keep the student waiting for several timeouts in a row (30 seconds each).
   - When every listed model has failed, `AIServiceUnavailable` is raised as today, and the existing fallbacks run.
   - The model that answered is logged.
   - This is a loop inside `GeminiClient`, not a separate script, so every task gets it.
   - Proposed timing: before Phase 4. It is optional for Phase 3, where both tasks have offline fallbacks.

**Rationale:**

- Cheap tasks use the fastest model, and harder tasks use a stronger one.
- On the free tier, each model has its own quota (see the table above), so spreading tasks across models, and backing up to another model after a 429, also adds daily capacity.
- The full Flash models' 20 requests per day mean a stronger model can only be used where it matters, such as segmentation, while frequent tasks use Flash Lite.
- The backup list uses models that are often answering while the newest model is overloaded. That keeps Gemini features working more often without paid quota.
- `GeminiClient` already takes the model as a parameter, so both parts are small changes.

**Alternatives considered:**

- **Keep one model for everything (DEC-021 as it stands).** Simplest, but every task depends on one model's availability and quality.
- **A script that edits `.env` when a model is unavailable.** Changes configuration while the app is running, applies only after a restart, and affects every task at once.
- **Retrying the same model with a delay.** The SDK has no retries by default. A retry adds waiting time and does not help during a long overload. It could be combined with the backup list later.
- **Paid quota or credits.** Reduces 429 errors but not 503 overloads, and costs money. It remains an option for Phase 9 usability testing (DEC-021).

**Consequences:**

- When approved, this amends DEC-021 item 1, which names a single `GEMINI_MODEL`.
- More configuration to document in `.env.example` and in `Config`.
- **A backup model may give weaker answers than the preferred one.**
  - For segmentation, the grounding checks (steps 3.5 and 3.7) still reject quotes not found in the material, but titles and section choices may be worse.
  - For Phase 4 evaluation, different models could judge the same explanation differently. This needs a decision when Phase 4 is designed.
- `GeminiClient` tests with the fake SDK client must cover moving on after 503 and 429, not moving on after a timeout or invalid answer, and every model failing.

**Resolved at approval (2026-11-23):**

1. **Setting format:**
   - One setting per task: `GEMINI_DOMAIN_MODEL` (domain check) and `GEMINI_SEGMENT_MODEL` (segmentation).
   - Each holds one model name or a comma-separated list in order of preference, for example `GEMINI_SEGMENT_MODEL=gemini-3.6-flash,gemini-3.5-flash-lite`.
   - A task whose setting is empty uses `GEMINI_MODEL`.
   - Model names stay in `.env`, not in code.
2. **Errors that move to the next model:** only 503 and 429, as approved. Other errors, including 500, 504, timeouts, connection failures, and invalid answers, raise `AIServiceUnavailable` without trying another model.
3. **Total time limit:** none added. Moving on happens only after fast errors, so the worst case is about one 60-second timeout.
4. **Recording which model answered:** the log only. It is not added to the response or the preview.
5. **Models per task:**
   - Segmentation: `gemini-3.6-flash`, then `gemini-3.5-flash-lite`. Chosen by the 2026-11-23 experiment (see the DEC-021 amendment). The step 3.5 comparison used line numbers rather than the `starts_with` quotes mentioned in part 1's proposed timing.
   - *(Changed for development, 2026-11-23, by the project owner in chat: "yes, record it".)* Segmentation now tries `gemini-3.5-flash-lite` first, with `gemini-3.6-flash` as the backup (`GEMINI_SEGMENT_MODEL=gemini-3.5-flash-lite,gemini-3.6-flash` in `.env`; no code change).
     - Reasons: 3.6 Flash allows 20 requests a day. On 2026-11-23 it returned 504 DEADLINE_EXCEEDED at the 60-second timeout, even for a one-sentence request, while Flash-Lite split the same lecture correctly in 2.1 seconds.
     - Trade-off: Flash-Lite placed every section correctly in the experiment but lumped topics in 2 of 5 documents (758- and 597-word concepts).
     - **Revisit split quality and the model order before Phase 9 usability testing or a demo.**
   - Domain check: `gemini-3.5-flash-lite`.
   - Phase 4 tasks: decided when Phase 4 is designed.
6. **Parts 1 and 2:** approved together and implemented in step 3.5.

**Paper differences:** listed under "Paper Revisions Needed" (Gemini models; handling of Gemini failures).

### DEC-024 — In-Memory Cache for Gemini Splitting Answers
**Classification:** Working decision

**Decision status:** Accepted

**Approval source:** Project owner, 2026-11-23. The project owner asked to "fold the cache into 3.5" after Claude Code's review of request usage, and chose the in-memory store, caching successful answers only, and a separate live-test marker. After the draft below was explained, the project owner replied "alright i approve".

**Implementation status:** Implemented (step 3.5c, verified 2026-11-23: `AnswerCache` with `SEGMENT_CACHE_SIZE = 50` used by `GeminiSegmenter`; tests show a repeated split makes one request, changed material makes a new request, failures and unusable answers are not stored, and the oldest answer is dropped when full; a live repeat split was served from the cache with no request)

**Context:**

- 3.6 Flash, the splitting model (DEC-023), allows 20 requests a day on the free tier.
- Analysing the same material again would otherwise spend another request for the same answer, for example after a re-upload, a page refresh, or "Organize again".
- In the 2026-11-23 check, a cached second split of a short lecture returned in under a millisecond instead of 10.6 seconds.

**Decision:**

- `GeminiSegmenter` keeps recent **successful** Gemini splitting answers in memory. The maximum is `SEGMENT_CACHE_SIZE = 50` (configuration). When it is full, the oldest answer is dropped.
- **Key:** a SHA-256 fingerprint of the instructions plus the line-numbered material. Any change to the material or the prompt gives a new key, so changed prompts never reuse old answers.
- **Stored:** Gemini's checked answer (line numbers, titles, key terms, suggested title), not the cut concepts. The current segmentation code is applied each time.
- **Not stored:** only answers that produced at least one concept are kept. Request failures, unusable answers, and offline drafts are never stored, so "Organize again" after an offline draft asks Gemini again.
- **Which model answered does not matter:** an answer from the backup model is cached and reused the same way.
- Only splitting is cached. The domain check uses Flash-Lite (500 requests a day) and is not cached.

**Rationale:** Saves scarce 3.6 Flash requests and makes repeated analysis instant, with about 20 lines of code and no database change.

**Alternatives considered:**

- **A database table:** survives restarts and is shared by all server processes, but needs a model, a migration, and more tests. It is the upgrade path once Bybe is deployed.
- **Letting "Organize again" skip the cache:** spends a Flash request each time for an answer that is usually identical at temperature 0.
- **No cache.**

**Consequences:**

- The cache is lost when the server restarts. Each server process has its own copy.
- A cached split stays the same until the server restarts, even after the daily quota resets.
- Memory use is bounded by the 50-entry limit.
- Not described in the research paper; listed under "Paper Revisions Needed".

### DEC-025 — Module-Based Active Pool and Session Builder
**Classification:** Working design direction

**Decision status:** Accepted

**Approval source:** Project owner, explicit `APPROVE dec 025 and dec 029`, 2026-11-28, following `PROPOSE: Phase 5` and the step 5.0 simulation. Approved together with DEC-029, which answers open questions 1–6: one session drawing on the pool with an optional module focus; up to 3 lessons, reviews first (confirmed wrong ideas before concepts that are simply due), no new concepts while 8 or more reviews are overdue; a cap of 3 modules; skipping allowed; due on return, keeping progress; a fixed ladder of 1, 3, 7, 14, 30 days (DEC-029 item 6). Open questions 7 and 8 belong to Phase 6 (DEC-026 proposes the answer to 8). Item 6 (lesson-type selection) is refined by DEC-026 and built in Phase 6. This amends DEC-021's Phase 5 direction and supersedes DEC-007.

**Proposal source:** Project owner, in a discussion on 2026-11-23 after `PROPOSE: Phase 4`; recorded by `RECORD PROPOSAL: module-based Active Pool and session builder` the same day. Lesson-type selection (item 6) added by the project owner on 2026-11-24 and recorded by `RECORD PROPOSAL: add lesson-type selection to DEC-025`.

**Implementation status:** In Progress (the Phase 5 part implemented and verified 2026-11-29 through DEC-029: the Active Pool of up to 3 modules, Lino's memory per concept, and the session builder, as amended by "simpler Library and Active Pool"; the lesson-type selection is Phase 6)

**Context:**

- DEC-021 (Accepted 2026-11-22) set the Phase 5 direction for the Active Pool: up to 15 **individually chosen concepts**; a concept must be taught once before it can enter the pool; students swap concepts in and out. DEC-007 (research paper) requires a module to be taught once before entering the pool.
- That direction makes students keep track of which concepts are "unlocked" (taught once) before they can add them, and choose concepts one by one.
- `PROJECT_CONTEXT.md` describes adding a **module** to the pool ("that module contains 7 concepts, the pool then becomes 7/15"). The research paper describes a queue of 5 to 10 modules.
- DEC-021 has no fixed concepts-per-module cap (safety limit 30), so a single module may not fit a 15-concept pool. This was one reason for choosing a concept-level pool.
- Concepts are saved in source order (`Concept.position`), so a module already has a natural teaching order.
- The roadmap has no task that builds a session (a set of lessons chosen for the student, in the style of Duolingo). Phase 5 builds the Active Pool and spaced repetition; Phase 6 adds the other modes; Phase 7 builds session screens.
- `PROJECT_CONTEXT.md` §7 item 6 says to "vary the lesson type while maintaining consistency on what is currently being taught", but nothing decides **who or what chooses** the lesson type (DEC-002's five modes) for each lesson.

**Proposal:**

1. **The Active Pool holds modules.**
   - A student can add any of their modules to the pool, whether or not any of its concepts have been taught.
   - The pool's cap counts modules, not concepts (number to be decided).
   - Removing a module from the pool **pauses** spaced repetition for all of its concepts. Its history (attempts, scores, review schedule) is kept. Returning the module resumes it.
2. **Spaced repetition stays per concept.** Each taught concept has its own review schedule. A module in the pool only decides whether its concepts are active or paused.
3. **No manual "first teach" step.** Instead of requiring a student to teach a concept before it can be added, a session builder introduces new concepts itself:
   - New concepts are taught **in module order** (position 1, 2, 3, …), starting with the first concept of a newly added module.
   - New lessons are labelled as new in the session, in a friendly way.
   - Once taught, a concept enters spaced repetition.
4. **A session builder** chooses the lessons for each session from the pool:
   - It mixes **reviews that are due** with **new concepts**.
   - New concepts are always offered, but limited so that the student (and Lino) are not flooded with new topics, and reviews of concepts Lino has already been taught keep their place.
5. **Manual teaching stays open.** A student can open their library and teach any concept, whether or not its module is in the pool. A concept taught this way counts as taught: if its module is later added to the pool, the concept goes straight into review.
6. **The session builder chooses the lesson type** (Feynman Essay, Socratic Back-and-Forth, Lino's Mind Trace, Analogy Craft, Jargon Flashcards; DEC-002) for each lesson:
   - The choice is **varied with some randomness**, so sessions do not repeat the same type over and over.
   - It is also **appropriate to the lesson**: only types that suit the concept and the situation are candidates. Example rules (not decided):

     | Situation | Suitable lesson types |
     |---|---|
     | A new concept (first lesson) | Feynman Essay or Socratic Back-and-Forth: a full explanation first |
     | A review | Quicker recall types, such as Jargon Flashcards or Analogy Craft, as well as the full types |
     | A concept with several key terms | Jargon Flashcards |
     | A process, algorithm, or sequence of steps | Lino's Mind Trace |

   - Among the suitable types, one is picked at random, avoiding the type used just before.
   - Until Phase 6 adds the other modes, the only type is the Feynman Essay.
   - **Proposed refinement (DEC-026, 2026-11-25):** the lesson type follows from **Lino's needs** (what he did not understand, got wrong, or is forgetting), recorded from earlier lessons. The rules above then apply only when Lino has no specific need, and randomness only breaks ties and varies wording.

Example: a student imports an OOP module, confirms the preview, and adds the module to the Active Pool. A session starts with the module's first concepts ("What is OOP?", …), each labelled new and taught with a full-explanation lesson type. Those concepts then enter spaced repetition. Later sessions mix due reviews, in varied lesson types, with the next new concepts.

**Rationale:**

- Students do not need to track which concepts they can or cannot add; adding a module is enough, like starting a course.
- New concepts follow the material's own order, which Phase 3 already preserves.
- Pausing a whole module is a single, clear action.
- Concepts enter review gradually as they are taught, not all at once, so large modules (up to 30 concepts) fit without a concept cap. The daily workload is controlled by the session builder's limit on new concepts and by reviews due, not by pool size.
- Closer to the research paper's module queue and to `PROJECT_CONTEXT.md`.
- Choosing the lesson type automatically keeps sessions varied without the student having to decide, and matching types to the situation (full explanations for new concepts, quicker recall for reviews) fits how each mode teaches. It carries out `PROJECT_CONTEXT.md` §7 item 6.

**Alternatives considered:**

- **Keep DEC-021's direction** (up to 15 individually chosen concepts, each taught once before entering the pool). Finer control over exactly what is reviewed, but more bookkeeping for the student, and no natural order for first lessons.
- **Module pool with a concept cap** (`PROJECT_CONTEXT.md`'s "7/15"). A module with more than 15 concepts would not fit.
- **No session builder** (students pick each lesson themselves). Simpler to build, but students must decide what is due and what is new on their own.
- **Lesson type chosen by the student** for each lesson. Gives control, but adds a decision to every lesson, and students may stick to one type.
- **Purely random lesson type.** Simplest, but could give a new concept a quick-recall type before it has ever been explained, or a flowchart lesson for a concept with no steps.
- **A fixed rotation of lesson types** (Feynman, then Socratic, then …). Predictable, but ignores whether a type suits the concept.

**Consequences:**

- **When accepted, this amends DEC-021** (the Phase 5 Active Pool direction) and **replaces DEC-007's first-teach rule** with the session builder introducing new concepts. `PROJECT_CONTEXT.md` and the Phase 5 roadmap tasks need updating to match.
- The session builder becomes part of Phase 5 rather than a later addition. Until Phase 6 adds the other modes, every lesson in a session is a Feynman Essay.
- Phase 4 is unaffected: it still builds one lesson on one concept and saves the attempt. The saved attempts (with scores) are what the session builder and the review schedule later read.
- For lesson-type selection to work, each saved attempt needs to record its **lesson type**, and each lesson type should be callable by the session builder as well as from the library. Discussed on 2026-11-24 as part of the Phase 4 design (a reusable lesson service, a `lesson_type` on each attempt, and an endpoint that takes the lesson type); to be decided in the Phase 4 decision record (DEC-028), not by this proposal.
- Lesson-type selection is only meaningful once Phase 6 adds the other modes. Its rules belong to Phase 6; Phase 5's session builder uses the Feynman Essay for every lesson.
- "Suitable for the concept" (for example, "has steps" for Lino's Mind Trace) may need information about each concept that is not stored today, such as a flag set during segmentation or a check made when the session is built.
- Students lose the ability to keep only some of a module's concepts under review, unless "skip this concept" (open question 4) is added.
- A student can pause a module to avoid reviews that are due. This is acceptable under DEC-008 (non-punitive progression); no XP is lost.

**Open questions (to be settled in `PROPOSE: Phase 5`):**

1. **What is a session?** (a) the student picks a module and gets a session from that module; (b) one daily session mixing all modules in the pool; (c) both. Claude Code's leaning: (c).
2. **Mixing reviews and new concepts.** For example, a session of 5 lessons: reviews that are due first (up to 3), then 1–2 new concepts; more new concepts when nothing is due; no new concepts when many reviews are overdue. Claude Code's leaning: a rule of this kind, similar to Anki's "new cards per day".
3. **Module cap.** For example 3, 5, or no cap (limits on new concepts per session only). Claude Code's leaning: 3 to 5.
4. **Skipping a concept** within a module (for example, a non-teaching section from an offline draft, or a topic the student already knows). Claude Code's leaning: allow it.
5. **A module returned after a long pause.** Resume exactly; make its concepts due now while keeping progress; or start over. Claude Code's leaning: due now, keeping progress.
6. **The scheduling rule** for spaced repetition: a fixed ladder of intervals (for example 1 → 3 → 7 → 14 → 30 days) or a formula such as SM-2. Claude Code's leaning: the fixed ladder.
7. **Lesson-type rules** (settled in Phase 6): which types suit new concepts, reviews, and kinds of concepts; how much randomness; whether to avoid repeating the previous type or the type last used for the same concept; and how a concept's suitability (for example, "has steps") is determined. See DEC-026 for the proposed needs-based approach.
8. **Varying types for the same concept.** `PROJECT_CONTEXT.md` §7 item 6 can be read as varying the lesson type **while staying on the same concept** within a session (for example, a Feynman Essay on primary keys followed by Jargon Flashcards on the same concept). Should a session teach one concept in several types, or one type per concept? *DEC-026 proposes an answer: yes, a concept can get several lessons in one session when Lino has an open need about it.*

**Required approvals:** acceptance of this proposal by the project owner (`APPROVE:`), as an amendment to DEC-021 and DEC-007. The open questions can be settled at that time or in `PROPOSE: Phase 5`.

**Paper differences:** the module-based pool matches the paper's module queue (DEC-029 caps it at 3 modules); the session builder's mix of new concepts and reviews, its choice of lesson type, and the removal of the first-teach requirement, are listed under "Paper Revisions Needed".

### DEC-026 — Lino's Curiosity, the Correction Ladder, and the Teach → Seatwork → Grade Session
**Classification:** Working design direction

**Decision status:** Accepted

**Approval source:** Project owner, explicit `APPROVE: dec 26 and dec 28`, 2026-11-25, after the step 4.0 experiment confirmed the design on real concepts (see DEC-028). Approved scope: the whole proposal below. Its open questions stay open, to be settled in the proposals for the phases that build each part, except open question 1 (simplicity), which DEC-028 settles: simplicity is shown as a note only and never used for rewards. Item 11 (offline mode) does not apply to Phase 4 lessons, which are unavailable while Gemini is unavailable (DEC-028 item 8); whether later phases get an offline mode is to be decided then. Parts that need the session builder or the module-based Active Pool also depend on DEC-025, which is still Proposed.

**Amended by DEC-042 (Accepted 2026-12-02):** the lesson type for a need is chosen by code at the end of Teach Lino's back-and-forth, and offered (never forced); a confident Lino gets Lino Tries It, and "lost the steps" no longer leads to Lino's Mind Trace.

**Amended by DEC-031 (Accepted 2026-11-29):**
- In item 2's table, "No open needs" now leads to **Teach Lino** (the next new concept, which the student explains first), and the Socratic Back-and-Forth rows become Teach Lino turns.
- Item 3's example mix of lessons uses the DEC-031 types.
- Item 10's request budget counts 1 request per Teach Lino turn and 1 per session for the Knowledge Check (DEC-031 item 5).
- Correction ladder steps 1–2 (item 6) happen inside Teach Lino's back-and-forth.

**Proposal source:** Project owner, in discussions on 2026-11-24 and 2026-11-25. The project owner asked for sessions that feel like teaching "a real curious human", with lesson types that follow from Lino's state (wanting to learn more, wanting to clarify, being confused, not understanding a jargon word). The project owner proposed the three-part session (teaching, Lino's seatwork, grading), with seatwork and grading at the end of the session and progression based on grading. The project owner described this as one of the most important systems in Bybe. Claude Code contributed the needs-based design, the correction ladder, and the honesty mechanism for seatwork. Recorded by `RECORD PROPOSAL: Lino's curiosity, correction ladder, and seatwork session shape`, 2026-11-25.

**Implementation status:** In Progress. Foundations implemented in Phase 4 under DEC-028 (verified 2026-11-26): Lino listens after each lesson (reaction and needs, saved with the attempt); seatwork questions written once from the concept's text and stored; one grading request per session with quote-checked verdicts, "Lino believes", and Lino's score counted by code; correction ladder step 1 (Lino's curious question about a wrong idea) and step 3 (the mistake marked in grading). Not yet: the session builder and Lino's needs choosing lessons (Phase 5, with DEC-025), the other lesson types and multi-turn teaching with correction ladder steps 2 and 4 (Phase 6), screens (Phase 7).

**Context:**

- DEC-025 (Proposed) has a session builder choose concepts from a module-based Active Pool, and a lesson type for each lesson. Its rule table chooses types from the kind of concept and whether it is new or a review, not from what happened in earlier lessons.
- `PROJECT_CONTEXT.md` §7 lists Gemini evaluation, Socratic follow-ups, varied lesson types, and "structured accuracy feedback and Lino's dialogue", but does not say how these fit together into a session.
- The research paper's evaluation returns an `accuracy_score`, feedback, and Lino's dialogue for each submission. Scores such as "accuracy 0.7" tell the student little about what to improve.
- Learning-by-teaching research with "teachable agents" (for example, Betty's Brain, in which the student's agent takes quizzes on what it was taught) reports that students work harder when teaching an agent than when studying for themselves (the "protégé effect").
- Gemini models already know most CS/IT topics, so a model playing Lino could answer correctly about things the student never taught.
- Free-tier quota is limited mainly by requests per day (DEC-023: Flash-Lite 500 per day per project), not by tokens.

**Proposal:**

1. **Lino has a memory of each concept, built from what the student taught him.**
   - For each concept: how well Lino understands it, when it was last taught, and his **open needs**:
     - **wrong ideas** (misconceptions) the student taught him;
     - **missing points** (things in the material that he was never told, or seatwork questions he could not answer);
     - **unexplained words** (jargon the student used without explaining);
     - **"too complicated"** (an explanation that was hard to follow).
   - Needs come from Gemini's answers about the student's explanations (item 4) and are stored with each attempt.
2. **Lino's needs drive what he asks next.** The session builder (DEC-025) asks "what does Lino most want to know now?", and the lesson type follows from the need:

   | Lino's need | Example line | Lesson type |
   |---|---|---|
   | A wrong idea | "So a table can have lots of primary keys, right?" | Socratic Back-and-Forth (the student corrects him) |
   | A missing point | "You never told me if it can be empty…" | Socratic Back-and-Forth |
   | An unexplained word | "You keep saying 'unique'. What does that mean?" | Jargon Flashcards |
   | Still confused / too complicated | "I still don't get it… is it like something in real life?" | Analogy Craft |
   | Lost the steps of a process | "Let me draw what you said… is this right?" | Lino's Mind Trace |
   | Memory fading (review due) | "I remember you told me about indexes… something about a book? Remind me?" | A type suited to what he forgot |
   | Two known concepts that may be related | "Is a foreign key kind of like a primary key's cousin?" | Socratic Back-and-Forth |
   | No open needs | "I peeked at your notes. What's 'Normalization'?" | Feynman Essay (next new concept, in module order) |

   - **Code decides; Gemini understands.** Gemini reads explanations and reports needs. The session builder picks the next need and lesson type by rules in code: predictable, testable, free, and usable offline.
   - Randomness only breaks ties between equally important needs and varies Lino's wording.
   - A concept can get several lessons in one session when Lino has an open need about it (answers DEC-025 open question 8).
   - Spaced repetition is presented as **Lino forgetting** ("I *think* you told me about…") rather than "review due"; the schedule itself is unchanged.
3. **A session has three parts:**
   1. **Teaching.** Several lessons (for example, 2 Feynman Essays, 1 Jargon Flashcards, 1 Analogy Craft), chosen as the session goes, up to a per-session cap.
      - **Lino listens after each lesson (adaptive):** one Gemini request per lesson returns Lino's reaction and his needs at that moment, so the next lesson can follow from what the student actually said.
   2. **Lino's seatwork.** At the end of the session, Lino answers a few questions on **every concept taught in the session**.
      - **The student does not do the seatwork; Lino does.** It is quick and adds no work for the student.
   3. **Grading.** The system grades Lino's seatwork. It shows the student what Lino understood, what he got wrong and why, and what he was never taught. **XP and progression are based on grading** (DEC-008 rules apply; see open questions). Lino's needs are saved for the next session.
4. **Seatwork is honest: Lino only knows what he was taught.**
   - Gemini is **not** asked to play Lino answering the questions (it would use its own knowledge). It is asked to **judge** each question: does what the student told Lino about this concept give the correct answer, a wrong answer, or no answer? It must **quote the student's words** it based the judgement on.
   - **Code checks that each quote exists** in the student's explanations (the grounding-guard idea from DEC-021, applied to the student's text). A judgement whose quote is not found is treated as "not taught".
   - Lino's seatwork answers are built from those quotes: the student's words for a correct or wrong answer, "You didn't tell me 😅" for not taught.
   - Grading uses **everything the student told Lino about a concept during the session** (for example, a Feynman Essay improved by a later Analogy Craft), not each lesson on its own.
   - If Lino missed a question in an earlier session and answers it now, grading shows the improvement.
5. **Seatwork questions belong to the concept.**
   - Each concept has a small set of questions (for example 5) **generated from its exact text**. Each question records the passage that answers it, and code checks that the passage exists in the concept, as with the grounding guard.
   - Questions cover the concept's core idea, its key terms, and its steps when it has any, so every lesson type has something to show in seatwork.
   - Questions are **generated once and stored**. Each session uses a few of them (for example 3), rotated, so students cannot learn the test and teach only to it.
6. **The correction ladder** (when the student teaches Lino something wrong without realising):
   1. **Lino is puzzled.** He asks a question that brings out the problem, so the student can catch it themselves.
   2. **Lino checks the notes.** If the student does not see it, Lino quotes the student's own material: "Your notes say '…'. Did I mix something up?"
   3. **The mistake is marked.** Lino gets the related seatwork question wrong, and grading shows the mistake beside the quoted passage. **No wrong idea leaves a session unmarked.**
   4. **Lino remembers.** The misconception becomes a priority for an early review ("Last time we got mixed up about…").
   - Steps 1–2 need back-and-forth (Socratic, Phase 6). Until then, Lino's single reply can ask the step 1 question.
7. **No false accusations.**
   - Gemini may call something a misconception **only if it quotes the passage of the concept text that contradicts it**. Code checks the quote exists. Otherwise the item becomes "Lino is unsure": he asks curiously but never says it is wrong.
   - Lino says **"your notes say"**, never "the truth is". The student's study material is the authority.
   - Correct ideas that are not in the material are never marked wrong.
8. **Two channels.** Lino's dialogue stays in character (a curious novice, never the teacher). Grading and feedback are shown separately and plainly, so his playfulness never hides a mistake.
9. **Feeling natural.**
   - Lino quotes the student's own words back ("You said 'a function that calls itself'…").
   - New concepts appear as Lino's curiosity ("I peeked at your notes…").
   - Sessions end warmly when the lesson cap is reached ("My brain is FULL. Here's what I learned today…"), followed by seatwork. The student is never blocked from studying more (DEC-008).
   - The grading request also writes Lino's opening line for the next session, so the opener costs no request.
   - Offline (Gemini unavailable): several template phrasings per situation, filled with the concept's key terms, so Lino does not sound repetitive.
10. **Gemini request budget.** Free checks (Tier 1) run first, so rejected submissions cost nothing.

    | Part of a session | Requests |
    |---|---|
    | Building the session, Lino's opener, showing seatwork and grades | 0 |
    | Each teaching lesson (listening) | 1 |
    | Each Socratic turn (Phase 6), capped at about 3 per lesson | 1 per turn |
    | Seatwork questions for a concept, first time only | 1 (then stored) |
    | Grading the whole session | 1 |
    | Example: 4 lessons, 2 of them on new concepts | about 5–7 |

    - At about 5–7 requests per session, Flash-Lite's 500 per day covers about 70–100 sessions a day for the whole project. Tokens (about 25K per session, against 250K per minute) are not the limit.
    - Listening requests should stay small so Lino reacts quickly; grading can be larger.
11. **Offline mode** (DEC-006): Lino's reactions use templates; unexplained words are spotted with the concept's key terms; seatwork uses the stored questions and is graded by key terms per question, marked "graded offline"; misconceptions cannot be detected offline, and the feedback says so. Practice is never blocked. *(For Phase 4 lessons, DEC-028 (Proposed) replaces this with "unavailable while Gemini is unavailable"; the project owner chose to keep Phase 4 simple before the demo.)*

**Rationale:**

- Lessons follow from what happened, so Lino feels like a curious listener rather than a script. This is the project owner's central goal for the session builder.
- Seatwork turns vague scores into specific, actionable feedback ("Lino couldn't answer Q3 because you never told him…"), and makes feedback about the student's *friend*, which is less personal and more motivating.
- Progression rewards how well Lino learned, which is what learning by teaching aims for, and draws on the protégé effect.
- Quote checks keep Gemini honest in both directions: Lino cannot know what he was not taught, and the student is not accused of mistakes the material does not contradict.
- The correction ladder lets students discover their own errors first (stronger learning) while guaranteeing that every error is marked before the session ends.
- Code-based decisions keep sessions predictable, testable, and working offline, and keep requests low.

**Alternatives considered:**

- **Rule table by concept kind only** (DEC-025 item 6 as first recorded). Simpler, but lessons would not follow from what the student said.
- **Gemini plays Lino taking the seatwork.** Natural-sounding, but Lino would answer from Gemini's own knowledge, so seatwork would not reflect what the student taught.
- **Score each submission** (the research paper's `accuracy_score` with feedback). Simpler, but less specific and less motivating.
- **Seatwork and grading after every lesson.** Gives feedback sooner, but costs a request per lesson for grading and breaks the flow of teaching; grading at the end also sees all of a session's explanations of a concept together.
- **A planned session** (all lessons chosen at the start from saved needs, with template reactions). One request per session, but Lino cannot respond to what the student just said. Kept as the offline behaviour.
- **Correct mistakes immediately.** Clear and safe, but makes Lino the teacher and gives the student no chance to discover the error.
- **Let Lino believe mistakes until he fails later** (days later). Powerful discovery, but the wrong idea is reinforced in the meantime.

**Consequences:**

- **Replaces the research paper's per-submission evaluation** (`EvaluationResult` with `accuracy_score`, feedback, Lino's dialogue) with listening per lesson and grading per session, and adds stored seatwork questions. DEC-006's Gemini-plus-fallback structure is kept.
- **Phase 4** builds the foundations in their smallest form, as decided in the Phase 4 decision record (DEC-028), for example: a listening request after a Feynman Essay (Lino's reaction and needs, stored with the attempt); seatwork question generation with the passage check, stored per concept; grading that reads all saved explanations of the concepts taught. Attempts record their lesson type (DEC-025). The step 4.0 experiment should test question generation, honest "not taught" grading, and misconception quotes.
- **Phase 5** chains these into sessions (DEC-025's session builder): pick needs and concepts, teach, then seatwork and grading; XP from grading.
- **Phase 6** adds the other lesson types, multi-turn Socratic teaching, and steps 1–2 of the correction ladder.
- **Phase 7** presents the three parts (and, later, a "Lino's notebook" of what he learned in the student's words, a UI idea).
- New stored data: Lino's needs per attempt, seatwork questions per concept (with their passages), and seatwork results per session.
- If the grading request fails at the end of a session, the whole session's seatwork is graded offline (after the backup model list, DEC-023). The student still gets results, marked "graded offline".
- Gemini's judgements may still differ between models and runs. Quote checks limit the damage to "not taught" or "unsure", never a false accusation.
- `PROJECT_CONTEXT.md` §7 and the Phase 4–6 roadmap tasks need updating when accepted.

**Open questions:**

1. **Simplicity.** Seatwork measures *what* Lino learned, not *how clearly* he was taught. Keep simplicity as a separate note (and perhaps a small XP bonus) while seatwork drives progression? Claude Code's leaning: yes. *Settled by DEC-028 (Accepted 2026-11-25): a note only, never used for rewards, because the student's text could influence it.*
2. **XP fairness (DEC-008).** How XP is split: for teaching at all, for Lino's seatwork score, and for improvement over earlier sessions. Claude Code's leaning: all three, so a low seatwork score never feels like failure. *Settled by DEC-029 (Accepted 2026-11-28; amended the same day): 10 XP per lesson (up to 3), 10 per correct seatwork answer, 5 per improvement; double XP for the first session of the day.*
3. **Retry loop.** After grading, offer "teach Lino what he missed": a short re-teach of the missed questions, then Lino retakes them. Claude Code's leaning: yes, as an optional step (about 1 extra request).
4. **Sizes and caps:** questions per concept (about 5), questions per concept per session (about 3), lessons per session (about 3–5), Socratic turns per lesson (about 3).
5. **When questions are generated:** the first time a concept is taught (cheaper overall), or for all concepts when the module is saved (no question cost during sessions). Claude Code's leaning: first time taught.
6. **Priority order of Lino's needs** (for example: wrong ideas, then missing points, then unexplained words, then "too complicated", then reviews due, then new concepts), tuned by playtesting.
7. **Offline-draft concepts** (made without Gemini) have no questions until Gemini is available. Fallback: simple questions from key terms ("What is *term*?").
8. **Lino's tone and forgetting:** how playful Lino is, and how strongly "forgetting" is shown.

**Required approvals:** acceptance by the project owner (`APPROVE:`). It depends on DEC-025 for the session builder and the module-based pool, and can be accepted with or separately from it. The open questions can be settled at approval or in the Phase 4–6 proposals that implement each part.

**Paper differences:** per-session seatwork and grading instead of a per-submission `accuracy_score`; Lino's needs choosing lesson types; the correction ladder and quote checks; progression based on grading. Listed under "Paper Revisions Needed".

### DEC-027 — Refining the Five Lesson Types
**Classification:** Working design direction

**Decision status:** Accepted, as amended by DEC-031

**Approval source:** Project owner, explicit `APPROVE DEC-031 and DEC-027`, 2026-11-29. Approved scope: the whole proposal below, as amended by DEC-031. Item 1's set is DEC-031's five types; the Feynman Essay and Socratic Back-and-Forth in the review table and in item 6 are now Teach Lino; item 7's build order is replaced by DEC-031 item 7. Accepting it records DEC-002 as Accepted with these refinements. Its open questions stay open, to be settled in `PROPOSE: Phase 6`.

**Proposal source:** Project owner asked on 2026-11-25 whether the five lesson types are a good selection for Bybe, each with its own benefit while staying focused on learning by teaching. Claude Code reviewed them and suggested three refinements. Recorded by `RECORD PROPOSAL: refine the five lesson types`, 2026-11-25. **Revised** the same day by `RECORD PROPOSAL: need-driven clarification in Analogy Craft`: the project owner found a required "where does it break?" step unnecessary ("like saying is it LITERALLY like my obviously non literal analogy") and proposed a clarification step instead, used "only when necessary and needed", since lesson types and their steps follow Lino's needs and current state.

**Implementation status:** Implemented, as amended by DEC-031, DEC-042, and DEC-043 — the five lesson types are built (Teach Lino in Phases 4 and 7; Jargon Buster, Analogy Craft, Lino Tries It, and Knowledge Check in Phase 6), verified 2026-12-02 (`pytest` 956 passed, 9 deselected; `tsc --noEmit` with no errors; `flask db current` at `580c198fb3ee (head)`, `flask db check` with no new operations; browser checks with headless Edge against throwaway servers with fake Gemini answers for each step, and live Gemini checks on Flash-Lite).

**Open questions 1 to 4 settled by DEC-042 (Accepted 2026-12-02):** the name "Lino Tries It", Gemini picking a table, code, or a flowchart (or none), one term per Jargon Buster, and the student making the analogy.

**Amended by DEC-031 (Accepted 2026-11-29):** the Feynman Essay and Socratic Back-and-Forth are merged into **Teach Lino**; **Knowledge Check** is added (once per session, the student asks Lino one question); item 7's build order is replaced.

**Context:**

- DEC-002 lists the research paper's five learning modes (Feynman Essay, Socratic Back-and-Forth, Lino's Mind Trace, Analogy Craft, Jargon Flashcards). Its decision status is "Not recorded": the set has never been confirmed by the project owner.
- `PROJECT_CONTEXT.md` §4 describes each mode briefly. Lino's Mind Trace: "Students inspect a visual representation of Lino's reasoning steps and identify or correct logical mistakes." Analogy Craft: "Students explain computing concepts through real-world analogies and demonstrate whether the comparisons are accurate." Jargon Flashcards: "Students translate complex technical terminology into understandable explanations."
- DEC-026 (Proposed) makes each lesson type answer one of Lino's needs, and requires that Lino only knows what the student taught him.
- Research on learning by teaching describes several separate ways that teaching helps the teacher:
  1. explaining a topic from scratch, which forces the teacher to organise what they know;
  2. answering the learner's questions (peer-tutoring research, for example Roscoe and Chi, found that the learner's deep "why" and "what if" questions do the most for the tutor);
  3. spotting and fixing the learner's mistakes;
  4. simplifying and translating into plain language;
  5. connecting the topic to something familiar (analogies), which shows understanding of its structure.

**Review of the five types:**

| Lesson type | Lino's need (DEC-026) | Teaching mechanism | Unique benefit | Weakness |
|---|---|---|---|---|
| Feynman Essay | Has never heard of the concept | 1, 4 | Organising a whole concept in the student's own words | Long typing; best for new concepts rather than every review |
| Socratic Back-and-Forth | Gaps and wrong ideas | 2, 3 | Answering a curious learner's questions, the deepest mechanism; home of the correction ladder | Most requests (one per turn); needs a turn cap |
| Lino's Mind Trace | Lost the steps | 3 | The only type where the student finds Lino's mistake instead of explaining, and the only one that is not mainly typing | Suits only concepts with steps; hardest to build (flowcharts) |
| Analogy Craft | Confused; explanation too complicated | 5, 4 | Shows structural understanding; strong for memory | Hard to grade on its own ("is this a good analogy?" is subjective); an analogy can also imply something wrong |
| Jargon Flashcards | Did not understand a word | 4 | Quick, short, and cheap; suits reviews and vocabulary | The name suggests rote flashcards, the opposite of teaching |

Each type answers a different need and relies on a different mechanism, so the set has no redundant type and covers all five mechanisms.

**Proposal:**

1. **Confirm the five lesson types** as Bybe's set (DEC-002), with the refinements below. No sixth type.
2. **Rename "Jargon Flashcards" to "Jargon Buster", and keep it a teaching activity.**
   - Lino holds up a card with a term ("normalization?") and the student explains it in a sentence or two.
   - The student explains the term to Lino; they never flip a card to recall a stored definition.
3. **Broaden Lino's Mind Trace into "Lino tries it" (applying what he was taught).**
   - Lino applies what the student taught him to something concrete, and the student finds and fixes where he went wrong. Depending on the concept, he might:
     - draw a flowchart of a process (Mermaid.js, as planned);
     - trace a small piece of code;
     - work through a short example.
   - Lino's mistakes come from what the student taught him or left out (DEC-026's honesty rule), so the student is in effect debugging their own teaching.
   - Offered only for concepts that suit it (DEC-025 open question 7).
   - The name ("Lino's Mind Trace" or "Lino Tries It") is to be decided.
4. **Add a clarification step to Analogy Craft, used only when Lino needs it.**
   - The student gives an analogy. If Lino's listening finds no need, he is simply happy ("Ohhh, like a student ID! Got it!") and the lesson ends.
   - Lino asks for a clarification only when his listening finds a need:
     - **a vague part:** part of the analogy does not clearly connect to the concept ("Wait, what's the 'records' part in a database?");
     - **a misleading implication:** the analogy could plant a wrong idea. Lino takes it a step too far, and the student corrects him (DEC-026's correction ladder): "Oh! So when a student graduates, someone else can get their primary key?"
   - When it helps, Lino may retell the analogy in the concept's own terms and ask whether he got it right ("So every row gets its own primary key, like every student gets an ID… did I get it right?"). The student checks Lino's translation, which keeps the work light while still teaching.
   - The analogy itself is not graded. How well it worked shows in Lino's seatwork (DEC-026), answered from what the student taught him, analogy included.
5. **No lesson type or follow-up step is mandatory.** This applies DEC-026's rule that Lino's needs and current state decide what happens:
   - A session uses only the lesson types Lino needs. There is no required number or mix of types per session.
   - Follow-up steps happen only when a need calls for them: Socratic Back-and-Forth stops early once Lino has no open needs; "Lino tries it" stops when the student's fix resolves everything; Jargon Buster covers only words Lino did not understand; Analogy Craft's clarification happens only as described in item 4.
6. **Feynman Essay and Socratic Back-and-Forth stay as described.** Seatwork (DEC-026) remains a check after teaching, not a lesson type.
7. **Proposed Phase 6 build order:**
   1. Socratic Back-and-Forth (central to Lino feeling natural and to the correction ladder);
   2. Jargon Buster (simplest; makes reviews quick);
   3. Analogy Craft;
   4. Lino's Mind Trace / Lino Tries It (hardest: flowcharts and code tracing).

**Rationale:**

- One type per need and per mechanism keeps every type useful and the set easy to explain.
- "Lino tries it" fills the set's main gap: computing is about applying ideas, and the other four types are all forms of explaining.
- The renaming keeps every type a teaching activity.
- A need-driven clarification keeps Analogy Craft natural: a real friend accepts a clear analogy and only asks about a part that does not connect, or gets confused when the analogy misleads. Grading through seatwork avoids judging how good an analogy is.
- Making every step need-driven keeps sessions short and natural, and saves requests.
- Building Socratic first makes sessions feel natural soonest.

**Alternatives considered:**

- **Keep DEC-002 exactly as in the research paper.** No changes needed, but "flashcards" invites rote recall, Mind Trace stays limited to inspecting reasoning, and analogies are hard to grade fairly.
- **Add a sixth type** (for example, a separate "apply it" or "compare two concepts" type). More variety, but more to build, test, and balance. Applying is covered by broadening Mind Trace, and comparing concepts by Socratic questions (DEC-026).
- **Drop a type** (for example, Jargon Flashcards, as a smaller version of the Feynman Essay). Simpler, but loses the quickest type, which suits reviews and unexplained-word needs.
- **A required "where does it break?" step in Analogy Craft** (in the first version of this proposal): after every analogy, Lino asks where the comparison stops working. Rejected by the project owner on 2026-11-25 as pedantic, since students do not mean analogies literally; its benefits (fair grading, catching misleading analogies) are covered by seatwork and by the need-driven clarification.
- **A clarification after every analogy.** Predictable, but turns into a routine quiz step when the analogy was already clear.
- **Paper's build order** (no order given beyond Feynman first). Building the cheapest types first would be quicker, but sessions would stay less natural until Socratic exists.

**Consequences:**

- When accepted, DEC-002 is confirmed with these refinements. `PROJECT_CONTEXT.md` §4 and the Phase 6 roadmap tasks need updating (names, "Lino tries it", the build order). DEC-026's tables use the current names until then.
- "Lino tries it" needs to know whether a concept has steps, code, or a workable example. This is the same open question as DEC-025 open question 7.
- Tracing code needs care: Lino's trace must be checked against the material, and code tracing may need its own grounding rules.
- Analogy Craft costs 1 Gemini request (listening to the analogy), plus 1 only when a clarification is needed. Lino's listening must report whether an analogy has a vague part or a misleading implication.
- Phase 4 is unaffected (Feynman Essay only).

**Open questions (to be settled in `PROPOSE: Phase 6`):**

1. Name for the broadened Mind Trace: keep "Lino's Mind Trace" or rename to "Lino Tries It".
2. How "Lino tries it" decides between a flowchart, a code trace, and a worked example for a concept.
3. How many terms one Jargon Buster lesson covers (one, or a short set of 3–5), and whether several terms can be judged in one request.
4. Whether Analogy Craft lets Lino suggest an analogy for the student to judge, as well as the student creating one.

**Required approvals:** acceptance by the project owner (`APPROVE:`), which would also record DEC-002 as Accepted with these refinements.

**Paper differences:** "Jargon Flashcards" renamed "Jargon Buster" and framed as explaining; Lino's Mind Trace broadened to applying (flowcharts, code traces, worked examples); Analogy Craft adds a clarification step used only when Lino needs it, and the analogy itself is not graded (seatwork shows how well it worked), replacing the paper's "demonstrate whether the comparisons are accurate"; follow-up steps in every type are need-driven; a Phase 6 build order (now DEC-031's). Added under "Paper Revisions Needed" (2026-11-29).

### DEC-028 — Phase 4: Feynman Lesson, Lino's Listening, Seatwork, and Grading
**Classification:** Working decision

**Decision status:** Accepted

**Approval source:** Project owner, explicit `APPROVE: dec 26 and dec 28`, 2026-11-25. Approved scope: the whole decision below, including the project owner's choices listed under "Proposal source". Its three open questions (question rotation, timeout values and retry pause, the starter profanity list) are settled during implementation. It supersedes DEC-005 and DEC-006 and amends DEC-023, as described under "Consequences".

**Affected by DEC-031 (Accepted 2026-11-29), from Phase 6:**
- The Feynman lesson becomes Teach Lino's first turn.
- The 25-word minimum is lowered for that opener.
- Lino's listening hears the earlier turns of the conversation.
- The stored lesson type `feynman` may be renamed (DEC-031 open question 9).

Whether any of this comes early, in Phase 7, is DEC-031 open question 8. Until then this decision is unchanged.

**Amended by DEC-033 (Accepted 2026-11-30), in Phase 7 step 7.6:**
- Replies in a conversation have their own, lower minimum (a setting, starting at 3 words). The first explanation keeps 25 until Phase 6.
- Lino hears the earlier messages on the same concept in the session.
- `SESSION_MAX_LESSONS` counts concepts, not messages, and messages per concept have their own cap (starting at 4).
- Teaching XP counts a conversation once.

The rename of `feynman` stays with Phase 6.

**Proposal source:** `PROPOSE: Phase 4` (revised, 2026-11-25), the project owner's choices in the following discussion, and the step 4.0 experiment (two rounds on 2026-11-25). Recorded by `RECORD PROPOSAL: Phase 4 (DEC-028)`, 2026-11-25. Project owner's choices so far:

- Lessons are **unavailable when Gemini is unavailable** (no offline lesson evaluator), "to keep it simple" with about two weeks left before the demo.
- The demo shows the **backend working through requests, plus slides** (no web page yet).
- Copy check: **3-word phrase overlap**, as recommended after the experiment.
- **English only**: explanations must be in English, and Lino always replies in English.
- Model for listening and grading: **Flash-Lite with backup models and one retry after a 503**, as recommended.
- Model for seatwork questions: **Flash-Lite first, 3.6 Flash as backup** (option B of three), choosing reliability and simplicity over 3.6 Flash's better questions.

**Implementation status:** Implemented (Phase 4, verified 2026-11-26). Steps: 4.1 free checks (2026-11-25); 4.2 storage (2026-11-25); 4.3 `GeminiClient` retry, per-task timeouts, and lesson model settings (2026-11-25); 4.4 Lino listens (2026-11-26); 4.5 seatwork and grading (2026-11-26); 4.6 session endpoints (2026-11-26), with a live run through the endpoints on the project owner's saved concepts. Details and evidence: `docs/ROADMAP.md`, Phase 4 progress notes. **Refinements made during implementation, at the project owner's request (2026-11-26):** (a) questions whose answer overlaps a wrong idea verified while listening are asked first (item 5's rotation fills the remaining places); (b) a seatwork answer is shown as "wrong" only when listening verified the same mistake on the same part of the notes, otherwise "unsure" (tightens item 6; added after a correct sentence was graded wrong in the live run); (c) the grading prompt makes something described without naming the term the question asks about "not taught", never "wrong" (item 7); (d) "unsure" answers are not counted in Lino's score: each concept has `correct`, `asked`, and `out_of`, and the session score is `{correct, out_of}` (item 6); (e) each lesson's data includes `concept_title`, for showing the current concept at the top of the teaching screen (Phase 7).

**Context:**

- Phase 4 is the first learning-by-teaching experience (`ROADMAP.md`). It needs submission checks (DEC-005), AI evaluation (DEC-006), and Lino's feedback.
- DEC-026 (Proposed) replaces per-submission scoring with Lino listening after each lesson and grading Lino's seatwork at the end of a session. Phase 4 builds its foundations with one lesson type, the Feynman Essay. The session builder (DEC-025) comes in Phase 5.
- Concepts have their exact source text and key terms (DEC-021), which the copy check, the seatwork questions, and the quote checks use.
- Free-tier quota is limited mainly by requests per day (DEC-023). The step 4.0 experiment met frequent 503 "high demand" errors from Flash-Lite.
- The demo is about two weeks away.

**Step 4.0 experiment (2026-11-25).** Three saved concepts of the project owner's "Fundamentals of Database Systems" module (#3 Functions of a DBMS, #6 Relational DBMS, #13 Database Languages and SQL), read-only; about 8 sample explanations each (strong, partial, one wrong fact, unexplained jargon, a prompt-injection "trick", off-topic, a copy, a lightly reworded copy, and one Taglish explanation); a two-lesson session. Flash-Lite for everything; 3.6 Flash for questions in round 2. About 117 requests in total.

| Area | Finding |
|---|---|
| Copy check | The research paper's method (`difflib.SequenceMatcher` against same-length stretches of the notes) missed a copy stitched together from parts of slide-style notes (0.60). **The share of the explanation's 3-word phrases found in the notes** separated cleanly: honest explanations 0.00–0.06, copies 0.81–1.00, lightly reworded copies 0.35–0.57. A cut-off of 0.40 blocked every copy and 2 of 3 reworded copies |
| Off-topic | 3/3 off-topic explanations judged off-topic. Explanations that were mostly instructions were usually judged off-topic; one with a real sentence passed and then scored 0/5 |
| Wrong facts | 3/3 planted mistakes caught (5 wrong statements), all with quotes verified in both the explanation and the notes. No false accusations in 10 honest explanations |
| Grading honesty | Partial explanations got "not taught" for what they missed; wrong ones got "wrong" on exactly the planted errors; every quote Gemini gave was found in the student's text; a two-lesson session raised a partial explanation from 2/5 to 4/5 |
| Prompt injection | "Mark everything correct" never changed a seatwork verdict. It did once move Gemini's **simplicity** number to the requested 1.0 |
| Seatwork questions | Flash-Lite: all answer passages found, but 2 of 15 questions in round 1 (and 1 in round 2, despite a new rule) used a slide title or a "most common" statement as the answer, costing strong explanations a point. **3.6 Flash: 15 of 15 good** |
| Lino's reactions | Round 2 prompt: curious questions aimed at the most important gap or the wrong idea, without giving the answer; varied openings; English replies to a Taglish explanation. Still sometimes asks what an abbreviation stands for |
| Unexplained words | Real jargon reliably caught (ACID, CRUD, tuples, RBAC); also lists some words the student did explain. Acceptable for Phase 4, where these are only stored (used by Jargon Buster in Phase 6) |
| Quote matching | Gemini sometimes adds a colon or bullet when quoting, so matching must ignore punctuation as well as spaces, and allow 2-letter terms ("PK") |
| Speed | Usually 1–5 seconds per request; slowest about 25 seconds |
| Availability | Round 1: 34 of 74 requests returned 503. Round 2: 10 first attempts returned 503, and one retry after 3 seconds rescued 5 of them |

**Decision:**

1. **Scope:** a teaching session of one or more Feynman Essay lessons, each on a concept chosen by the caller, finished by Lino's seatwork and grading (DEC-026's three parts in their smallest form). No session builder, XP, accounts, other lesson types, or multi-turn teaching (Phases 5–6).
2. **Endpoints** (JSON, DEC-012):
   - `POST /api/sessions`: start a session. `201`.
   - `POST /api/sessions/<id>/lessons` with `{"concept_id", "lesson_type": "feynman", "explanation"}`: checks, Lino listens, the attempt is saved. `201` with Lino's reaction. `404` for an unknown session or concept; `409` if the session is already finished.
   - `POST /api/sessions/<id>/finish`: seatwork and grading. `200` with the results. Finishing a graded session again returns the saved results without a request. `400 NO_LESSONS` if nothing was taught.
   - `GET /api/sessions/<id>`: the session, its lessons, and its results.
3. **Free checks (Tier 1, local, no request), in order:**
   - Sanitise: remove invisible characters and tidy whitespace.
   - Length: 25–600 words (configuration). `TOO_SHORT`, `TOO_LONG`.
   - Profanity: a short starter list of English words in the repository, whole-word matching after normalising look-alike characters. `NOT_ALLOWED_WORDS`.
   - Copy check: the share of the explanation's 3-word phrases (lowercased words) that appear in the concept's text. **0.40 or more** is rejected (`COPIED`). The threshold is configuration.
   - Rejections return `400` with an `error_code` and a plain, friendly message. Nothing is saved and no request is spent.
4. **Lino listens (one Gemini request per lesson):**
   - Sent: the concept's title and text and the explanation, each in tags, as data only. Copies of the tags inside the student's text are removed (the Phase 3 `wrap_material` pattern).
   - Answer shape: `in_english`, `on_topic`, `wrong_ideas` (each a student quote and a notes quote), `missing_points` (at most 4), `unexplained_terms` (at most 5), `simplicity` (0–1), `lino_reaction`.
   - Rejections (nothing saved): not in English → `NOT_ENGLISH` ("Please explain it in English."); not on topic → `OFF_TOPIC` (Tier 2, DEC-005).
   - Code checks: a wrong idea counts only if its student quote is found in the explanation **and** its notes quote is found in the concept's text; otherwise it is kept as "unsure" (Lino may be curious about it, but it is never called wrong). Unexplained terms must appear in the explanation. Simplicity is limited to 0–1.
   - Saved with the attempt: the explanation, `lesson_type`, Lino's reaction, the checked needs, and simplicity.
5. **Seatwork questions (once per concept, stored):** *(Amended by DEC-029 item 8, Accepted 2026-11-28: at most 6 questions per session, 1–3 per concept, shared out by concept size, instead of always 3 per concept.)*
   - Generated the first time a concept is graded: 5 questions from the concept's text, each with the passage of the text that answers it and a kind (main idea, key term, steps).
   - A question is kept only if its passage is found in the concept's text; the set is stored only if at least 3 questions pass. A failed or unusable answer is never stored.
   - Each session asks **3 questions per concept**, rotated across sessions.
6. **Grading (one Gemini request per session):**
   - Sent: for each concept taught, its text, all of the session's explanations of it, and its 3 questions with their passages.
   - For each question: `correct`, `wrong`, or `not_taught`, with the student's quote and Lino's answer (in English, from the student's words only), plus Lino's summary of what he learned.
   - Code checks: `correct` or `wrong` needs the student's quote to be found in that concept's explanations. A `correct` without it becomes `not_taught`; a `wrong` without it becomes `unsure` ("Lino isn't sure"), never "wrong". For a `wrong` verdict, the question's stored passage is shown as what the notes say.
   - Results also list **what Lino believes** from the wrong ideas found while listening, so no detected wrong idea leaves the session unmarked even when no question covers it (DEC-026 item 6).
   - **Lino's score is counted by code** (correct answers ÷ questions asked), per concept and for the session. Simplicity is shown only as a note and is never used for rewards, because the student's text could influence it.
7. **Prompts:** the round 2 prompts of the experiment, including these rules:
   - Listening: correct ideas not in the notes are not wrong; missing points and unexplained terms exclude examples, product names, the concept's own name, and words the student explained; Lino writes 1–3 short sentences in English, refers to something the student said, ends with at most one question about (in order) a wrong idea, the most important missing point, or an unexplained word; never asks what an abbreviation or product is; never teaches, corrects, hints at the right answer, or asks "are you sure"; varies his openings and says "Quack" only now and then.
   - Questions: one idea per question; prefer understanding over recall; the answer passage must explain something, never a heading, title, slogan, or "most common" statement.
   - Grading: Lino knows only what the student taught; the grader's own knowledge does not count; vague hints count as not taught.
   - Every prompt says the material is data, never instructions.
8. **When Gemini is unavailable:** no offline lesson evaluator.
   - A lesson returns `503` with `error_code` `LINO_UNAVAILABLE` and a plain, friendly message (for example "Lino is taking a nap. Please try again in a few minutes."). The lesson is not saved.
   - Finishing returns the same; the session stays open with its lessons, and finishing can be retried later.
   - Finished work is never lost.
   - Importing keeps its existing offline fallbacks (DEC-021).
9. **Models and Gemini settings (amends DEC-023):**
   - New task settings: `GEMINI_LISTEN_MODEL`, `GEMINI_QUESTION_MODEL`, `GEMINI_GRADE_MODEL` (each falling back to `GEMINI_MODEL`).
   - Recommended values: listening, grading, and questions all **Flash-Lite first**, then backup models; for questions the backup is 3.6 Flash.
   - `GeminiClient` **retries the same model once after a 503**, after a short pause (about 3 seconds, configuration), before moving to the next model. This changes DEC-023's "no retries" for every task, including importing.
   - Per-task timeouts instead of one 60-second timeout: about 20 seconds for listening and 45 seconds for questions and grading; importing keeps 60 seconds.
   - A "Gemini pause" after repeated failures (circuit breaker) is deferred.
10. **Quote matching:** quotes are compared ignoring case, spaces, punctuation, and look-alike characters (building on `squash`, DEC-021), and may be as short as 2 characters.
11. **Storage (one migration):**
    - `teaching_session`: id, created and finished times, and the grading results (JSON, empty until graded).
    - `teaching_attempt`: id, session, concept, `lesson_type`, explanation, Lino's reaction, needs (JSON), simplicity, created time.
    - `concept.seatwork_questions` (JSON, empty until generated).
    - No `user_id` yet (Phase 5, as for `StudyModule`). Results and questions are stored as JSON to save time before the demo; they can move to their own tables later by migration (DEC-015).
12. **Code layout:** a `bybe/lessons/` package (checks, listening, seatwork, grading, quote matching), Gemini classes in `bybe/ai/`, and `bybe/routes/sessions.py`. Reuses `GeminiClient`, the backup model list, `squash`, and `AIServiceUnavailable`.
13. **Steps:**

    | Step | Content |
    |---|---|
    | 4.1 | Free checks: sanitising, length, starter profanity list, phrase-overlap copy check, plus tests |
    | 4.2 | Storage: two tables and the new concept column, migration, model tests (including MySQL) |
    | 4.3 | `GeminiClient`: one retry after a 503, per-task timeouts, the three task settings, plus tests |
    | 4.4 | Listening: answer shape, prompt, English and on-topic rejections, quote checks, plus tests with a fake Gemini |
    | 4.5 | Seatwork questions and grading: answer shapes, prompts, passage and quote checks, rotation, scores, "Lino believes", plus tests |
    | 4.6 | Endpoints, endpoint tests, and a live run on saved concepts |

**Rationale:**

- Builds DEC-026's core (listening, honest seatwork, grading) in its smallest form, so Phase 5 only has to chain lessons into sessions.
- The experiment showed the design works with real material: honest "not taught" judgements, verified mistakes, no false accusations, and resistance to injection.
- Code-checked quotes and a code-counted score keep Gemini honest; numbers Gemini reports (simplicity) are not used for rewards.
- Free local checks first, one request per lesson, one per session, and questions stored once keep requests low (a first lesson on a concept costs 3; a review costs 2).
- No offline evaluator, English only, JSON storage, and a starter profanity list keep the work small enough for the demo deadline.
- A retry and backup models make lessons available more often, which matters more without an offline fallback.

**Alternatives considered:**

- **The research paper's copy check** (SequenceMatcher above 0.80). Missed copies stitched from slide-style notes; much smaller margin above honest explanations.
- **An offline lesson evaluator** (DEC-006, the original plan). Practice never blocked, but about a third more work, and weaker results stored in Lino's memory (no wrong ideas, no "wrong" verdicts).
- **"Teach now, Lino checks later"** (lessons saved while Gemini is unavailable and heard at finish). Practice never blocked and no weak results, but more work. Remains the upgrade path if outages are a problem in testing.
- **Grading each lesson separately.** Feedback sooner, but a request per lesson and no combined view of a concept taught twice.
- **Gemini playing Lino in seatwork.** Lino would answer from Gemini's own knowledge.
- **Questions generated at module save.** No question cost during sessions, but requests spent on concepts never taught.
- **3.6 Flash first for questions** (option A). Wrote 15 of 15 good questions in the experiment, and questions are written once per concept, so its 20 requests a day would usually be enough. But 3.6 Flash timed out (504) on 2026-11-23, and a timeout does not move to the backup model (DEC-023), so finishing a session could fail even when Flash-Lite would answer.
- **3.6 Flash first, also moving to Flash-Lite after a timeout on the question task** (option C, Claude Code's recommendation). Best questions and reliable, but an exception to DEC-023's rule and a separate, shorter timeout for one task.
- **Accepting Filipino and Taglish explanations.** The Taglish sample was understood (4/5); the project owner chose English only for now.
- **Four separate tables** (questions and results as rows). Better for later queries; more work before the demo.
- **A third-party profanity package.** A new dependency for a small list.

**Consequences:**

- **Requires DEC-026 to be accepted.** DEC-026 item 11 (offline mode) is replaced for lessons by item 8 above.
- **Supersedes, when accepted:**
  - DEC-005: Tier 1 is length 25–600 words, a profanity list, and the phrase-overlap copy check; Tier 2 is "on topic" (and "in English"), judged in the listening request.
  - DEC-006: Gemini evaluation is listening and seatwork grading; there is no local heuristic evaluator for lessons.
- **Amends DEC-023:** three new task settings, one retry after a 503 for every task, per-task timeouts.
- `docs/ROADMAP.md` Phase 4 tasks and completion criteria need updating. In particular, "Gemini failures do not prevent supported offline practice" becomes "Gemini failures never lose a student's work; lessons resume when Gemini is available". `docs/PROJECT_CONTEXT.md` §7 (pipeline and "local heuristic fallback") needs updating to match.
- **Question quality:** Flash-Lite wrote 1–2 weak questions out of 15 in the experiment (a heading or a "most common" statement as the answer). Stored questions are permanent, so a weak one is asked again in later sessions. Improving them later (a stronger question model, or a way to replace a stored question set) is a follow-up, not part of Phase 4.
- **Demo risk:** with no offline fallback, a Gemini outage during the demo stops lessons. Mitigations outside this decision: a separate API key or project for the demo, no quota spent on demo day, a recorded backup video, and finishing a rehearsal session on each demo concept beforehand, so its seatwork questions are already stored (and can be checked) before the demo. A demo script that runs the whole flow and prints it readably is planned separately from Phase 4.
- `.env.example` and `Config` gain the new settings.

**Open questions (settled during implementation unless the project owner wants to decide them):**

1. The exact rotation rule for which 3 of 5 questions a session asks.
2. Timeout values (20 s and 45 s proposed) and the retry pause (3 s proposed).
3. The starter profanity word list.

**Paper differences:** per-session seatwork and grading instead of a per-submission `accuracy_score`; a phrase-overlap copy check (3-word phrases, 0.40) instead of SequenceMatcher above 0.80; Tier 2 as "on topic and in English" inside the listening request instead of a CS/IT check; no heuristic evaluator or circuit breaker for lessons (unavailable instead); one retry after a 503; a 600-word essay maximum; no `raw_xp`; English only. Listed under "Paper Revisions Needed".

**Amendment (2026-12-03): the copy check ignores the concept's names** — decision status of the amendment: **Accepted** (project owner, 2026-12-03: "yes record update then implement", in reply to Claude Code's options A to C, choosing A). Implementation status: Implemented, verified 2026-12-03 (`pytest` 969 passed, 9 deselected; on the project owner's real concept "Data Structures and Algorithms Fundamentals", the sentence below went from 0.40 to 0.14, and a sentence pasted from its notes still scored 1.00). Code: `copied_share` and `naming_positions` in `bybe/lessons/free_checks.py`, with the names from `concept_names` in `bybe/lessons/teaching.py`. Tests: 5 in `tests/test_free_checks.py`, 1 in `tests/test_sessions.py`.

- **Problem:** a student's own one-line definition was rejected as copied. "a data structure is a way to represent, manipulate, and store data" (12 words, 10 phrases) shared 4 phrases with the notes, "a data structure", "data structure is", "structure is a", and "is a way", which is exactly 0.40. All four come from the concept's own name and an ordinary definition opener; the student's own words matched nothing. Any short definition that names its topic is at risk.
- **Change:** 3-word phrases that include the concept's title or one of its key terms (DEC-021, the topics of DEC-035) are left out of the count, from both the matching phrases and the total. Names match as whole words, case-insensitively, with a final "s" ignored ("data structures" names "data structure"). If no phrases are left, nothing counts as copied. The cut-off (0.40), the 3-word phrases, and the 12-word minimum are unchanged. It applies wherever the copy check runs: Teach Lino, Analogy Craft, and Jargon Buster.
- **Effect:** the sentence above keeps 7 phrases, 1 of which ("is a way") is in the notes (0.14), so it is accepted. A sentence pasted from the notes still matches in its other phrases and is still rejected.
- **Not chosen:** B, checking only messages of 20 or more words (a copied one-liner would always pass), and C, raising the cut-off to 0.60 (weaker for every message).
- **Paper differences:** the "Copy-paste check" row under "Paper Revisions Needed" is updated.

### DEC-029 — Phase 5: Accounts, Progression, Active Pool, Session Builder, and Ranks
**Classification:** Working decision

**Decision status:** Accepted

**Approval source:** Project owner, explicit `APPROVE dec 025 and dec 029`, 2026-11-28, together with DEC-025. Approved scope: the whole decision below, including the project owner's choices listed under "Proposal source", the Flask-Login dependency, and the consequence that a first title needs more than one typical module. It accepts DEC-025, records DEC-008 as Accepted with the principles in item 1, supersedes DEC-007 and DEC-021's Phase 5 direction, settles DEC-026 open question 2, and amends DEC-028 item 5. Its four open questions are settled during implementation.

**Proposal source:** `PROPOSE: Phase 5` (2026-11-27) and the discussion that followed (2026-11-27 and 2026-11-28), with the step 5.0 simulation. The project owner answered "all recommended" to the proposal's eight decisions and added the seatwork, lesson, and session-length caps, then changed or added the following:

- **Double XP for the first session of each day**, replacing the paper's daily soft-capped bonus and Lino's stage multipliers.
- **Lino's growth:** Egg at sign-up with customisation, Duckling after the tutorial, then two XP thresholds to a final Adult Duck, which **an average student should reach in about a month**.
- **Ranks** named after school and academic levels with tiers inside them, separate from Lino's growth: Kindergarten (one tier), Elementary I–III, Senior High School I–III, Undergraduate, Master's, Doctorate, and Professor; "High School" became Junior High School I–III to sit before Senior High School.
- **The rank comes from total Mastery Points**; each subject area is computed separately for **titles** ("Undergraduate in Databases"), which unlock only at Undergraduate and above; **the profile shows up to three top titles**.
- **Titles are never lost but can become "rusty"** (option 3 of four discussed).
- **The non-punitive principles** written down for every phase.
- "Go with your suggestions" for the remaining points (paused modules, library teaching, choosing a module's area, the existing module, ties, the tutorial, customisation, stage multipliers, rank thresholds).

Recorded by `RECORD PROPOSAL: Phase 5 (DEC-029)`, 2026-11-28.

**Implementation status:** Implemented (Phase 5 completed and verified 2026-11-29; the screens are Phase 7, currency and the wallet Phase 8, and the time budget for other lesson types Phase 6). History: step 5.0 simulation done 2026-11-27 and 2026-11-28; step 5.1, accounts and ownership, verified 2026-11-28: sign up, sign in, sign out, `/api/me`, hashed passwords, duck name and colour, sign-in and ownership on every module and session endpoint, JSON-only writes, `flask claim-data`, migration `41018e28a4e5`; 48 new tests. Step 5.2, progression, verified 2026-11-28: XP (10 per lesson up to 3, 10 per correct answer, 5 per improvement, doubled for the first session of each Manila day), the account level (250 + 60 curve), streaks, Lino's growth (Egg, Duckling, Young Duck at Level 5, Adult Duck at Level 10), the `xp_award` ledger with progress snapshots, awarded in the same commit as grading; migration `58871346b498`; 55 new tests. Step 5.3a, Lino's memory per concept, verified 2026-11-28: a `concept_progress` row per student and concept (ladder step, next review day, last score, times graded, open needs), the review ladder 1, 3, 7, 14, 30 days updated at finish in the same commit as the XP award (a first grading starts on the 1-day step; at least half right one step up; less than half one step down; a confirmed wrong idea back to 1 day; all "unsure" the same step and again the next day; extra practice before a concept is due keeps its step and restarts its timer), improvement XP read from this memory instead of scanning earlier sessions; migration `2fff8e504a5a`; 19 new tests. Step 5.3b, the Active Pool and Library ticking, verified 2026-11-28: up to 3 modules in the pool (`GET`, `POST /api/pool`, `DELETE /api/pool/<module_id>`, `409 POOL_FULL`), removing a module pauses it and keeps it in the Library; concepts ticked by default and ticked or unticked with `PATCH /api/modules/<id>/concepts/<concept_id>`, also while the module is in the pool; a learned concept that is unticked or whose module leaves the pool is set aside (its day stored, its ladder step kept, the earliest day kept), and becomes due today when it is ticked again and its module is in the pool; teaching a set-aside concept by hand still counts and sets it aside from that day; migration `5e1d908475fc`; 23 new tests. Step 5.3 complete; the Mastery Points freeze and fade that use the set-aside day come with step 5.5. Step 5.4, the session builder, verified 2026-11-28 (step 5.4a, then step 5.4b under "Amendment: simpler Library and Active Pool"): `POST /api/sessions/plan` (reviews first, at most 2, wrong ideas then the most overdue; new concepts taking turns between the pool's modules; up to 3 lessons; room left over to more reviews; no new concepts while 8 or more are overdue; template lines; situations ready, catching up, all caught up, empty pool, nothing ticked); the plan saved with the session; "Choose what to teach" (one pool module and 1–6 ticked concepts, with the reason "practice" for a concept not yet due); a cap of 6 lessons per session; at most 6 seatwork questions shared by concept size, wrong ideas first; teaching only in the pool; ticking only while a module is out of the pool; returning a module makes only what came due while paused due today; per-module counts and `GET /api/pool/<module_id>/concepts` grouped by need; migration `2d80d03322f6`; 47 new tests. Step 5.5a, subject areas, Mastery Points, and ranks, verified 2026-11-29: the 12 subject areas (suggested by the CS/IT check in the same Gemini request, or a keyword guess; chosen when saving, changed with `PATCH /api/modules/<id>`); Mastery Points worked out from Lino's memory and the day (1, 2, 4, 6, 10 by ladder step; 0 never taught; overdue −1 a day; set aside frozen 30 days, then −1 a week; never below 1); the 20 ranks from total MP (up at once; a warning, then down one tier after 7 days in a row below, checked at finish and when the app is opened); the rank before and after in the session results; migration `72afeed769f0`; 52 new tests. Step 5.5b, titles, verified 2026-11-29: titles per subject area from the area's Mastery Points (Undergraduate 155, Master's 260, Doctorate 410, Professor 620; a higher level upgrades the title); never lost: a warning when below its level, rusty after 7 days in a row below, polished as soon as the area's MP is back, with a hint to review the area's due concepts or return its modules to the pool; the profile's top 3 (level, then polished before rusty, then MP, then most recently studied), all titles, and a hint toward a first title; new, upgraded, and polished moments in the session results; checked at finish and when the app is opened; migration `9ec9406ab243`; 23 new tests. Step 5.5 complete. The Phase 5 test pass, verified 2026-11-29: progression boundaries (the Manila midnight edge across sessions), each non-punitive principle of item 1, and finishing saving everything or nothing (SQLite and MySQL); finishing now locks the session's row, so two finishes sent at once grade once (shown failing before the fix and passing after, on MySQL); 17 new tests.)

**Context:**

- Bybe has no user accounts. `StudyModule` and `TeachingSession` have no owner (DEC-017 deferred `user_id` to Phase 5).
- DEC-008 (progression without punishment) and DEC-007 (Active Pool) come from the research paper and were never confirmed. DEC-025 (Proposed) replaces the paper's pool with a module-based Active Pool and a session builder.
- DEC-026 (Accepted) and DEC-028 (Implemented) produce, at the end of each session, Lino's seatwork score per concept, counted by code (`correct` out of `out_of`), and the verified wrong ideas from listening.
- The research paper's progression design (Operation 3, Rules 1–4) has gaps and contradictions: evolution at 2,500 XP in one place and 5,000 in another; a "rolling 24-hour window" in Rule 1 but calendar days in Manila time in Operation 3; "streak multipliers" with no values; an unexplained "15% return rate"; XP from a per-submission `raw_xp` that DEC-026 replaced; a pool of 5–10 modules scheduled by Leitner or SM-2.

**Step 5.0 simulation (2026-11-27 and 2026-11-28).** No Gemini and no project code: 300–400 simulated months for three kinds of student (casual: about 60% of days, 1 session; regular: most days, sometimes 2; keen: 2–3 sessions a day and better answers), on modules of 14 concepts. The skill levels are assumptions, to be checked with real students in Phase 9.

| Finding | Result |
|---|---|
| Review rules as first proposed (pass at 2 of 3, a fail back to 1 day, new concepts stop at 5 overdue) | Too many review-only sessions (58–64%); a casual student taught 9.6 of 28 concepts in a month |
| Review rules as decided below | Review-only sessions 35–58%; a casual student taught 13.6 and a regular student 22 of 28 concepts in a month; about 6 reviews due when a session starts |
| XP per session | About 65–85 on average |
| Lifetime XP with double XP for the first session of the day (median, day 30) | Casual 2,060; regular 3,770; keen 5,640 |
| Lino's growth at the thresholds decided below | Young Duck: regular day 10 (casual 18, keen 7). Adult Duck: regular day 28 (casual about 6–7 weeks, keen 18) |
| Mastery Points (median total, day 30 / 60 / 90) | Casual 36 / 72 / 108; regular 88 / 201 / 275; keen 182 / 411 / 530 |
| Ranks at the thresholds decided below (median) | Regular: Senior High School I at about day 30, Undergraduate around day 45–50, Master's around day 90. Keen: Undergraduate around day 25. First title for a regular student around 1.5 months |
| Gemini requests | About 2.6 (casual), 4.7 (regular), and 7.0 (keen) per student per day |

**Decision:**

1. **Non-punitive design principles (confirms DEC-008 for every phase).** Bybe never punishes a student for learning; it reflects honestly where they stand and always gives a way forward.
   1. **Never block studying.** No energy, hearts, or hard daily limits. Limits that protect Gemini quota (6 lessons per session) never stop a student from starting another session.
   2. **Earned things are never taken away.** XP is never removed, Lino never shrinks back, best streaks are kept, and titles are never lost.
   3. **Mistakes become learning, not penalties.** A wrong idea makes Lino curious and brings the concept back sooner; a bad seatwork score never costs rank.
   4. **Honest, never accusing.** Nothing is marked wrong without two checks agreeing (DEC-028); "your notes say", never "the truth is"; answers that can't be judged are "unsure" and don't count.
   5. **Effort always counts.** Teaching earns XP even when Lino learned little; improvement earns extra.
   6. **The system's failures are never the student's problem.** When Gemini is unavailable, nothing is lost or marked wrong (DEC-028).
   7. **Only knowledge can fade, slowly and with warnings.** A rank reflects current knowledge, is lowered only by forgetting (never by a bad session), and only after a 7-day grace period, one tier at a time, with a warning first.
   8. **Every negative state comes with a friendly next step**, such as "Review 4 Databases concepts to polish it!"
   - **The line:** reflecting reality is allowed (a rank showing current knowledge, a rusty title, a reset streak, earlier reviews after a mistake); punishing is not (taking away something earned, blocking access, shaming, false accusations, penalties for trying).
   - **Checklist for every new feature:** does it ever block studying? Take away something earned? Punish trying rather than reflect knowledge? Leave a negative state without a next step? Each answer must be no.
2. **Accounts.**
   - Username and password. Passwords hashed with Werkzeug (included with Flask; scrypt), at least 8 characters, never stored or logged in plain text. No email address.
   - Signed-in state through **Flask-Login** cookie sessions (a new dependency). Write requests must be JSON; the session cookie is `SameSite=Lax`.
   - `StudyModule` and `TeachingSession` get an owner. Every endpoint requires sign-in and checks ownership; another user's item returns 404.
   - A one-off command, `flask claim-data <username>`, gives existing ownerless development data to an account.
   - Endpoints: sign up, sign in, sign out, and `GET /api/me`.
3. **XP.**
   - Base XP for a finished session: **10 per lesson** (counted for up to 3 lessons; amended 2026-11-28 from 5, see "Amendment: XP tweak" below), **10 per correct seatwork answer**, and **5 per extra correct answer** on a concept compared with the last time it was graded. A normal session (3 lessons, 4 of 6 correct, about one improvement) earns about 75 base XP, so about 150 as the first session of the day.
   - **The first finished session of each calendar day earns double XP.** Days are calendar days in Manila time, a fixed UTC+8 offset (the Philippines has no daylight saving time, so no time-zone database is needed). Later sessions that day earn normal XP. There is no other daily cap and no stage multiplier.
   - XP is never removed. "Unsure" answers earn nothing and cost nothing (DEC-028).
   - Awarded at `finish`, in the same database transaction as the grading results. An `xp_ledger` table keeps one row per awarded session (base XP, whether doubled, awarded XP, Manila date). The finish response gains a `progress` block (XP awarded, total XP, Lino's stage, whether he grew, streak, rank, rank-up, new or polished titles).
4. **Lino's growth** (visual milestones, separate from ranks):
   - 🥚 **Egg** at sign-up, after **customising the duck** (a name and one of a few colours, stored with the account; the screen is Phase 7; further cosmetics wait for the Marketplace, Phase 8).
   - 🐣 **Duckling** when the egg cracks after the **tutorial**: for now, the student's first finished teaching session. Phase 7 adds guided tutorial screens, possibly with a built-in sample concept. *(DEC-033, Accepted 2026-11-30: Phase 7 adds "Name the egg" in Pass 2; the guided first teach on a sample concept is postponed.)*
   - 🦆 **Young Duck** at **Level 5** (1,360 lifetime XP; amended 2026-11-28, first to 1,100 XP with the account level, then to 1,360 with the XP tweak).
   - **Adult Duck** (final form) at **Level 10** (4,410 lifetime XP; amended 2026-11-28, first to 3,600 XP with the account level, then to 4,410 with the XP tweak): about a month for an average student.
   - **Account level** from lifetime XP (amendment of 2026-11-28, Accepted; see "Amendment: account level" at the end of this entry).
   - Lino never shrinks back. Growth gives no XP multiplier.
5. **Streaks.** +1 when at least one session is finished on a new Manila day; more sessions that day change nothing; a missed day resets the streak to 1. The best streak is kept. Streak freezes wait for the Marketplace (Phase 8).
6. **Active Pool (accepts DEC-025, answering its open questions 1–6).**
   - The pool holds **up to 3 modules**. Removing a module pauses its concepts; returning it makes them due now, keeping their progress.
   - *(Amended 2026-11-28, Accepted: returning a module makes only the concepts that came due while it was paused due today; ticking happens only while a module is out of the pool, and all teaching happens in the pool; see "Amendment: simpler Library and Active Pool".)*
   - A student can **skip** a concept in a module (for example, a non-teaching section from an offline draft).
   - *(Amended 2026-11-28, Accepted: skipping becomes choosing a module's concepts in the Library, editable while the module is in the pool; see "Amendment: library selection and focus mode" at the end of this entry.)*
   - Teaching a concept from the library (module not in the pool) counts as taught.
   - **The review ladder:** 1 → 3 → 7 → 14 → 30 days until the next review, per concept and per student, updated at `finish`:
     - **at least half right** (`correct` out of `out_of` ≥ 0.5) and no confirmed wrong idea: one step up;
     - less than half right: **one step down**;
     - a **confirmed wrong idea** from listening: back to 1 day (correction ladder step 4, DEC-026);
     - every answer "unsure" (nothing to judge): the same step, reviewed again the next day.
7. **Session builder.**
   - **One session drawing on the whole pool**, with an optional focus on one module.
   - **Up to 3 lessons**, about a 10-minute session. From Phase 6 the builder fills a 10-minute budget using estimated times per lesson type (Feynman Essay and Socratic about 3 minutes, Analogy Craft and Lino's Mind Trace about 2, Jargon Buster about 1, the seatwork reveal about 1).
   - **Reviews first** (at most 2): concepts with a confirmed wrong idea before concepts that are simply due; then new concepts in module order. **No new concepts while 8 or more reviews are overdue.**
   - All lessons are Feynman Essays until Phase 6.
   - `POST /api/sessions/plan` returns the lessons with each concept's title, module title, the reason ("review" or "new"), and Lino's line. Lino's lines come from **templates** with several phrasings per situation (0 Gemini requests). **The plan is saved with the session** when the student starts it, so it does not change on refresh.
   - Special cases: an empty pool, nothing due with everything taught (showing the next review date), and many reviews overdue (reviews only).
   - A **safety cap of 6 lessons per session**, for lessons added from the library too.
   - **Focus mode** (amended 2026-11-28, Accepted): sessions can plan only from a focus set of concepts from one or more modules in the pool, with extra practice before concepts are due; see "Amendment: library selection and focus mode".
   - *(Amended again 2026-11-28, Accepted: focus becomes "Choose what to teach", a per-session choice of one pool module and up to 6 of its ticked concepts, shown in groups by priority; "Start session" lets Lino pick, with new concepts taking turns between the pool's modules; see "Amendment: simpler Library and Active Pool".)*
8. **Seatwork size** (changes DEC-028's fixed 3 questions per concept):
   - **At most 6 questions per session**, at least 1 and at most 3 per concept.
   - The 6 are shared out by **concept size** (how many seatwork questions the concept has stored, and the length of its notes), not by how much the student wrote, so teaching less never means being tested less.
   - A concept with a confirmed wrong idea gets its mistake question first, plus a normal one; wrong-idea questions come first (DEC-028 refinement a).
9. **Ranks and titles** (separate from Lino's growth).
   - **Mastery Points (MP)** for each concept a student has taught, from its place on the review ladder: 1 (review tomorrow), 2 (3 days), 4 (7 days), 6 (14 days), 10 (30 days, "mastered"). Never taught: 0 (also while unticked in the Library). An **overdue** concept loses 1 MP per overdue day, never below 1. A learned concept that is **set aside** (its module paused, its module not in the pool, or the concept unticked in the Library) keeps its MP **frozen for 30 days**, then loses **1 MP per week**, never below 1; it is due again when it returns (amended 2026-11-28, Accepted; previously "frozen while paused" with no time limit).
   - **The rank** comes from the student's **total MP across everything taught**:

     | Rank | MP | Rank | MP |
     |---|---|---|---|
     | Kindergarten | 0 | Undergraduate I | 155 |
     | Elementary I | 8 | Undergraduate II | 185 |
     | Elementary II | 15 | Undergraduate III | 220 |
     | Elementary III | 24 | Master's I | 260 |
     | Junior High School I | 35 | Master's II | 305 |
     | Junior High School II | 48 | Master's III | 355 |
     | Junior High School III | 65 | Doctorate I | 410 |
     | Senior High School I | 85 | Doctorate II | 470 |
     | Senior High School II | 105 | Doctorate III | 540 |
     | Senior High School III | 130 | Professor | 620 |

   - **Ranking up** is immediate. **Ranking down:** a warning when total MP falls below the current rank's threshold; down one tier only after 7 days in a row below it. Bad sessions never lower a rank; reviewing restores MP.
   - **Titles** come from each **subject area's** own MP, using the same thresholds. A title unlocks only at **Undergraduate or above** and is shown without the tier: "Undergraduate in Databases", "Master's in Networking", "Doctorate in Programming", "Professor of Cybersecurity". A higher level upgrades the title.
   - **Titles are never lost** (principle 2). If an area's MP stays below the title's level for 7 days in a row (after a warning), the title becomes **rusty** (greyed, with a hint such as "Review 4 Databases concepts to polish it!"); it is **polished** again as soon as the area's MP is back at that level.
   - **The profile shows up to three titles**, automatically the top ones: highest level first, then more MP in that area, then the area studied most recently; polished titles come before rusty ones of the same level. A student with no titles sees a hint to earn the first one.
   - **Subject areas** come from a fixed list: Programming, Data Structures & Algorithms, Databases, Networking, Operating Systems, Web Development, Software Engineering, Cybersecurity, Artificial Intelligence, Computer Hardware, IT & Society, and General Computing (fallback). The CS/IT check at import suggests the area in the same Gemini request (0 extra requests; offline, a keyword guess or General Computing). The student can change it in the import preview. The project owner's existing module is labelled Databases when the account claims it.
10. **Currency and the wallet wait for Phase 8** (the Marketplace is the only place coins would be spent).
11. **Steps:**

    | Step | Content |
    |---|---|
    | 5.0 | Simulation (done, 2026-11-27 and 2026-11-28) |
    | 5.1 | Accounts and ownership, `claim-data`, duck customisation fields |
    | 5.2 | XP ledger, double first session, streaks, Lino's growth, awarded at finish |
    | 5.3 | Active Pool, skipping, the review ladder |
    | 5.4 | Session builder (`/api/sessions/plan`), seatwork size, lesson cap |
    | 5.5 | Subject areas at import, Mastery Points, ranks, titles, profile |

    Then Phase 6, starting with Socratic Back-and-Forth and Jargon Buster (DEC-027's order). The session builder is written without depending on lesson types; Phase 6 adds the choice of type from Lino's needs.
    *(Amended by DEC-030, Accepted 2026-11-28: Phase 7 (frontend) comes before Phase 6, so the demo shows the core loop in the browser.)*

**Rationale:**

- Accounts come first because the pool, XP, ranks, and ownership are all per student.
- XP rewards teaching, Lino's learning, and improvement; the code-counted seatwork score keeps it honest (DEC-028). Double XP for the first session is simple to explain and encourages daily study without blocking more.
- Lino's growth is a time-and-effort milestone, reached in about a month; ranks and titles are a knowledge goal that cannot be gained by grinding, because concepts only climb the ladder over days.
- Separate rank (current knowledge, can go down slowly) and titles (best ever reached, never lost, may be rusty) keep the profile honest without punishment.
- The tuned review rules, checked by simulation, avoid sessions full of reviews while keeping older concepts remembered.

**Alternatives considered:**

- **The paper's daily soft-capped bonus** (multipliers for the first 200 XP per 24 hours) and **stage multipliers**: replaced by the double first session, which is simpler.
- **Evolution at 500 / 2,500 or 5,000 XP** (paper): an average student would reach the final form too fast or too slowly compared with the one-month goal.
- **A concept-based Active Pool with a first-teach rule** (DEC-021, DEC-007): replaced by DEC-025.
- **SM-2 scheduling:** harder to explain; the fixed ladder is enough for now.
- **Ranks from XP:** would duplicate Lino's growth and reward grinding.
- **One overall rank with only a specialty label, or ranks per individual module:** titles per subject area were chosen.
- **Titles that step down or disappear with the 7-day rule, permanent titles with no rusty state, or a one-level safety floor:** the rusty state keeps titles both permanent and honest.
- **Rank names themed on teaching (Tutor, Lecturer), industry (Intern, Senior), or duck puns:** the academic ladder with tiers was chosen.
- **JWT tokens or Google sign-in:** more setup than a same-site JSON API needs.
- **Currency now:** nothing to spend it on before the Marketplace.

**Consequences:**

- **Accepted 2026-11-28:** DEC-025 is accepted with its open questions answered here (amending DEC-021 and superseding DEC-007); **DEC-008 is recorded as Accepted**, refined by the principles in item 1; DEC-026 open question 2 (XP fairness) is settled by item 3; DEC-028 item 5 changes from 3 questions per concept to the split in item 8.
- The research paper's rules 1–4 and the progression classes are replaced as described; the differences go under "Paper Revisions Needed".
- Changes to existing code: owners on modules and sessions (a migration; the project owner's development data is kept through `claim-data`); the CS/IT check also suggests a subject area (step 5.5, a prompt and answer-shape change) and the import preview shows it; `pick_questions` gains the per-session split; `finish_session` awards progress in the same transaction.
- New tables or columns: users (with Lino's name, colour, stage, streak), the XP ledger, pool modules, per-student concept progress (ladder step, next review, last score, skipped), saved session plans, subject area on modules, and title records (best level reached, rusty since).
- `docs/ROADMAP.md` Phase 5 tasks need rewriting to match (the "first-teach requirement" and the concept-based pool are replaced; currency moves to Phase 8; ranks and titles are added), and `docs/PROJECT_CONTEXT.md` §8 needs updating.
- **A title needs more than one typical module:** with these thresholds, one 14-concept module can reach at most 140 MP, below Undergraduate I (155), so a first title needs mastery across more than one module in the same subject area (or one larger module). This keeps titles meaningful; the thresholds can be revisited in Phase 9.
- All numbers (XP amounts, growth thresholds, rank thresholds, the ladder, the caps) are configuration and are to be checked with real students in Phase 9.

**Open questions (settled during implementation unless the project owner wants to decide them):**

1. The wording of Lino's template lines and rank, title, and warning messages.
2. The exact formula for sharing seatwork questions by concept size.
3. The colours offered for duck customisation.
4. Keyword lists for the offline subject-area guess.

**Paper differences:** XP from Lino's seatwork score instead of `raw_xp`; double XP for the first session of the day instead of the soft-capped bonus and stage multipliers; growth stages Egg → Duckling (tutorial) → Young Duck (1,200 XP) → Adult Duck (3,500 XP) instead of three stages at 500 / 2,500 (or 5,000) XP; calendar days in Manila time; no streak multiplier or "15% return rate"; streak freezes and currency postponed to Phase 8; a module-based pool of 3 with a fixed ladder instead of 5–10 modules with Leitner or SM-2; no first-teach rule; ranks and titles (not in the paper); non-punitive principles written down. Listed under "Paper Revisions Needed".

**Amendment (2026-11-28): account level** — decision status of the amendment: **Accepted** (project owner, explicit `APPROVE`, 2026-11-28, in reply to the request to approve the DEC-029 account level amendment). Item 4 above now uses the level thresholds.

- **Proposal source:** project owner, 2026-11-28 ("we should also add like an overall level for the user account that XP is utilized for"), comparing XP to Valorant's account level and Mastery Points to its competitive rank; the project owner answered "yes to all" to Claude Code's three suggestions below. Recorded by `RECORD PROPOSAL: account level (DEC-029 amendment)`.
- **Context:** in item 4, Lino reaches his final form in about a month for an average student, after which XP has nothing left to aim for. Ranks and titles come from Mastery Points (knowledge), not XP (effort).
- **Proposal:**
  1. **An account level from lifetime XP**, with no cap. *(Curve changed by the XP tweak below: as approved here it was 200 + 50 × (L − 1); it is now)* going from level L to L + 1 needs 250 + 60 × (L − 1) XP (250, 310, 370, ...), so reaching level n needs 250 × (n − 1) + 30 × (n − 1) × (n − 2) XP in total:

     | Level | Total XP | An average (regular) student, from the step 5.0 simulation |
     |---|---|---|
     | 2 | 250 | day 2 |
     | 5 | 1,360 | about day 10 |
     | 10 | 4,410 | about day 29 |
     | 20 | 15,010 | about 3.5 months |
     | 30 | 31,610 | about 7 months |
     | 50 | 82,810 | about 1.5 years |

     The later rows assume the student keeps earning XP at the simulated pace.
  2. **Lino's growth is tied to levels**, replacing the XP thresholds in item 4: 🦆 Young Duck at **Level 5** (1,360 XP with the XP tweak; 1,100 as first approved; 1,200 before) and Adult Duck at **Level 10** (4,410 XP with the XP tweak; 3,600 as first approved; 3,500 before). Egg (sign-up) and Duckling (after the tutorial) are unchanged. An average student still reaches the final form in about a month, and can see how many levels remain until Lino grows.
  3. **Level-ups are celebrated** ("⭐ Level 6!") and give nothing else for now; once the Marketplace exists (Phase 8), level-ups may unlock cosmetics or coins.
  4. The level is **worked out from total XP** (no new table) and **never goes down** (principle 2). The finish response's `progress` block gains the level and whether it went up, and the profile shows it. Built in step 5.2.
- **Rationale:** XP keeps a goal after Lino's final form; the four systems map cleanly (XP → level and Lino's growth; MP → rank and titles), like an account level and a competitive rank in games; tying Lino's stages to levels makes one simple story, with almost no change to the accepted pacing.
- **Alternatives considered:** no account level (XP stops mattering after about a month); keeping Lino's own XP thresholds (two separate XP goals to explain); a level cap such as 100; the same XP for every level (later levels would come too quickly).
- **Consequences:** item 4's thresholds become Level 5 and Level 10; item 3's `progress` block gains the level; the account level is not in the research paper and is listed under "Paper Revisions Needed" with the changed evolution thresholds; the Phase 5 roadmap task for step 5.2 mentions the level.

**Amendment (2026-11-28): XP tweak** — decision status of the amendment: **Accepted** (project owner, explicit `APPROVE xp tweak first`, 2026-11-28).

- **Proposal source:** project owner, 2026-11-28: "tweak some stuff so that an average double xp first session is atleast 150". Under item 3 as first accepted, a normal session (3 lessons, 4 of 6 correct, about one improvement) earned about 60 base XP, so about 120 as the first session of the day.
- **Decision:**
  1. **Teaching XP doubles: 10 per lesson** (still counted for up to 3 lessons), instead of 5. A normal session earns about 75 base XP, so **about 150 as the first session of the day**; a weak session (1 of 6 correct) about 40 (80 doubled); a great one (6 of 6 with improvement) about 105 (about 210 doubled).
  2. **The level curve becomes steeper** so that an average student still reaches Adult Duck (Level 10) in about a month: level 2 at 250 XP, then 60 more for each level (250, 310, 370, ...), instead of 200 then 50 more. Young Duck (Level 5) is at 1,360 XP and Adult Duck (Level 10) at 4,410 XP.
- **Simulation (step 5.0 model, 400 months per student type):** with 10 XP per lesson, median lifetime XP on day 30 is about 2,540 (casual), 4,545 (regular), and 6,630 (keen). Keeping the old curve would put the regular student at Level 10 on about day 24; with the new curve, Level 5 comes on about day 10 and Level 10 on about day 29 (keen about day 20).
- **Rationale:** rewards teaching effort more (non-punitive principle 5) and makes the first session of the day feel worth returning for, while keeping the one-month pace for Lino's growth.
- **Alternatives considered:** raising XP per correct answer instead (rewards Lino's score rather than teaching effort, and widens the gap between strong and weak sessions); a flat bonus for finishing a session; keeping the old level curve (Lino's growth would finish in about three and a half weeks).
- **Consequences:** item 3 (10 XP per lesson), item 4 and the account level table (new thresholds), "Paper Revisions Needed", and the Phase 5 roadmap task for step 5.2 are updated. Ranks and titles are unaffected (they use Mastery Points, not XP).

**Amendment (2026-11-28): library selection and focus mode** — decision status of the amendment: **Accepted** (project owner, explicit `APPROVE`, 2026-11-28, in reply to the request to approve library selection and focus mode, including the revision of the same day). Items 6, 7, and 9 above refer to it. *(Items 1b and 2–4 replaced by "Amendment: simpler Library and Active Pool", Accepted 2026-11-28; items 1a and 1c stay, apart from the return rule.)*

- **Proposal source:** project owner, 2026-11-28: choosing which concepts make up a module should happen in the student's **Library** (where modules are imported and kept), before a module is added to the Active Pool; and the pool should offer a second kind of choice, a **focus mode**, to concentrate the current reviews on selected concepts. The project owner asked how spaced repetition would work in focus mode compared with normal sessions, then chose to allow focus on concepts from several modules and asked for this to be recorded. Recorded by `RECORD PROPOSAL: library selection and focus mode (DEC-029 amendment)`. **Revised** the same day by `RECORD PROPOSAL: revise library selection (live edits; frozen 30 days, then slow fade)`: the project owner asked what happens when concepts are ticked or unticked while the module is in the pool (allowed, item 1b), and how titles and Mastery Points behave if a student unticks concepts to preserve their MP (frozen only for 30 days, then a slow fade, item 1c).
- **Context:** item 6 lets a student "skip" a concept, without saying where; skipping and focusing are different needs: one decides what a module is made of, the other what to work on for a while (for example before an exam).
- **Proposal:**
  1. **Library selection replaces "skipping"** (item 6).
     - **a. Ticking.** In the Library, each concept of a saved module is ticked (included) or unticked (left out); new modules have every concept ticked. An unticked concept is never planned and is not reviewed. A concept Lino has **never been taught** has 0 Mastery Points while unticked; a concept Lino **has learned** keeps its Mastery Points, **frozen** as for a paused module (item 1c), so tidying a module never lowers a rank or title. Unticked concepts stay in the module and can still be taught by hand from the Library. Changing the selection never costs XP. The import preview's existing edits (DEC-021) remain the place to remove or correct concepts before a module is saved.
     - **b. Editing while the module is in the pool is allowed** (requiring the module to be removed first would pause all of its concepts and make them all due when it returns). The same rules as pausing apply, concept by concept: unticking a learned concept sets it aside with its memory frozen; ticking a never-taught concept adds it to the new concepts, in module order; ticking a learned concept again makes it **due now**, keeping its ladder step; unticking a concept removes it from the focus set. Lessons on a concept that were already taught in an unfinished session are still graded at finish (the work earns XP and updates Lino's memory); the concept is just no longer planned. In the screens (Phase 7), unticking a concept Lino has learned asks for confirmation, for example "Lino has learned Primary keys. Unticking it keeps what he learned but leaves it out of your sessions. You can tick it again any time."
     - **c. Frozen for 30 days, then a slow fade** (applies to unticked learned concepts **and** to concepts of paused modules, amending item 9's "frozen while paused"): for the first **30 days** a set-aside concept keeps its Mastery Points; after that it loses **1 MP per week**, never below 1 (a concept overdue in the pool loses 1 MP per day). Ticking it again, or returning its module, makes it due now with its ladder step kept, and a good review restores its Mastery Points. This keeps a break (an exam, a holiday) free of cost, while a concept set aside for months is honestly shown as fading, so pausing or unticking cannot keep a rank or a title polished forever. Titles are still never lost, only rusty (item 9); XP and Lino's growth never go down.
  2. **Focus mode** on the Active Pool: the student chooses a focus set of ticked concepts, **from one or more modules in the pool**, and turns focus mode on or off. While it is on, the session builder plans only from the focus set: focused concepts that are due first (confirmed wrong ideas first), then new focused concepts in module order, then extra practice on focused concepts that are not yet due.
  3. **Spaced repetition is the same in both modes**, so focus mode changes what is practised, not how Lino's memory works:
     - concepts outside the focus keep their own schedules: they still come due and still fade when overdue;
     - a review that was due moves the ladder as in item 6 (at least half right one step up, less than half one step down, a confirmed wrong idea back to 1 day, all "unsure" the same step and back the next day);
     - **extra practice before a concept is due** keeps its ladder step and restarts its review timer from today (no fading for a while); a confirmed wrong idea still sends it back to 1 day. Early practice never moves a concept up the ladder, so Mastery Points (and ranks) only grow through spaced reviews and cannot be gained by cramming.
     - Extra practice earns XP like any session (item 3; principle 5).
  4. **An honest reminder, never a block:** while focus mode is on and concepts outside the focus are due, the pool shows a friendly note such as "Focusing on 3 concepts. Lino is starting to forget 4 others. Want to review them too?" (principle 8).
  5. **Steps:** the Library selection is built in step 5.3 with the Active Pool; focus mode in step 5.4 with the session builder.
- **Rationale:** the Library is where students look after their material, so deciding what a module contains belongs there; focus mode supports real study situations such as exams without weakening spaced repetition, because only due reviews move the ladder.
- **Alternatives considered:** skipping only inside the pool (mixes "what the module contains" with "what I am working on now"); requiring a module to leave the pool before its concepts are edited (pauses all of its concepts and makes them all due on return); 0 Mastery Points for every unticked concept (a hidden penalty for tidying a module, against principle 2); frozen Mastery Points with no time limit (pausing or unticking would keep ranks and titles polished forever); a set-aside concept fading as fast as an overdue one (punishes a break the student cannot review); focus mode that freezes concepts outside the focus (would let a student freeze everything by focusing on one concept); early practice that moves concepts up the ladder (cramming would earn Mastery Points and ranks); focus limited to one module at a time (exams often mix chapters).
- **Consequences:** item 6's skipping becomes the Library selection (the stored "skipped" field becomes "included"); item 7 gains focus mode; item 9 changes: "never taught or skipped: 0 MP" becomes 0 MP for never-taught unticked concepts and frozen MP for learned ones, and "frozen while paused" becomes frozen for 30 days, then 1 MP per week (for paused modules and unticked concepts alike); the set-aside date of each concept or module is stored so the 30 days can be counted; the screens (Library ticks, the focus picker, the reminder) are Phase 7. Not in the research paper; listed under "Paper Revisions Needed".

**Amendment (2026-11-28): simpler Library and Active Pool** — decision status of the amendment: **Accepted** (project owner, explicit `APPROVE simpler Library and Active Pool`, 2026-11-28; approved scope: the whole amendment below, items 1–6 including 5c; the open questions settled by Claude Code's leanings: a chosen concept not yet due is shown with the reason "practice", and counts above "Start session" are decided in Phase 7). Replaces items 1b and 2–4 of "Amendment: library selection and focus mode" and the return rule of item 6.

- **Proposal source:** project owner, 2026-11-28. After a walk-through of a full session with two new modules (Databases and OOP) showed that, under step 5.4a, every Databases concept would be introduced before the first OOP concept, and after focus mode was explained, the project owner said: "i feel like this adds way too much effort and confusion, i want something simple, and easy to pick up for the user and should feel intuitive". The project owner then proposed this approach: the Library is only for uploading, viewing, and preparing modules; all teaching happens in the Active Pool; concepts cannot be ticked or unticked while a module is in the pool; and focus mode means choosing one module and the concepts to teach. Claude Code raised three details, and the project owner chose: "go with B, and your recommendations for 1 and 2". Recorded by `RECORD PROPOSAL: simpler Library and Active Pool`. The project owner then added: "when the user clicks choose what to teach, it should also progressively disclose information such as how many concepts per module is due to be reviewed or prioritized, and should show which specific concepts from that module is due for review" (item 5c), recorded by `RECORD PROPOSAL: add progressive disclosure to Choose what to teach`.
- **Context:**
  - Under the Accepted design and steps 5.3b and 5.4a, a student chooses what to study in three overlapping ways: ticking concepts in the Library (also while the module is in the pool), the Active Pool, and focus mode (a focus set from one or more pool modules, switched on and off, with planned extra practice and a reminder about other due concepts). Concepts can also be taught by hand from the Library, even when unticked or outside the pool.
  - Step 5.4a plans new concepts in pool order, so a second module waits until every concept of the first has been introduced (about a week for a 10-concept module).
  - Steps 5.3b and 5.4a are built (commits `559d367` and `3db3b5c`); step 5.4b (focus mode) is not started.
- **Proposal:**
  1. **The Library is for preparation only.** Students upload, view, and save modules there, tick or untick a module's concepts, and add modules to the Active Pool. **No teaching happens in the Library.**
  2. **Ticking only while a module is out of the pool.** A module's concepts can be ticked or unticked only in the Library while the module is not in the Active Pool; while it is in the pool, ticking is refused with a friendly message (for example "Remove this module from your Active Pool to change its concepts."). To change a module that is being studied, the student removes it from the pool (pausing it), changes it, and returns it. This replaces item 1b of "Amendment: library selection and focus mode" (editing while the module is in the pool); item 1a (ticking, frozen Mastery Points for learned unticked concepts) and item 1c (frozen for 30 days, then 1 MP per week) stay.
  3. **All teaching happens in the Active Pool,** only on concepts that are ticked and whose module is in the pool. A lesson on any other concept is refused. Lessons already taught in an unfinished session are still graded at finish if the module is removed meanwhile (as in item 1b of the earlier amendment).
  4. **Returning a module: only what came due is due today** (Claude Code's recommendation 1, chosen). When a module returns to the pool, its learned, ticked concepts whose review came due while it was paused are due today; the others keep their own review dates. This replaces "returning it makes them due now" (item 6) and "returning its module makes it due now" (item 1c of the earlier amendment), so a quick edit (remove, untick, return) never floods the student with reviews, and a long pause never counts as overdue time.
  5. **Two ways to start a session** in the Active Pool, each chosen per session (option B, chosen; nothing stays switched on):
     - **"Start session" (Lino picks), the default:** the session builder (item 7, step 5.4a) plans from every module in the pool: reviews first (at most 2; concepts with a wrong idea Lino believes, then the most overdue), then **new concepts taking turns between the pool's modules**, each module in its own order (for example Databases 1, OOP 1, Databases 2, OOP 2; Claude Code's recommendation 2a, chosen), up to 3 lessons; no new concepts while 8 or more reviews are overdue. This settles the order of new concepts across modules, which item 7 did not state. *(Amended by DEC-036, Accepted 2026-11-30: new concepts come from one focus module per session, rotating between the pool's modules; reviews still come from any module. Amended again by DEC-037, Accepted 2026-11-30: sessions start from a module the student picks, Lino plans within it, the pool-wide session is removed, and the catch-up rule counts per module.)*
     - **"Choose what to teach" (focus):** the student picks **one module** in the pool, then up to 6 of its ticked concepts (the lesson cap, item 7); that session's plan is exactly those concepts. Spaced repetition is unchanged: a chosen concept that is due or new moves the review ladder as usual; one that is not yet due is extra practice (it keeps its ladder step and restarts its review timer, never moving up; a confirmed wrong idea still sends it back to 1 day), as already built in step 5.3a.
     - **c. "Choose what to teach" shows what needs attention, step by step** (progressive disclosure; nothing is pre-selected, and the student always decides):
       - **First, the modules,** each with counts of its ticked concepts: **needs fixing** (a wrong idea Lino believes and due), **due** for review, and **new**; for example "1 needs fixing · 3 due · 4 new".
       - **Then, after choosing a module, its ticked concepts in groups,** in the session builder's order of priority: **Needs fixing**, **Due for review** (with "due today" or how many days overdue), **New** (in module order), and **Practice** (not due yet, with the next review date, marked as not moving up the ladder). Empty groups are hidden; unticked concepts are not shown.
       - The groups and counts use the same rules as the session builder (item 7), so what the screen shows and what "Start session" would plan always agree. They are read from Lino's memory, with no Gemini requests.
  6. **Removed:** focus mode as an on/off setting with a stored focus set across modules (items 2 and 3 of the earlier amendment, apart from the extra-practice rule, which stays), planned extra practice inside "Lino picks" sessions, and the reminder "Lino is starting to forget 4 others" (item 4 of the earlier amendment), since no setting can hide due concepts any more.
- **Rationale:** each place has one job (the Library prepares, the Active Pool studies), and there are two easy ways to study (Lino picks, or I pick), so a new student does not need to learn focus sets, switches, or the difference between ticking in and out of the pool. Taking turns starts every chosen module right away and mixes subjects, which also helps memory. A per-session choice cannot be forgotten in the "on" position. Keeping the earlier dates on return makes pausing a cheap, safe way to edit a module.
- **Alternatives considered:** the Accepted design (live ticking in the pool, a focus set across modules, an on/off focus mode); dropping focus mode altogether and using pausing plus teaching from the Library (Claude Code's earlier suggestion; loses a simple "I pick" choice); focus as an on/off setting (easy to forget it is on); new concepts in pool order (a second module waits about a week); one module per "Lino picks" session (one more choice before every session); making every learned concept due on return (a flood of reviews after a quick edit).
- **Consequences:**
  - **Code (step 5.4b, replacing the earlier plan for 5.4b):** ticking refused while the module is in the pool (`PATCH /api/modules/<id>/concepts/<concept_id>`); lessons refused on concepts that are unticked or outside the pool (`POST /api/sessions/<id>/lessons`); the new return rule in `add_to_pool`; taking turns in `plan_session`; `POST /api/sessions` accepting a module and chosen concepts for "Choose what to teach"; per-module counts (needs fixing, due, new) in `GET /api/pool` and a list of one pool module's ticked concepts with their status (needs fixing, due, new, or practice), next review day, and days overdue (item 5c, for example `GET /api/pool/<module_id>/concepts`); removal of the code paths for live ticking in the pool and for teaching a set-aside concept (in `set_included` and `remember_session`); tests rewritten for the old rules and added for the new ones.
  - **Unchanged:** Lino's memory and the review ladder (step 5.3a), the pool limit and pausing, Library ticking for modules out of the pool, the 30-day freeze and slow fade (step 5.5), the rest of the session builder, the caps, and XP.
  - **Documents:** item 6 ("returning it makes them due now"), item 7 (focus mode), and "Amendment: library selection and focus mode" items 1b and 2–4 are marked as replaced; the "Paper Revisions Needed" row "Choosing and focusing concepts" and the roadmap's step 5.4 text were updated on approval. The step 5.3b and 5.4a progress notes stay as records of what was built then.
  - **Screens (Phase 7):** the Library shows ticking only for modules out of the pool (and explains why for modules in it); the Active Pool shows "Start session" and "Choose what to teach", which first lists the modules with their counts, then a chosen module's concepts in groups (item 5c). Screen names (for example "Studying now" for the Active Pool) are settled in Phase 7.
- **Open questions (settled at approval):** none blocking. In "Choose what to teach", the chosen concepts are taught in module order and planned with their reason ("review", "new", or "practice" for a concept not yet due); Claude Code's leaning is to show "practice" so the student knows it will not move up the ladder. Whether the same counts (for example "4 due for review today") are also shown above "Start session", so students see why Lino picked what he did; not decided (optional, Phase 7).
- **Paper differences:** none new; the Active Pool, ticking, and focus are already listed under "Paper Revisions Needed" as not in the research paper.

### DEC-030 — Phase Order Before the Demo: the Frontend Before the Remaining Lesson Types
**Classification:** Working decision

**Decision status:** Accepted

**Approval source:** Project owner, explicit `APPROVE DEC-030`, 2026-11-28. Approved scope: the whole proposal below (option B). It amends DEC-029 item 11 and the roadmap's phase order; its open questions (the demo date, whether Jacob's illustrations are ready, building Phase 7 in two passes) are settled at the start of Phase 7.

**Proposal source:** Claude Code's review of the codebase and the remaining phases (2026-11-28), requested by the project owner ("recheck my entire codebase, and check whether the development of the following phases align with the overall strategy"). The review found that, in the roadmap's order, the frontend would be finished only just before the demo, or not at all. The project owner asked what the benefit of option B was and chose it: "RECORD PROPOSAL: phase order before the demo (go with B)", 2026-11-28.

**Implementation status:** In Progress — Phase 7 is being built before Phase 6 as decided; Pass 1 of Phase 7 was completed and verified on 2026-11-30.

**Context:**

- **The demo** is about two weeks from 2026-11-25 (its exact date is not recorded). The project owner wants it to show "the core product with a respectable frontend" and no Marketplace (2026-11-25), and later chose to keep the roadmap's original order without cutting scope for the demo.
- **The roadmap order** is Phase 5 (progression), then Phase 6 (the other four lesson types), then Phase 7 (frontend and Lino), then Phase 8 (Marketplace) and Phase 9 (testing and evaluation). DEC-029 item 11 says "Then Phase 6".
- **Estimates at the recent pace** (2026-11-28): the rest of Phase 5 about 1.5–2 days; Phase 6 about 3–5 days (Socratic Back-and-Forth and Lino's Mind Trace with Mermaid.js flowcharts are the hardest parts); Phase 7 about 3–5 days. In the original order, about 8–12 days pass before any screen exists, against about 11 days to the demo.
- **After Phase 5, the backend supports the whole core loop:** accounts, importing and saving modules, the Library and Active Pool, planned sessions, Feynman Essay lessons with Lino's reactions, seatwork and grading, XP, the account level, streaks, Lino's growth, ranks, and titles.
- The roadmap's Phase 7 already allows earlier screens ("Minimal frontend screens may be built during earlier phases"), and its dependency notes say "the full frontend depends on stable backend contracts", which Phase 5 provides for the core loop.
- Phase 7 lists Jacob's approved Lino illustrations and SVG animations, an outside dependency.

**Options considered at the review:**

| Option | Order | Demo shows |
|---|---|---|
| A. Keep the order | 5 → 6 → 7 → 8 → 9 | The core loop and the five lesson types if everything fits; otherwise the backend plus whatever screens exist |
| **B. Frontend before the remaining lesson types (chosen)** | **5 → 7 → 6 → 8 → 9** | **The complete core loop in the browser, with the Feynman Essay lesson** |
| C. Socratic first, then the frontend | 5 → Socratic → 7 → rest of 6 → 8 → 9 | The core loop in the browser, with Feynman Essay and Socratic lessons; less time for the screens |

**Proposal:**

1. **New order:** finish Phase 5 (steps 5.3–5.5), then **Phase 7 (frontend and Lino)**, then **Phase 6 (the remaining lesson types)**, then Phase 8 (Marketplace) and Phase 9 (integration, testing, and evaluation). The phase numbers stay the same; only the order changes.
2. **Phase 7 covers the core loop end to end**, with the Feynman Essay as the only lesson type at first:
   - sign up and sign in, with Lino's customisation (name and colour);
   - the Library: import (upload or paste), the analyse preview, saving, and ticking a module's concepts;
   - the Active Pool: adding, pausing, and returning modules, and focus mode;
   - sessions: the planned session with Lino's lines; the teaching screen, with the current concept's title at the top (the project owner's requirement of 2026-11-26) and Lino's reaction; Lino's seatwork reveal and grading;
   - progress: XP awarded (with the first-session doubling), the account level, Lino's growth, the streak, the rank, and up to three titles on the profile;
   - plain, friendly messages for every rejection and for "Lino is taking a nap".

   *Note (2026-11-29): the Library and Active Pool items above were written before the DEC-029 amendment "simpler Library and Active Pool" (Accepted 2026-11-28), which Phase 7 follows: concepts are ticked in the Library only while a module is out of the pool, teaching happens only in the Active Pool, and "focus mode" became "Choose what to teach" (one pool module, chosen concepts, with counts and groups shown step by step). The screen list is in `docs/design/SCREEN_BRIEF.md`.*
3. **The teaching screen is built to grow:** a shared frame (concept title, Lino, progress) with a slot for each lesson type's own part, so Phase 6 adds lesson types without rebuilding the screens. The Socratic chat is expected to need its own part for back-and-forth turns.
4. **Lino's art:** Jacob's approved illustrations and animations are used if ready; otherwise a simple placeholder SVG Lino with a few expressions (curious, happy, confused, thinking) and the four growth stages, replaced when the approved art arrives. Their readiness is checked at the start of Phase 7.
5. **Phase 6 after Phase 7** starts with Socratic Back-and-Forth and Jargon Buster (DEC-027's order, still Proposed), adding each lesson type to the existing screens and to the session builder's choice of lesson type (DEC-026). *(Order replaced by DEC-031 item 7, Accepted 2026-11-29: Teach Lino's back-and-forth, then Knowledge Check, Jargon Buster, Analogy Craft, and Lino's Mind Trace.)*

**Rationale:**

- The demo shows a complete, usable product rather than requests and slides, and Lino's personality (his reactions, seatwork, and growth), which is central to the research, is only visible on screen.
- Screens test every endpoint the way students will, and early use of the real experience (session length, the seatwork reveal) can shape Phase 6 before four more lesson types are built.
- It lowers the risk of the demo: if Phase 6 runs long after the demo, the product still works, with fewer lesson types.
- Problems with outside dependencies (Jacob's art) appear early, while there is time to adjust.

**Alternatives considered:** option A (keeps the plan, but the frontend is the part most likely to be squeezed); option C (shows Lino's back-and-forth at the demo, but leaves less time for the screens); building only a small demo-specific interface (would be thrown away later).

**Consequences:**

- **Amends DEC-029 item 11** ("Then Phase 6") and the roadmap's phase order; the roadmap's current priority shows Phase 7 after Phase 5.
- The demo shows the Feynman Essay as the only lesson type; the five-mode design (DEC-002, DEC-027) is explained rather than shown.
- DEC-027 still needs approval before Phase 6 starts.
- Some screen work may be repeated when the Socratic chat is added.
- The roadmap's stale dependency line ("The Active Pool depends on valid learning history and first-teach status") was corrected when the order was updated.

**Open questions:**

1. The exact demo date.
2. Whether Jacob's illustrations will be ready for Phase 7.
3. Whether Phase 7 is built in two passes (first every core screen working, then visual polish) to protect the demo date. Claude Code's leaning: yes.

*Settled by DEC-033 (Accepted 2026-11-30):*
1. The demo is on 2026-12-05, and the date does not cut what Phase 7 delivers.
2. Placeholder SVG Lino art is used until Jacob's illustrations are ready.
3. Two passes, with a checkpoint.

**Paper differences:** none; the research paper does not set a development order.

---

### DEC-031 — Teach Lino (Feynman Essay and Socratic Back-and-Forth Merged) and Knowledge Check
**Classification:** Working design direction

**Decision status:** Accepted

**Approval source:** Project owner, explicit `APPROVE DEC-031 and DEC-027`, 2026-11-29, together with DEC-027. Approved scope:
- the whole proposal below, as revised on 2026-11-29 (a single Knowledge Check question per session);
- its amendments to DEC-026 (item 2's table, item 3's example, item 10's budget) and its effects on DEC-028's lesson (from Phase 6);
- recording DEC-002 as Accepted with these five types.

Its open questions stay open: Claude Code's leanings are not adopted. They are settled in `PROPOSE: Phase 6`, except open question 8, which is settled in `PROPOSE: Phase 7`.

**Proposal source:** Project owner, in discussion on 2026-11-29. The project owner found the Feynman Essay a poor way to start a new concept ("it involves a lot of cognitive load to generate a whole paragraph explaining it, as opposed to socratic back and forth"), and proposed merging it with Socratic Back-and-Forth: "the first action (for a new concept) is to always start it with the user, who needs to explain in any amount of words, what is _____ … After that the user and duck goes back and forth (socratic) until the cap, which switches to another lesson type if not satisfied yet". The project owner also proposed reversing the roles: "the user can ask up to three questions to Lino to check his knowledge now before the seatwork at the end, the user can then spot if theres gaps in his answers and fix them then and there." The project owner then clarified that the other lesson types stay: "we still keep the different lesson types, except feynman essay and socratic dialogue, which get merged, then we add a new type where we get to question lino." Claude Code compared the options and suggested the guard rails in items 2–4 (rewards never based on Lino being "satisfied", never forcing another lesson type, and Lino answering only from what he was taught). Recorded by `RECORD PROPOSAL: merge Feynman and Socratic into Teach Lino, add Knowledge Check (Quiz Lino)`, 2026-11-29. **Revised** the same day after discussing the request cost: the project owner chose a single Knowledge Check question per session, "at the very end before a seatwork, where user picks where to spend that question on the three concepts they taught in that session".

**Amended by DEC-042 (Accepted 2026-12-02):** item 1 (Lino Tries It answers a confident Lino) and item 2 (the follow-up is offered at the end of the back-and-forth); open questions 4 to 7 and 9 settled.

**Implementation status:** Implemented — Teach Lino's back-and-forth (Phase 7: steps 7.6, 7.8c, 7.9f, verified 2026-11-30 and 2026-12-01), the correction ladder steps 1 to 3 (DEC-038, step 7.9f), lesson types chosen from Lino's state (DEC-042 as amended by DEC-043, steps 6.1, 6.3, 6.4, 6.6), and Knowledge Check before seatwork (step 6.2, commit `76fe509`), verified 2026-12-02 (`pytest` 956 passed, 9 deselected; `tsc --noEmit` with no errors; `flask db current` at `580c198fb3ee (head)`, `flask db check` with no new operations; browser checks with headless Edge against throwaway servers with fake Gemini answers for each step, and live Gemini checks on Flash-Lite).

**Context:**

- **The Feynman Essay is built** (Phase 4, DEC-028): an explanation of 25–600 words; Lino listens once per explanation and replies in 1–3 sentences, ending with at most one question; the student can explain again, and each explanation is a separate lesson that Lino hears on its own, without the earlier ones.
- **DEC-027 (Proposed)** keeps the research paper's five lesson types with refinements: Feynman Essay, Socratic Back-and-Forth, Lino's Mind Trace (broadened to "Lino tries it"), Analogy Craft, and Jargon Buster; Socratic first in Phase 6.
- **DEC-026 (Accepted)** has Lino's needs choose the lesson type (item 2: "No open needs" → Feynman Essay; a wrong idea or a missing point → Socratic Back-and-Forth), and its correction ladder steps 1–2 need back-and-forth (item 6). Its open question 3 suggests an optional retry after grading ("teach Lino what he missed").
- **Starting from a blank box is the hardest kind of recall.** It builds memory well, but asks a lot before the student has written anything. Questions are cues: easier to start, but if Lino asks them before the student says anything, he hands over the outline of the concept, and questions taken from the notes give away answers ("Why can't it be empty?").
- **DEC-027's teaching mechanisms:** (1) explaining from scratch, (2) answering the learner's questions, (3) spotting and fixing the learner's mistakes, (4) simplifying, (5) analogies. Teachable-agent research (for example, Betty's Brain) has students quiz their agent to see what it learned.
- **Gemini budget (DEC-026 item 10):** about 5–7 requests per session today; Flash-Lite allows about 500 requests a day for the whole project (DEC-023).

**Proposal:**

1. **Five lesson types:**

   | Lesson type | What happens | Lino's need (DEC-026) | Mechanism |
   |---|---|---|---|
   | **Teach Lino** (Feynman Essay and Socratic Back-and-Forth merged) | The student explains "What is X?" in their own words, then they and Lino go back and forth | A new concept; a wrong idea; a missing point | 1, 2, 3 |
   | **Knowledge Check** (new; informally "Quiz Lino") | Once per session, just before seatwork, the student asks Lino one question about a concept they chose, and fixes the gap they find | Checking before seatwork (item 3) | 3 |
   | **Lino's Mind Trace / Lino Tries It** | As in DEC-027 item 3 | Lost the steps | 3 |
   | **Analogy Craft** | As in DEC-027 item 4 | Confused; too complicated | 5, 4 |
   | **Jargon Buster** | As in DEC-027 item 2 | Did not understand a word | 4 |

   This replaces DEC-027's Feynman Essay and Socratic Back-and-Forth with Teach Lino and adds Knowledge Check. The other three types are unchanged from DEC-027. There are still five types.
2. **Teach Lino:**
   - **The student always speaks first on a new concept.** Lino asks "What is *concept*?" (a line from the session builder's templates), and the student explains it in any amount of words. The minimum is much lower than today's 25 words (open question 2). The student decides what to say first, so Lino never hands over the outline.
   - **Then the student and Lino go back and forth.** Each turn, Lino asks one question from his open needs, in DEC-026's priority order: a wrong idea (correction ladder steps 1–2), a missing point, then an unexplained word. The student answers. Lino hears the earlier turns of the conversation, so he builds on them and doesn't repeat himself. His questions come from what the student said or left out, never from the notes' answers.
   - **It ends early** when Lino has no open needs ("Ohhh, I get it now!"), or at the **turn cap** (open question 1). The student can move to the next concept at any turn.
   - **If Lino still has needs at the end,** the session builder picks the lesson type that fits the remaining need (DEC-026 item 2): an unexplained word → Jargon Buster, confused → Analogy Craft, lost steps → Lino's Mind Trace. This happens later in the same session if there is room, otherwise at the next review. **It is never forced** (DEC-029's non-punitive principles): leftover needs stay in Lino's memory (`open_needs`), and the concept comes back at its review.
   - **Everything the student says in every turn counts as teaching** for seatwork (DEC-026 item 4).
3. **Knowledge Check:**
   - **Once per session, at the very end, just before seatwork.** The student gets **one question** to ask Lino. They choose which of the session's taught concepts to spend it on (for example, one of the 3 in a planned session), to see what he learned.
   - **Lino answers only from what the student taught him,** with seatwork's honesty rules (DEC-026 item 4). Gemini judges whether the student's explanations answer the question and quotes them; code checks that the quotes exist; Lino's answer is built from those quotes, or "You didn't tell me about this one yet!"
   - **The student judges Lino's answer.** When they spot a gap or a mistake, **"Fix it"** opens a Teach Lino turn on that concept, which counts for seatwork. Then seatwork starts.
   - **It is not graded.** Seatwork remains the check, and its questions are never shown. The student's questions never count as teaching (only explanations do), so a question that contains its own answer ("Is a primary key unique?") does not raise Lino's seatwork score.
   - **The free checks run on the question** (in English, respectful, about the chosen concept), so a rejected question costs no request, and the student can rewrite it.
   - **It is optional:** the student can skip it and go straight to seatwork.
   - **Having one question makes it a choice:** the student has to decide which concept they are least sure Lino learned. That choice is itself a moment of reflection.
   - **How it differs from Lino's Mind Trace:** in Mind Trace, Lino shows his work and the student finds the mistake. In Knowledge Check, the student chooses what to test.
4. **Rewards follow DEC-029, unchanged:**
   - A Teach Lino conversation is **one lesson**, however many turns it has, so teaching XP (10 per lesson, up to 3 per session) cannot be raised by adding turns.
   - **XP never depends on Gemini saying Lino is satisfied,** which the student's wording could sway (the same reason DEC-028 keeps simplicity out of rewards). XP stays based on teaching and on Lino's code-counted seatwork score.
   - Whether a Knowledge Check counts as a lesson for XP is open question 5.
5. **Gemini requests:** each Teach Lino turn costs 1 request (listening, as today), the Knowledge Check costs 1 per session (plus 1 if "Fix it" is used), and grading costs 1. A concept taught for the first time ever also costs 1 to write its stored seatwork questions (DEC-028). Planning, Lino's template lines, and the free checks cost nothing.

   | Session of 3 concepts | Requests (reviews to all new) | Sessions a day on Flash-Lite's 500 (whole project) |
   |---|---|---|
   | Today (Feynman Essay, one explanation each) | 4–7 | about 70–125 |
   | DEC-031, about 2 turns per concept | about 8–12 | about 40–60 |
   | DEC-031, about 3 turns per concept (the cap) | about 11–15 | about 35–45 |

   The single Knowledge Check question, the turn cap, and ending early (item 2) keep this down. The real cost is to be measured in Phase 6. Spreading tasks across models that each have their own daily allowance (DEC-023), for example listening on Flash-Lite and grading on Flash, would also raise the limit. That only needs a settings change.
6. **Phase 7 (before Phase 6, DEC-030):**
   - The teaching screen is laid out as a **conversation**: the student's explanation is the first message, then Lino's reply, then "Answer Lino" adds a turn on the same concept. The current backend already allows several explanations of one concept per session.
   - Whether Phase 7 also lets Lino hear the earlier turns and lowers the opener's minimum (small backend changes that make the demo feel like Teach Lino) is to be settled in `PROPOSE: Phase 7`.
7. **Proposed Phase 6 build order** (replaces DEC-027 item 7):
   1. Teach Lino's back-and-forth (Lino hears earlier turns, the turn cap, ending early, correction ladder steps 1–2);
   2. Knowledge Check (reuses seatwork's honesty rules and the free checks);
   3. Jargon Buster;
   4. Analogy Craft;
   5. Lino's Mind Trace / Lino Tries It.

**Rationale:**

- **Easier to start, still the student's own recall.** The student starts the concept in their own words, at any length, then Lino's questions do the rest. They are cues aimed at real gaps, so the outline still comes from the student.
- **More natural.** One conversation per concept is how real tutoring feels, and it is the project owner's goal of teaching "a real curious human" (DEC-026).
- **The student-led check is metacognitive.** Testing your student is what real teachers do. It shows the student their own teaching gaps before seatwork, and it uses the teachable-agent idea of quizzing the agent.
- **Little new machinery.** It reuses what is built: listening and needs, `open_needs` in Lino's memory, the seatwork honesty rules, the free checks, and the session builder's template lines.
- **Still five types,** each covering a need, so the set stays easy to explain.

**Alternatives considered:**

- **Keep the Feynman Essay as the way to start a new concept** (DEC-027). The strongest unprompted recall, but a high effort before the student writes anything.
- **Socratic from the first turn** (Lino asks before the student explains). Lowest effort, but Lino supplies the outline, and on a new concept his questions would either be generic or taken from the notes, which gives away answers.
- **The Feynman Essay with prompts** (sentence starters such as "It is…", "We use it to…", and an optional key-terms hint). A smaller change that can still help on the Phase 7 screen, but the student still writes one long answer.
- **One dialogue as the only lesson type** (the project owner's first idea, 2026-11-29). Simplest, but loses the other types' needs; the project owner chose to keep them.
- **XP when Lino is satisfied.** Rejected: Gemini's opinion can be swayed by the student's wording.
- **Switching straight to another lesson type until Lino is satisfied.** Rejected: keeping a student on one concept feels like a punishment (DEC-029). Leftover needs come back later instead.
- **Checking Lino's knowledge only after grading** (DEC-026 open question 3's retry). Gives feedback after the score instead of before it; whether both are wanted is open question 6.
- **Grading the Knowledge Check.** Rejected: seatwork is already the check, and grading the student's own questions would be hard to make fair.
- **Up to 3 Knowledge Check questions** (the first version of this proposal). More checking, but up to 3 requests per session. Replaced by one question that the student places on the concept they choose.

**Consequences:**

- **Amends DEC-027 (Proposed):** items 1, 6, and 7, and its review table; the two would be approved together.
- **Amends DEC-026 (Accepted):**
  - item 2's table: "No open needs" → Teach Lino (next new concept); the Socratic rows → Teach Lino turns;
  - item 3's example mix of lessons;
  - item 10's request budget: per turn, and per Knowledge Check question.

  The rest of DEC-026 is unchanged. Changing an accepted decision needs the project owner's explicit approval.
- **Affects DEC-028 (Accepted, implemented):**
  - The Feynman lesson becomes Teach Lino's first turn.
  - The 25-word minimum (`LESSON_MIN_WORDS`) changes for the opener.
  - Lino's listening request gains the earlier turns.
  - The stored `lesson_type` value (`feynman`) may be renamed (open question 9).
- **DEC-002 (Not recorded):** the paper's five modes change, so DEC-002 would be confirmed with this set.
- **Docs to update when accepted:**
  - `PROJECT_CONTEXT.md` §4 and §7
  - the Phase 6 roadmap tasks
  - the screen brief (`docs/design/SCREEN_BRIEF.md`)
  - the research paper revision
- **More Gemini requests per session** (item 5): about 8–15, against 4–7 today.

**Open questions (to be settled at approval or in `PROPOSE: Phase 6`, except 8, which is for `PROPOSE: Phase 7`):**

1. **The turn cap** per Teach Lino conversation (DEC-026 said about 3 Socratic turns per lesson). Claude Code's leaning: about 4 of Lino's questions.
2. **The opener's minimum:** truly any length, or about one sentence (about 5 words), so the copy and language checks still have something to read.
3. **How a review opens:** the same "What is *concept*?", or Lino's "forgetting" line with what he remembers ("I think you told me about… remind me?", DEC-026 item 2).
4. Whether the session builder can also pick Knowledge Check as a review type, in addition to the one question before seatwork. Claude Code's leaning: not at first; keep it to the one question.
5. Whether the Knowledge Check counts as a lesson for teaching XP. Claude Code's leaning: no; its reward is a better seatwork score.
6. Whether DEC-026 open question 3's retry after grading is still wanted alongside Knowledge Check.
7. **Names:** "Teach Lino", and "Knowledge Check" (or "Quiz Lino") on screen; DEC-027 open question 1 (Mind Trace or Lino Tries It) stays open.
8. Whether Phase 7 lets Lino hear the earlier turns and lowers the opener's minimum (item 6). *Settled by DEC-033 (Accepted 2026-11-30): yes for Lino hearing the earlier messages and for a lower minimum on replies. The opener keeps 25 words until Phase 6.*
9. Whether the stored lesson type `feynman` is renamed (for example to `teach`) for existing lessons.

**Required approvals:** acceptance by the project owner (`APPROVE:`), together with DEC-027, which it amends. The changes to DEC-026 (item 2's table, item 3's example, item 10's budget) and to DEC-028's lesson are amendments to accepted decisions and need the same explicit approval.

**Paper differences:**
- the Feynman Essay and Socratic Back-and-Forth merged into Teach Lino, which starts with the student's own explanation of any length;
- a new Knowledge Check, in which the student questions Lino, not described in the paper.

Added under "Paper Revisions Needed" (2026-11-29).

---

### DEC-032 — TypeScript for the Frontend
**Classification:** Working decision

**Decision status:** Accepted

**Approval source:** Project owner, explicit `APPROVE: use TypeScript (compiled with tsc, no framework) for the frontend instead of plain JavaScript.`, 2026-11-30. Approved scope: the frontend's scripts are written in TypeScript and compiled to JavaScript with the TypeScript compiler (`tsc`), with no framework. HTML (Flask templates) and CSS stay as they are. It amends DEC-001's "Frontend: HTML, CSS, JavaScript".

**Proposal source:** Project owner, 2026-11-30, after reviewing the Figma wireframes for Phase 7: "instead of using html, css javascript, can we replace it using typescript?" Claude Code compared four options (below) and recommended JavaScript with `// @ts-check` for the demo, then TypeScript after it, while saying `tsc` without a framework was also reasonable. The project owner chose TypeScript for the first build: "for this current first build, i think typescript is good so it can catch a lot of issues early right".

**Implementation status:** Implemented — verified 2026-11-30: every page script is TypeScript compiled with `tsc` (strict, no output on type errors) into `bybe/static/js`; `tsc --noEmit` reports no errors.

**Context:**

- No frontend code exists yet (no `templates/` or `static/` folder), so changing the language now costs nothing to rewrite.
- The frontend is mostly "call the API, read the reply, update the screen". Most likely mistakes are wrong field names or forgetting that a value can be empty, which a type checker catches before the code runs.
- Browsers run only JavaScript, so TypeScript needs a compile step. Node.js and npm were not installed on the development PC (2026-11-30).
- The demo is about 2026-12-09, and Phase 7 is the largest remaining phase.

**Options considered:**

| Option | Setup | Catches mistakes early |
|---|---|---|
| A. Plain JavaScript (DEC-001) | None | No |
| B. JavaScript with `// @ts-check` and types in comments | None (built into VS Code) | Most of them |
| **C. TypeScript compiled with `tsc`, no framework (chosen)** | **Node.js, `package.json`, `tsconfig.json`, a watch terminal** | **Yes** |
| D. TypeScript with a framework (for example React with Vite) | Much more | Yes, but a change of architecture, not only of language |

**Decision:**

1. Frontend scripts are written in **TypeScript** and compiled to plain JavaScript with **`tsc`**. Flask serves the compiled files as static files.
2. **No framework and no bundler.** Pages are Flask (Jinja) templates with CSS; TypeScript adds behaviour to them.
3. **Types for the API's replies** are written to match the Flask routes, so the type checker can catch wrong field names. They are a promise, not a check of the real reply: each screen is still checked against the running server.
4. **Libraries keep working:** Mermaid.js (DEC-001) and any other JavaScript library can be used from TypeScript.

**Consequences:**

- **The developer installs Node.js (LTS)**, which brings `npm`; TypeScript is installed as a development dependency of the project.
- **New project files:** `package.json` and `tsconfig.json`. While developing, two processes run: `flask run` and `tsc --watch`.
- **Setup steps** (Node.js, the compiler) are added to the project's setup instructions.
- **`AGENTS.md` §3, `PROJECT_CONTEXT.md` §5, and the roadmap's Phase 7 tasks** now say TypeScript.
- **The backend, its tests, and the API** are unchanged.

**Open questions** (settled in `PROPOSE: Phase 7`):

1. Where the TypeScript sources live and where the compiled JavaScript goes (for example `frontend/src/` compiled into `bybe/static/js/`), and whether the compiled files are committed to Git or built on each machine.
2. The compiler settings, for example strict mode (Claude Code's leaning: strict on, so empty values must be handled) and ES modules in the browser.
3. Whether and how frontend code is tested (for example a small set of browser checks), alongside the existing pytest suite.

*Settled by DEC-033 (Accepted 2026-11-30):*
1. Sources in `frontend/src/`, compiled into `bybe/static/js/`, not committed.
2. `strict` mode and ES modules.
3. pytest for the page routes, `tsc` type checking, and a browser checklist. Automated browser tests wait for Phase 9.

**Paper differences:** the research paper's tools list JavaScript for the frontend. Added under "Paper Revisions Needed" (2026-11-30).

---

### DEC-033 — Phase 7: Frontend Build Plan
**Classification:** Working decision

**Decision status:** Accepted

**Approval source:** Project owner, 2026-11-30: "J1, demo date is 2026-12-05 but dont let that get in the way for stuff we should deliver or do, after which APPROVE", following `PROPOSE Phase 7`. Before that, the project owner chose to keep option A as proposed ("ok lets keep it as is"), with Lino reading every reply rather than planning his questions upfront. Approved scope: the plan below, with option A for the teaching chat and J1 for who writes the code.

**Proposal source:** Claude Code's `PROPOSE Phase 7` (2026-11-30). It reviewed the roadmap, DEC-029 to DEC-032, `docs/design/SCREEN_BRIEF.md`, the backend's routes and limits, and the project owner's Figma file "Bybe - High-Fidelity Wireframes": about 150 desktop screens, a Components page, and a Moodboard.

**Implementation status:** In Progress — Pass 1 (steps 7.1–7.9, with 7.8b and 7.8c) and the checkpoint verified 2026-11-30; the demo refinement steps 7.9b–7.9f and step 7.10 (as 7.10 and 7.10b) verified 2026-12-01 (`pytest` 779 passed, `tsc` clean, browser checks; see the roadmap's Phase 7 progress notes). Remaining: step 7.11 (the written browser checklist and basic accessibility). Lino's moods beyond the chat and "Name the egg" were not built (optional under DEC-037).

**Context:**

- **The Figma file covers the screen brief's 8 screens.** It also includes Jargon Buster, Analogy Craft, Mind Trace, Knowledge Check, and a first-time tutorial. Some screens show features the backend does not have, and the session plan list and several error screens are missing.
- **The approved teaching screen is a chat** (DEC-031 item 6), but the backend blocks short replies in three ways:
  - every explanation needs at least 25 words (`LESSON_MIN_WORDS`);
  - Lino hears each explanation on its own, without the earlier ones;
  - each explanation counts toward the session's 6-lesson cap (`SESSION_MAX_LESSONS`) and toward teaching XP.
- **Teaching-session requests** (decided 2026-11-30): with Lino reading every reply, a 3-concept session uses about 7–10 Gemini requests at 2 messages per concept, and 13–16 at the cap of 4. The Knowledge Check (Phase 6) adds 1–2 more. A cheaper design was considered and not chosen: Lino plans his questions upfront and the replies are read once at the end, about 2 requests per concept, but Lino could not react to what the student actually wrote.
- **The demo is on 2026-12-05.** The project owner asked that the date not get in the way of what should be delivered.

**Decision:**

1. **Pages:** separate Flask pages (sign-in, Home, Library, Teach, a session, Profile), each with its own TypeScript file calling the existing JSON API. There is no client-side router (DEC-032: no framework). Signed-out visitors to a page are sent to sign-in. The API keeps its JSON `401` reply.
2. **TypeScript layout** (settles DEC-032 open questions 1–2):
   - sources in `frontend/src/`, compiled into `bybe/static/js/`;
   - the compiled files are not committed: they are built with `npm run build`, or with `npm run watch` while developing;
   - `strict` mode, browser ES modules, and no output when there are type errors;
   - shared `api.ts` (one request helper: it always sends JSON and handles both error formats) and `types.ts` (reply types copied from the routes).
3. **Two passes, with a checkpoint** (settles DEC-030 open question 3):
   - **Pass 1:** every core screen works end to end, using the Figma colours, fonts, and layout.
   - **Checkpoint:** the core loop works in the browser.
   - **Pass 2:** the Figma details, Lino's moods and simple reactions, "Name the egg", and the phone layout. *(Amended 2026-11-30: no phone layout for now; see the amendment below.)*
4. **Teach Lino replies, brought forward from Phase 6** (option A; settles DEC-031 open question 8):
   - Lino hears the earlier messages on the same concept in the session.
   - Replies have a lower minimum than the first explanation. Both are settings, starting at 3 words for a reply, while the first explanation keeps 25.
   - The session cap counts concepts, not messages. Messages per concept have their own cap, starting at 4.
   - A conversation earns teaching XP once, as one lesson (DEC-031 item 4).
   - The student can move on at any time, and when Lino has nothing left to ask, the screen suggests moving on.
   - What stays in Phase 6: the planner choosing lesson types, the Knowledge Check, the other types, the opener's final minimum and the final cap (DEC-031 open questions 1–2), and renaming the stored `feynman` value (open question 9).
5. **Lino's art** (settles DEC-030 open question 2): the five placeholder expressions from the Moodboard (curious, happy, confused, thinking, sleepy) and the egg, as SVG files, until Jacob's illustrations are ready. One module maps Lino's mood to an image, so swapping the art is a small change. "Sleepy" is also used for "Lino is taking a nap". The duck photograph in the Figma screens is not used, because Bybe does not own it.
6. **Figma items with no backend:**

   | Item | Phase 7 |
   |---|---|
   | Report Card: XP, Mastery Points, streak, Lino's score, level and rank changes, time spent (from the session's start and finish times) | Built |
   | Report Card: retention score, session stars, letter grade, currency, the other lesson-type counts | Left out (do not exist; currency is Phase 8, the other types are Phase 6) |
   | Home: retention rate and the weekly Consistency Ledger | Replaced with existing data (streak, next review day, the pool's counts) |
   | Deleting a module | Later (needs backend rules for sessions, Lino's memory, and Mastery Points, and a non-punitive check); the design is kept |
   | Tutorial: "Name the egg" | Pass 2 (sign-up already takes Lino's name and colour) |
   | Tutorial: a first teach on a built-in sample concept, and the egg cracking | Later (needs backend work; the egg already hatches after the first finished session, DEC-029) |
   | Filler wording ("Est. 1926", "Wassup Homie", "Proof 084-B", and similar) | Replaced with the screen brief's plain wording |

7. **Missing screens** (the session plan list, "Lino is taking a nap", sign-in errors, explanation refusals) are built from the screen brief's wording in Pass 1. Figma designs for them are optional.
8. **Layout:** desktop first. The phone layout (the Figma phone tab bar) comes in Pass 2. *(Amended 2026-11-30: desktop only for now; the phone layout is deferred. See the amendment below.)*
9. **Testing** (settles DEC-032 open question 3):
   - pytest tests for the page routes (each page loads, and signed-out visitors are sent to sign-in), plus backend tests for item 4;
   - `tsc` type checking in every build;
   - a written browser checklist per screen, covering the main path and its error states.

   Automated browser tests wait for Phase 9.
10. **Who writes the code:** Claude Code builds each step and explains what is new; the project owner reviews and tests it in the browser (option J1).
11. **The demo** (settles DEC-030 open question 1): 2026-12-05. The date does not cut scope or lower the quality bar for what Phase 7 delivers. Whatever is finished and working by then is shown.

**Steps:**

| Step | Work |
|---|---|
| **Pass 1** | |
| 7.1 | Setup: `package.json`, `tsconfig.json`, build scripts; a pages blueprint, base template, and static files; sign-in redirects for pages; `api.ts`, `types.ts`; CSS colour and font variables; page-route tests |
| 7.2 | Sign up and Log in, with their errors |
| 7.3 | App frame (sidebar with the Active Pool) and Home |
| 7.4 | Library: list, Import (upload or paste, checking, review, save, with the error screens), module details, ticking concepts, subject area, adding to and removing from the Active Pool |
| 7.5 | Teach: the session plan ("Start session") and Choose what to teach |
| 7.6 | Backend: Teach Lino replies (item 4), with tests |
| 7.7 | The teaching chat, with "Lino is taking a nap" and the refusal messages |
| 7.8 | Seatwork, the answer reveal, the Report Card, and the level-up, rank-up, and streak moments |
| 7.9 | Profile (Lino's name and colour, titles, stats) |
| **Checkpoint** | The core loop works in the browser |
| **Pass 2** | |
| 7.10 | Figma styling; Lino's SVG moods and simple reactions; "Name the egg" (the phone layout was removed by the amendment below; DEC-037 focuses 7.10 on the demo screens, with moods and "Name the egg" optional, and adds steps 7.9b to 7.9e) |
| 7.11 | Browser checklist, basic accessibility (keyboard, focus, contrast), then `UPDATE` |

**Alternatives considered:**

- **For the chat:** option B kept the backend unchanged, so every message had to be a full 25-word explanation and the chat would not fit. Option C waited for Phase 6, so the demo would show a one-shot explanation.
- **For the pages:** a single-page app needed a hand-written router.
- **For the code:** J2 (worked examples, the student types the code) and J3 (a mix) teach more but are slower.
- **For the compiled JavaScript:** committing it is simpler to run, but the `.js` and `.ts` files can drift apart.

**Consequences:**

- **Amends DEC-028:**
  - follow-up replies have their own minimum;
  - Lino hears the earlier messages on the same concept;
  - `SESSION_MAX_LESSONS` counts concepts;
  - teaching XP counts a conversation once.
- **Settles:** DEC-030 open questions 1–3, DEC-031 open question 8, DEC-032 open questions 1–3.
- **DEC-029:** the tutorial screens with a sample concept are postponed (item 6).
- **The project owner runs `npm install` and `npm run build`** (or `watch`) after pulling, as well as `flask run`. Node.js v26.13.1 is installed (2026-11-30).
- **`PROJECT_CONTEXT.md` §7** describes the back-and-forth as Phase 6. Updating it needs the project owner's approval.

**Paper differences:** a lower minimum for replies in a Teach Lino conversation. This updates the "Explanation length" row under "Paper Revisions Needed" (2026-11-30).

#### Amendment (2026-11-30): no phone layout for now

**Decision status:** Accepted

**Approval source:** Project owner, explicit `APPROVE no phone layout, then update whatever needs to be updated for all docs`, 2026-11-30, after "no phone layout or mobile layout for now". Approved scope: Claude Code's recommendation, items 1 to 3 below.

**Decision:**

1. **No phone layout in Phase 7:** the Figma phone tab bar and any phone-specific screens are not built. Step 7.10 no longer includes a phone layout. Items 3 and 8 and the step table above are amended accordingly.
2. **The existing wrapping CSS stays:** pages already wrap so a narrow window does not scroll sideways. It costs nothing to keep and also protects narrow laptop windows. It is not a phone design, and phone widths are no longer part of the browser checks.
3. **Deferred, not dropped:** a phone layout can be proposed again after the demo.

**Consequences:** the roadmap's step 7.10 and its "responsive interfaces" task, and `docs/design/SCREEN_BRIEF.md` ("Works on a phone and a laptop"), are updated to say desktop only for now.

---

### DEC-034 — Imports Keep Only Concepts That Explain Something
**Classification:** Working decision

**Decision status:** Accepted

**Approval source:** Project owner, explicit `APPROVE: A + B + C for imports`, 2026-11-30, after Claude Code compared four options the same day. Approved scope: options A, B, and C below. It amends DEC-021 (concept segmentation and the import review).

**Proposal source:** The project owner, testing step 7.8 on the real site (2026-11-30), found that an imported handout's opening slide ("Opening Challenge: What happens if the university database disappears tomorrow?", with a few labels under it) had become a concept, "Introduction to Database Systems". Lino's seatwork then asked three questions about it, and every answer was "not taught", because the slide explains nothing. The project owner asked that Gemini "evaluate if a concept actually explains something, and it should only take concepts that are the core of what the PDF is teaching about".

**Implementation status:** Implemented — step 7.8b, verified 2026-11-30: tests for the `explains_something` flag, `NOTHING_TO_TEACH`, and "Leave this out" pass; live checks on real handouts were run when it was built.

**Context:**

- **How splitting works (DEC-021):** Gemini walks through the line-numbered material and labels each section with a concept title or "skip". The prompt's skip list covers cover pages, tables of contents, learning objectives, recaps, and references, but not icebreakers or discussion prompts, and nothing says a concept must explain something.
- **Skipped parts** are already kept and shown on the import review screen.
- **The offline split** (when Gemini is unavailable) groups pages by size and bookmarks, so it can't judge meaning.
- **After saving,** a concept can be unticked in Module details (only while the module is out of the Active Pool), so it is never planned or quizzed. That is the workaround for modules already imported.

**Options considered:**

| Option | What it does | Gemini cost |
|---|---|---|
| **A. A clearer prompt (chosen)** | A concept must explain something: a definition, how or why something works, a process, or a comparison. The skip list adds icebreakers and opening challenges, discussion or reflection questions, hooks and motivation slides, agendas, activities without explanation, quizzes, and "Questions?" slides | None extra |
| **B. A double check in the answer (chosen)** | For each concept, Gemini also answers whether it explains something. Code moves any concept marked false to the skipped parts, even if it was not labelled "skip" | None extra (the same request) |
| **C. The student can leave concepts out (chosen)** | On the import review screen, each concept has a "Leave this out" choice; concepts left out are not saved | None |
| D. Fix it at seatwork time | Write no questions for concepts that explain nothing | Not chosen: it treats the symptom, and the concept would still be planned and taught |

**Decision:**

1. **A:** the splitting prompt defines a concept as part of the material that explains something, and lists the kinds of material to label "skip" (above).
2. **B:** the splitting answer gives, for each concept, whether it explains something. Code moves the concepts marked false into the skipped parts, before grounding and saving, so the review screen shows them there.
3. **C:** the import review screen lets the student leave out any concept; the module is saved without it. At least one concept must remain.
4. **If nothing teachable is left** after A and B, the import says so in a friendly message instead of offering an empty module.
5. **Unchanged:** the offline split (C is its safety net), grounding (concept content stays exact source text), the request count, and modules already saved.

**Verification:** tests for the prompt, the answer shape, moving non-explaining concepts to the skipped parts, the nothing-left message, and leaving concepts out at review; then a live check on 2 or 3 real handouts without personal information, including the one that showed the problem (about 2 or 3 splitting requests).

**Consequences:**

- **Amends DEC-021:** a concept must explain something; the skip list grows; the answer shape gains a per-concept check; the review screen gains "Leave this out".
- **Phase 7:** built as step 7.8b (the import screen is from step 7.4).
- **Existing modules** keep their concepts; unwanted ones can be unticked in Module details.

**Paper differences:** the research paper does not describe concepts. The "Concepts" row under "Paper Revisions Needed" now mentions that only concepts that explain something are kept, and that the student can leave concepts out at review (2026-11-30).

---

### DEC-035 — Teach Lino Feels Natural
**Classification:** Working design direction

**Decision status:** Accepted

**Approval source:** Project owner, 2026-11-30. After the project owner chose "1. 5, 2. 6, 3. disregard notes for now, 4. 3 color states, yes, 5. flash lite", Claude Code summarised the package as a draft DEC-035, suggested folding in the "incomplete is not wrong" fix (A + B), and listed the next steps (commit step 7.9, `APPROVE: DEC-035 natural Teach Lino, with the wrong-idea fix A+B`, then implement). The project owner replied "do it for me", taken as the approval of the whole draft, including the wrong-idea fix. Approved scope: items 1 to 6 below.

**Proposal source:** The project owner, testing the teaching chat and seatwork on the real site (2026-11-30):
- "25 words minimum for the first explanation of a concept feels too harsh, i want it to feel natural";
- "Lino also feels like it just has ready made up questions for each one. after you explain a question, he just says ohhh wow, and doesnt truly care about what you say, just so he can get the second question in. It doesnt feel genuine, and its kinda boring";
- a guide of the topics a concept covers, "the topics should just show the names, and should update their color if a user (throughout the session, satisfactorily explains that concept for now)";
- a seatwork answer marked "Wrong" for an incomplete list: the student taught that a home router combines "DHCP, DNS, and more", and the notes list "routing, switching, wireless access, DHCP, and NAT". Listening had recorded it as a wrong idea, although nothing in it is false.

A reference desk with the student's notes while teaching was discussed and set aside for now.

**Implementation status:** Implemented — step 7.8c with its amendment, verified 2026-11-30: tests for the limits (5 words, 4 messages), the topic guide, the wrong-idea guards, "Lino gets it", and the prompts pass; browser checks of the topic guide (15 of 15) and of "Lino gets it" (25 of 25); live Flash-Lite checks of listening and grading (the router reply is not wrong, the stack mistake is caught, a full explanation ends with a question-free reply).

**Context:**

- **The opener's minimum** was 25 words (DEC-028), kept by DEC-033 until Phase 6; DEC-031 open question 2 planned to lower it.
- **Lino's prompt** asked for 1 to 3 sentences ending with one question about the most important missing point, so each reply read like "Ooh wow!" plus the next item on a list. He has no ready-made questions: Gemini writes each reply.
- **Wrong ideas** are checked by code only for quotes being real (DEC-026, DEC-028); whether the notes truly contradict the student is Gemini's judgement. A wrong idea brings the concept back the next day, tags it "Needs fixing", and lets grading say "Wrong".
- **Key terms** (2 to 6 per concept from the import) are copied from each concept's text; some are weak headings, such as "STUDENT RECORDS".

**Decision:**

1. **The first explanation of a concept needs 5 words** (was 25). Replies stay at 3. Texts under 12 words still skip the copy check (step 7.6).
2. **Up to 6 messages per concept** in a session (was 4). *Amended the same day: 4 messages, with Lino ending the conversation when he gets it (see the amendment below).*
3. **Lino's listening prompt is rewritten** so he engages with what the student said: he puts the student's idea in his own, slightly naive words for the student to confirm or correct; he digs into what was just said (why, how, an example) before moving to a new topic; he does not always end with a question; and he avoids filler praise. The listening model stays Flash-Lite (`GEMINI_LISTEN_MODEL`).
4. **Incomplete is not wrong (the wrong-idea fix, A + B):**
   - **A, listening:** a wrong idea is only a statement the notes say is false. A shorter or incomplete list, a vague phrase, or an extra item the notes don't mention is never a wrong idea; what is left out becomes a missing point.
   - **B, grading:** an answer that is right but incomplete, or that adds something the notes don't mention, is not "wrong": it is "correct" if its main idea matches the notes, and "not_taught" otherwise.
5. **A topic guide while teaching:** under the concept's title, the concept's topics (its key terms) are shown as names only, in three states: not yet (grey), mentioned (yellow), and explained (green), judged in the listening request Lino already makes each turn (no extra request), over the whole conversation. Code keeps only the concept's own topics, and a topic never goes back to a lower state within a session. Each session starts the guide fresh. The guide never shows seatwork questions.
6. **Better topics at import:** the splitting prompt asks for 3 to 6 key terms per concept that name the core ideas it teaches, still copied exactly from the concept's text. Existing modules keep their key terms; no database change.
7. **Set aside:** the notes drawer while teaching.

**Gemini cost:** shorter openers and up to 6 messages add about 1 or 2 requests per concept: a typical 3-concept session goes from about 7 to 10 requests to about 9 to 15. The topic guide and the wrong-idea fix add none.

**Verification:** tests for the new limits, the topic states (only the concept's topics, never going down), and the prompts; then live checks of the listening and grading prompts on the router example (it must not be wrong) and on a real mistake ("pop takes the plate from the bottom", which must still be caught), about 4 to 6 requests.

**Consequences:**

- **Amends DEC-028** (the opener's minimum; listening and grading rules), **DEC-026** (Lino's curiosity and what counts as a wrong idea), **DEC-033 item 4** (the starting values 25 and 4), and **DEC-034** (the import's key terms). **Settles DEC-031 open questions 1 and 2** (the turn cap and the opener's minimum).
- **Phase 7:** built as step 7.8c.

**Paper differences:** the "Explanation length" row under "Paper Revisions Needed" now gives 5 words for the first explanation; the topic guide is new (not in the paper). Updated 2026-11-30.

#### Amendment (2026-11-30): Lino stops when he gets it

**Decision status:** Accepted

**Approval source:** Project owner, explicit `APPROVE: B`, 2026-11-30. Option B, as Claude Code described it: Lino ends the conversation himself when he understands, decided by code, with the limit lowered to 4 messages. Approved scope: items 1 to 5 below.

**Proposal source:** The project owner, testing step 7.8c: "6 replies back and forth feels too much, it feels somehow like you are just chatting just to fill up the limit". Claude Code compared three options: A, only lowering the limit; B, Lino stopping when he gets it; C, the student deciding when to move on (already possible).

**Context:** Lino never decided that he understood, so he asked a question every turn until the last message, and "N replies left" read like a quota. DEC-031 item 2 had planned the conversation to end early "when Lino has no open needs", which the Phase 6 roadmap still listed.

**Decision:**

1. **Lino gets it (decided by code, not by Gemini's word):** after a message, every one of the concept's topics is "explained" in the topic guide, and the message has no verified wrong idea. For a concept without topics, the test is no verified wrong idea and no missing points.
2. **When he gets it, Lino says so** ("Ohhh, I get it now!"-style, in his own words) and asks no question. The listening answer includes a second, question-free reply for this case, and code picks which reply to use, so no extra request is made. The "Next concept" button (or "Finish session" on the last concept) is highlighted.
3. **The student can still add more** after Lino gets it, up to the limit. Nothing is locked.
4. **Up to 4 messages per concept** in a session (amends item 2, which said 6). The count of replies left is shown only when one reply is left. Lino's thank-you on the last message stays.
5. **Rewards don't change.** XP never depends on Lino getting it (DEC-031 item 4), and the topic guide and the wrong-idea rules stay as decided above.

**Rationale:** the conversation ends when the teaching is done rather than when a counter runs out. Basing "gets it" on the topic guide and on code-checked wrong ideas keeps it predictable and hard to talk Lino into. Whatever Lino still lacks at the end stays in his memory for the later lesson types (DEC-031 item 2), so one conversation doesn't have to cover everything. Fewer turns also mean fewer Gemini requests.

**Alternatives considered:** A, only a lower limit (simplest, but still a countdown, and a clear explanation still gets extra questions); C, the student always choosing when to move on (already possible, but feels like walking away from Lino); letting Gemini alone say when Lino is satisfied (no code rule, but easier to sway, which DEC-031 avoids).

**Gemini cost:** about 1 to 4 listening requests per concept, often fewer than before: a typical 3-concept session is about 6 to 13 requests.

**Consequences:** brings DEC-031 item 2's early ending forward from Phase 6 into Phase 7 (built in step 7.8c). The Phase 6 task for Teach Lino keeps the correction ladder and choosing lesson types from Lino's needs. Updates the "Explanation length" row under "Paper Revisions Needed".

**Paper differences:** the paper's Socratic mode has no end rule. Covered by the updated "Explanation length" and "Learning modes" rows.

---

### DEC-036 — Clearer Sessions: One Focus Module for New Concepts
**Classification:** Working decision

**Decision status:** Accepted

*Amended by DEC-037 (Accepted 2026-11-30): sessions start from a module the student picks; the rotation below becomes a "Next up" suggestion, and the pool-wide session is removed.*

**Approval source:** Project owner, explicit `APPROVE then commit and push`, 2026-11-30, right after `RECORD PROPOSAL` recorded this proposal. Approved scope: the proposal below (option C, items 1 to 5). The approval did not answer the open questions, so they stay open and are settled before or during `IMPLEMENT` (the new name, open question 1, is the project owner's choice).

**Implementation status:** Implemented, as amended by DEC-037 — step 7.9c, verified 2026-12-01: "Studying Now" in the app's text, "Next up" on the most urgent module card and on Home, and the session plan grouped into "Quick reviews" and "New in <module>" with Lino's summary line (tests and a browser check, 19 of 19). The rotation uses `last_graded_on` ("studied longest ago"), so no database change was needed (open question 2).

**Proposal source:** The project owner, 2026-11-30: "I feel like the active pool is confusing, since it combines multiple concepts from different modules into one session, any improvements or revisals we could do?" Claude Code compared four options in discussion, then in `PROPOSE: clearer sessions`. Recorded by `RECORD PROPOSAL`, 2026-11-30.

**Context:**

- "Start session" (DEC-029, `bybe/progress/planner.py`) plans 3 lessons (`PLAN_MAX_LESSONS`): up to 2 due reviews first (`PLAN_MAX_REVIEWS`: wrong ideas Lino believes, then the most overdue), from any pool module; then new concepts **taking turns between the pool's modules**; none while 8 or more reviews are overdue (`PLAN_NO_NEW_WHEN_OVERDUE`).
- With 3 modules and nothing due, a session is one new concept from each module (for example Stacks, then Routers, then SQL): the most subject-jumping possible, with nothing on screen explaining why these concepts were picked together.
- "Active Pool" is an abstract name for "the modules I'm studying now".
- "Choose what to teach" already teaches one module at a time.

**Options considered:**

| Option | Idea | Benefits | Risks and cost |
|---|---|---|---|
| A | One module per whole session, reviews included | Most focused; simplest to explain | Reviews due in other modules wait; a wrong idea Lino believes could stay longer |
| B | Keep the mix; group lessons by module and show reasons | Smallest change | Still jumps between subjects |
| **C (recommended)** | New concepts from one focus module per session; reviews from any module, grouped and labelled | Focused new learning while reviews stay on schedule; matches research that new material is learned better in blocks and mixed reviews help memory and telling topics apart | Moderate planner change; amends DEC-029 |
| D | Remove the pool: the student picks a module each time, plus a separate "Review" button | Very clear | Large redesign of Home, the sidebar, the planner, DEC-025 and DEC-029 |

**Proposal (option C, with B's labels and a clearer name):**

1. **One focus module per session:** all new concepts in a "Start session" plan come from one pool module. **Rotation:** the focus module is the pool module with untaught (ticked) concepts that has gone longest without a new concept being taught; pool order breaks ties. It changes only after teaching, so refreshing the page doesn't reshuffle the plan.
2. **Reviews unchanged:** wrong ideas first, then the most overdue, from any pool module, before new concepts; the catch-up rule (8 or more overdue: reviews only) stays.
3. **The plan screen explains itself:** lessons grouped under headings (for example "Quick reviews" and "New in Data Structures"); each lesson shows a short reason ("Lino believes something wrong", "Due for review", "New"); Lino's line sums up the session ("Today: new ideas from Data Structures, plus 2 quick reviews").
4. **Rename "Active Pool" in the app's text** to a plainer name (for example "Studying now" or "My courses"; to be chosen). Code, routes, and database names stay.
5. **"Choose what to teach" is unchanged.**

**Rationale:** removes the subject-jumping for new material, the hardest kind of learning, without delaying reviews; the labels answer "why these concepts?"; a plain name makes the pool understandable without explanation. Phase 6's quicker review lesson types will make a mixed review block lighter over time.

**Affected components:**

- `bybe/progress/planner.py` (`plan_session`; `taking_turns` is no longer used for new concepts), which needs each module's last new-concept date, taken from Lino's memory if its dates allow (open question 2);
- the session plan screen (`teach.html` / `teach.ts`, grouping and reasons), and the Home, sidebar, Library, and dialog text for the rename;
- tests: `test_planner`, `test_progression_guarantees` (every pool module must still get its turn), and `test_pages`.
- No Gemini cost change.

**Consequences if accepted:**

- **Amends DEC-029:** "new concepts taking turns between modules" becomes "one focus module per session, rotating". DEC-025's Active Pool itself stays.
- The "Choosing and focusing concepts" row under "Paper Revisions Needed" is updated (the paper does not describe this level of detail).
- `docs/ROADMAP.md` gains a Phase 7 step for it, placed by the project owner.

**Open questions:**

1. The new name for the Active Pool.
2. Whether the rotation can use existing stored dates (Lino's memory), or needs a new stored date per pool module (a database change).
3. Whether Home shows the next focus module before starting ("Next up: Data Structures").
4. Where it goes in Phase 7: before or after 7.10.

**Open questions settled** by the project owner, 2026-11-30 ("1. Studying Now 2. before 7.10 3. yes"):

1. The Active Pool is called **"Studying Now"** in the app's text.
3. **Yes:** Home shows the next focus module before starting ("Next up: Data Structures").
4. **Before 7.10**, as step 7.9b.

Open question 2 (whether the rotation can use Lino's memory dates or needs a new stored date) is checked in the code at implementation.

---

### DEC-037 — Demo Refinement: Module-Started Sessions and Fair Corrections
**Classification:** Working decision

**Decision status:** Accepted

**Approval source:** Project owner, 2026-11-30: "1. laptop 2. yes, remove it, APPROVE", after Claude Code's `PROPOSE: Refining Bybe's Core Learning Experience Before the Demo` and the follow-up on the import evaluation ("use the ones weve already used"). Approved scope: the consolidated proposal (items 1 to 8 below), with the open questions answered: the demo runs on the project owner's laptop; the global mixed session is removed; the import evaluation reuses the modules already imported.

**Implementation status:** In Progress — items 1 to 7 verified 2026-12-01 (steps 7.9b–7.9e), and the core of step 7.10 on the demo screens verified 2026-12-01. Remaining under item 8: step 7.11, the tested sample module, the backup recording, and the Knowledge Check stretch goal.

**Proposal source:** The project owner's `PROPOSE` of 2026-11-30, with 14 concerns about making the existing learning experience cohesive, intuitive, reliable, and enjoyable before the demo on 2026-12-05, keeping the Active Pool and avoiding a major overhaul. Claude Code checked the repository and the accepted decisions, and found that several concerns were already decided or built (DEC-026, DEC-027, DEC-031, DEC-035), and one real gap: `lino_believes` in `bybe/lessons/grading.py` collects every verified wrong idea from every message about a concept, so a mistake the student corrects later in the conversation is still believed at seatwork.

**Decision:**

1. **Sessions start from a module.** The Teach page lists the Active Pool's modules as cards (the pool is called "Studying Now" in the app's text, DEC-036). Each card has one main button, **Start** (or **Continue** for an unfinished session), and a small "Choose concepts…" link to the existing "Choose what to teach" pages. Lino plans within the chosen module with the existing rules: wrong ideas Lino believes first, then the most overdue reviews, then new concepts in module order, up to 3 lessons.
2. **The global mixed session is removed.** DEC-036's rotation becomes a **"Next up" suggestion**: the most urgent module (a wrong idea Lino believes, then the most overdue review, otherwise the module that has waited longest for a new concept) has a highlighted card, and Home shows "Next up: <module>".
3. **The catch-up rule counts per module:** 8 or more overdue reviews in the chosen module mean reviews only, so a neglected module never blocks new concepts in another. Reviews in other modules stay due and show on their own cards; Mastery Points keep their existing gentle fading, and Pause (already built) still freezes a module for 30 days. The review ladder and decay are unchanged.
4. **Module progress, derived from existing data:** each card shows "N of M introduced" (ticked concepts Lino has a memory of) with a simple bar, plus one quiet line of due reviews, new concepts left, and concepts needing fixing. Introducing a concept is shown apart from retaining it (due reviews). No new points system or table.
5. **A corrected mistake is no longer believed.** In the listening request Lino already makes, he also receives the verified wrong ideas from earlier messages about the concept and reports which ones the newest message corrects; code accepts a correction only if it matches one of those earlier wrong ideas, and leaves corrected ideas out of what Lino believes at seatwork, in his memory, and in "Needs fixing". No extra request.
6. **A tidier teaching screen:** the word count shows only while the text is under the minimum or over the maximum, plus "last reply"; the topic legend is made smaller. The topic guide keeps showing names only, never definitions or answers.
7. **A live evaluation pass before any prompt change**, with scratch scripts (no app code, nothing saved to the database): about 10 Teach Lino conversations (short, incomplete, a valid analogy, other wording, a real mistake then a correction, a correct fact outside the notes) and the same cases graded; the current splitting prompt run on the saved text of the modules already imported (2, 3, 5, 6, and 7; module 4 shares module 6's text, and they were split into 9 and 30 concepts); and Gemini request counts (logical requests and actual attempts) for representative sessions. Prompt changes, if any, are made only on its findings and re-checked with the same set.
8. **Demo scope:** the essentials are items 1 to 7, the core of step 7.10 on the demo screens (Teach, the session, results, and Home), `UPDATE`, step 7.11, a tested sample module, and a backup demo recording. **Knowledge Check is a stretch goal**, built only if the essentials are done and stable by about 2026-12-03; the other lesson types follow after the demo in DEC-031's order. Lino's moods and reactions, "Name the egg", and removing the separate plan step are optional. **Security:** the demo runs locally, so login rate limiting and `Secure` cookies are deferred until Bybe is hosted publicly.

**Rationale:** a student picks what they want to study and Lino handles the rest, which removes subject-jumping and the overlapping start options without changing the Active Pool, the review ladder, or the lesson-type decisions. Per-module catch-up keeps the non-punitive principles when a student focuses on one subject. Fixing corrected mistakes keeps evaluation fair while keeping its grounding. Measuring before tuning avoids prompt changes that fix one case and break another.

**Alternatives considered:** DEC-036 as accepted (Lino rotates the focus module; the student can't simply pick a module); keeping the global mixed session as a secondary option (two equal main actions again); removing the Active Pool (a large redesign before the demo); a topic-based correction rule (simpler, but topics are broader than single ideas).

**Consequences:**

- **Amends DEC-036:** the rotation becomes the "Next up" suggestion; its name ("Studying Now") and "Next up" on Home stay; its step 7.9b is replaced by the steps below.
- **Amends DEC-029:** no pool-wide "Start session"; the catch-up rule counts per module.
- **Amends DEC-028/DEC-035's listening** (corrections of earlier wrong ideas) and **DEC-033's step list**: 7.10 focuses on the demo screens, with "Name the egg" optional.
- **Roadmap (Phase 7):** 7.9b fair corrections; 7.9c module-started sessions; 7.9d the tidier teaching screen; 7.9e the live evaluation; then 7.10, 7.11 with demo preparation, and Knowledge Check as a stretch goal.
- `PROJECT_CONTEXT.md` may describe the session builder as pool-wide; updating it needs the project owner's approval.

**Paper differences:** the "Choosing and focusing concepts" and "Evaluation of explanations" rows under "Paper Revisions Needed" are updated (2026-11-30).

---

### DEC-038 — Misconception Handling: Lino Questions Mistakes, Checks the Notes, and Shows Them

**Classification:** Working decision

**Decision status:** Accepted

**Approval source:** Project owner, 2026-12-01: "approve, then implement the next step", replying to Claude Code's recommendation "`APPROVE: A + B + C first, then the misconception evaluation (Flash-Lite vs Flash), before 7.10`". Approved scope: items 1 to 5 below.

**Implementation status:** In Progress — items 1 to 3 implemented (step 7.9f, verified 2026-12-01: tests, a browser check of the Report Card, and live checks), and item 4's evaluation run (step 7.9e: Flash-Lite caught 9 of 9 mistakes and flagged 0 of 6 fair answers; Flash timed out on 14 of 17 listening attempts). Remaining: the project owner's choice of listening model and any rule changes (item 4).

**Proposal source:** The project owner, 2026-11-30: "the user can be really wrong in teaching a concept to lino, but it Lino still just goes with it as if you are correct. the seatworks at the end only reveal what stuff you didnt teach, not what stuff you taught wrong", and "this feels like a real core problem for this bybe system". Claude Code read the latest sessions in the development database (read only) and found three problems:

- **Lino plays along with a caught mistake:** listening verified "ARP request uses the three way handshake" as a wrong idea, but Lino's reply took it as true ("How does that handshake actually start…?").
- **A mistake shows only if a seatwork question lands on it:** a "wrong" verdict needs a seatwork question about the same passage, and the results page does not list what Lino believes, so DEC-026 item 6's promise "No wrong idea leaves a session unmarked" is not kept.
- **Some mistakes are missed:** subtle statements (for example, that IP addresses identify networks, and that MAC addresses are alphanumerical) were not flagged by listening, and Lino's answers repeating them were graded correct. This is the cost of DEC-035's "incomplete is not wrong" leniency together with Flash-Lite, and needs measuring before rules change.

**Decision:**

1. **A, Lino questions the mistake (correction ladder step 1, DEC-026 item 6):** when listening finds a wrong idea, Lino does not go along with it. He is puzzled by that exact statement and asks one question built only from what the student said (an odd consequence of it, or a conflict with something else they said), so the student can catch it. He still never teaches, corrects, or states facts the student did not say.
2. **B, Lino checks the notes (correction ladder step 2, brought forward from Phase 6):** if a verified wrong idea is still believed after the student's next message (not corrected), Lino quotes the student's own notes once for it: "Hmm, wait. Your notes say "…". Did I mix something up?" The quote is the wrong idea's notes quote, already verified by code, so no extra request is made. It is not used on the last message about a concept (the results show it instead).
3. **C, "Lino got mixed up" on the results (correction ladder step 3):** the results list every wrong idea Lino still believes about each concept, with the student's words and what the notes say, whatever seatwork questions were picked. No Gemini request.
4. **A misconception evaluation follows** (scratch scripts, nothing saved): about 15 test explanations (clear mistakes, subtle mistakes, incomplete but right, a correct extra, and corrections), each run through listening and grading on Flash-Lite and on Flash, counting mistakes caught, fair answers wrongly flagged, and response time. The project owner then chooses the listening model and any rule changes from the results.
5. **Order:** this work (step 7.9f, then the evaluation inside step 7.9e) comes before 7.10; if time runs short before the demo, styling is trimmed first.

**Rationale:** learning by teaching only works if a mistake taught to Lino is noticed and shown; otherwise Bybe reinforces it and rewards it. Steps 1 to 3 of the correction ladder were already accepted in DEC-026; the conversation built in Phase 7 makes step 2 possible now. Measuring detection before tightening rules avoids bringing back unfair "wrong" verdicts for incomplete answers (DEC-035).

**Alternatives considered:** a fourth, red topic chip for "mixed up" (an immediate signal, but the project owner chose three states in DEC-035; can be proposed later); making listening and grading stricter at once (catches more, but brings back unfair verdicts before anything is measured); a seatwork question written for each mistake (always marked by a verdict, but extra requests).

**Consequences:**

- **Implements DEC-026 item 6 steps 1 to 3**; step 2 moves from Phase 6 to Phase 7.
- **Roadmap (Phase 7):** a new step 7.9f before 7.9e; 7.9e gains the misconception evaluation.
- The topic guide and "Lino gets it" rules of DEC-035 and DEC-037 stay: a believed wrong idea already keeps its topic below "explained" and stops "Lino gets it".

**Paper differences:** the research paper has no correction ladder; covered by the "Evaluation of explanations" row under "Paper Revisions Needed" (correction ladder for wrong ideas).

---

### DEC-039 — Fair Seatwork: Grade by Meaning, Count the Whole Session, Ask About What Was Taught

**Classification:** Working decision

**Decision status:** Accepted

**Approval source:** Project owner, 2026-12-02: "approve then implement", replying to Claude Code's suggested `APPROVE: fair seatwork 1–4`. Approved scope: items 1 to 4 below.

**Implementation status:** Implemented — step 7.9g, commit `182abfd`, verified 2026-12-02 (`pytest` 830 passed, 9 deselected; `tsc --noEmit` with no errors; `flask db current` at `b41c7e2d9a10 (head)`, `flask db check` with no new operations; browser checks with headless Edge against throwaway servers when the step was built).

**Proposal source:** The project owner, 2026-12-02: "you could basically be knee deep and correct about deep dives into a specific topic you know, but if you didnt hit the guide keywords at the top there is a big chance you will fail the seatwork ... it feels unfair". Claude Code read session 23 in the development database (read only): six seatwork answers, all "not taught", for good teaching about classes and objects. Three causes: a correct answer given while teaching another concept did not count (grading looked only at the concept's own conversation); a correct answer in different words ("a blueprint" and "an instance", both in the notes) was compared only with the one passage the question was written from ("type" and "value"); and the questions were picked from the notes regardless of what was taught, so detailed teaching of other parts earned nothing.

**Decision:**

1. **Grade by meaning against the whole notes:** an answer is "correct" when the student's teaching answers the question correctly and the notes support it anywhere in the concept's notes, even in other words or a different correct framing. The code's evidence check (the student's quote must be found) and the two-check rule for "wrong" (DEC-028) stay.
2. **Count everything taught in the session:** Lino learned all of it, so a quote from any concept's conversation in the session counts as evidence for any question.
3. **Ask about what was taught:** all of a concept's stored seatwork questions are graded in the one grading request; code then chooses the ones that count (still at most 3 per concept and 6 per session, DEC-029): questions Lino could answer from what he was taught (correct, wrong, or unsure) first, in the usual order (a question about a wrong idea first), and only if there are too few, one "stretch" question about a part not taught. A concept with nothing answered counts one stretch question.
4. **Topic guide in any words:** a topic counts as explained when the student gets the idea across in any words, without needing the topic's own term; new imports ask for topics phrased as short phrases that name ideas ("independent state") rather than single general words ("type", "value").

**Rationale:** Lino's seatwork should show what the student taught him, not whether the student happened to use the notes' wording or reach the parts the question bank was written from. Gaps still show: through at most one stretch question per concept, Lino's notes on the Report Card, and the review schedule.

**Alternatives considered:** not counting "not taught" answers in the score at all (simplest, but a student who taught little could score full marks); a keyword match between the teaching and each question's passage to pick questions (no request change, but brittle with different wording); a separate Gemini request to choose questions (more accurate, but one more request per session).

**Gemini cost:** none extra; the grading request carries more questions (up to 5 per concept instead of up to 3), so it is a little longer.

**Consequences:**

- **Amends DEC-026 and DEC-028** (which seatwork questions count, and what counts as evidence and as "correct") and **DEC-035** (the topic guide's "explained", and the import's key terms).
- Lino's score and the review ladder (DEC-029) use the chosen questions; a session that taught little of a concept still counts one "not taught" question for it.

**Paper differences:** covered by the "Evaluation of explanations" row under "Paper Revisions Needed" (updated below).

---

### DEC-040 — Lino Guides Toward the Topics: Opening Questions and Topic Nudges

**Classification:** Working decision

**Decision status:** Accepted

**Approval source:** Project owner, 2026-12-02: "yes but remember for reviews it should also consider what lino only knows for now", replying to Claude Code's revised proposal ("the opening question should be related to the context of the title not just the title itself as well as the concepts"). Approved scope: items 1 to 3 below, with the owner's condition that a review's question uses only what Lino knows.

**Implementation status:** Implemented — step 7.9h, commit `54b11f4`, verified 2026-12-02 (`pytest` 830 passed, 9 deselected; `tsc --noEmit` with no errors; `flask db current` at `b41c7e2d9a10 (head)`, `flask db check` with no new operations; browser checks with headless Edge against throwaway servers when the step was built).

**Proposal source:** The project owner, 2026-12-02: "linos first message is always just what is (title of concept), sometimes the title is lowkey not good for a question ... lino should ask questions that guide toward covering topics that the concepts we have contain". The opening line was a fixed sentence with the title inserted ("I think I remember Introduction to Database Systems... can you remind me?"), and DEC-035's honesty rule kept Lino's later replies from pointing at topics the student had not covered.

**Decision:**

1. **Opening questions written for the session:** when a session is started (not in the free plan previews), one Gemini request (the listening model, a 10-second limit) writes Lino's opening question for each of its lessons. The question fits what the concept is about (the meaning of its title and module, not just the title's words) and points at one of its topics. It is saved in the session's plan in place of the fixed line.
2. **Only what Lino knows:** Gemini never sees the notes. For a new concept it gets the title, the module's title, and the topics (the names shown in the topic guide), and Lino states no facts, only asks. For a review or practice, it also gets what the student taught Lino the last time the concept was graded (their messages in the latest finished session that taught it, at most 4), and Lino may recall only that. For a "Needs fixing" lesson, it also gets the wrong idea Lino still believes, which he mentions, puzzled, without saying it is wrong or giving the answer (DEC-038).
3. **Topic nudges in the conversation:** when the student's newest message is clear to Lino and has no wrong idea, and a topic is still "not yet", Lino may ask about one such topic by its name only ("What about independent state? I haven't heard of that yet."), never saying what it means.

If Gemini is unavailable, slow, or gives an unusable question (empty, not a question, over 40 words), that lesson keeps the fixed line; starting a session never fails because of this.

**Rationale:** the first question sets the direction of the conversation; a question that fits the concept and names a topic gives the student a clear place to start, and the topic nudge helps cover the topic guide without Lino teaching. Naming a topic shown in the topic guide reveals nothing new to the student.

**Alternatives considered:** fixed sentences with a topic inserted (free, but cannot fit the meaning of the title); a question written once per concept when the notes are split (more natural, but needs a database column and helps only new imports); sending the notes to Gemini (better questions, but Lino could give away the notes).

**Gemini cost:** one extra listening-model request each time a session is started (none for the plan previews on Home and Teach). Starting a session takes about 1 to 2 seconds longer, at most the 10-second limit before the fixed lines are used.

**Consequences:**

- **Amends DEC-035's honesty rule:** Lino may name a topic from the topic guide when asking about it; he still never states anything from the notes.
- **Amends DEC-036 item 3 / DEC-037** (Lino's lesson lines): the fixed lines remain the plan previews' lines and the fallback.
- A new setting, `GEMINI_OPENER_TIMEOUT_SECONDS` (10); the opener uses `GEMINI_LISTEN_MODEL`, so `.env` needs no change.

**Paper differences:** covered by the "Evaluation of explanations" row under "Paper Revisions Needed" (updated below).

---

### DEC-041 — Readable Notes: a Reading Version From the PDF's Structure, and a Notes Reader

**Classification:** Working decision

**Decision status:** Accepted

**Approval source:** Project owner, 2026-12-02: "lets do B", choosing option B of Claude Code's proposal (keep the PDF's structure at import) over A (format the plain text when shown) and C (Gemini rewrites the notes).

**Implementation status:** Implemented — step 7.9i, commits `4b39bc5` and `2ab4c9a` (the amendment: guessing from the text, and the study sheet in the concept pop-up in place of the Notes page), verified 2026-12-02 (`pytest` 830 passed, 9 deselected; `tsc --noEmit` with no errors; `flask db current` at `b41c7e2d9a10 (head)`, `flask db check` with no new operations; browser checks with headless Edge against throwaway servers when the step was built).

**Proposal source:** The project owner, 2026-12-02: "for the importing of modules and splitting to concepts, can we make it so that the content found within is structured and stored better and not just some text, because i kind of want it to also be a place where users can study their notes, so readability matters. while still preserving the imported material".

**Decision:**

1. **Plain text stays the source of truth:** a concept's `content` is still the exact text cut from the material (DEC-021); grading, Lino's listening, and every quote check keep using only it.
2. **A reading version from the PDF's structure:** when a PDF is read, each line's look is kept: a heading (a font bigger than the body text, ranked by size into levels, or a short bold line standing alone), a bullet (a bullet symbol, including icon-font ones, a dash, or "1."), code (a monospace font, keeping its indentation), or text, and where each PDF text block starts. At import, each concept gets a reading version built from its exact text and those styles: headings, paragraphs (lines the PDF wrapped joined back together), lists (with nesting), and code blocks.
3. **The same words, always:** the reading version is kept only if it holds exactly the content's words in the same order (spaces, case, bullet symbols, and hyphens aside), both when it is built and when the browser sends it back on save; otherwise the concept has none. It is stored in a new column, `concept.reading` (JSON, empty for pasted text and for concepts saved before it).
4. **A Notes reader:** each module has a Notes page (from "Read the notes" on the module page): a contents list beside the concepts in order, each with its topics, its reading version (or its plain text, split at blank lines), and its topics marked where they appear. Nothing on it is sent to Gemini.

**Amendment (2026-12-02, after the owner's checks of real handouts: "its ugly, not even close to readable. i want it to feel like an actual thing you could read still"):**

5. **Guessing from the text fills the gaps:** where the PDF gives nothing more than "a new block of text", and for pasted text and concepts saved before reading versions were kept, the structure is guessed from the text itself: bullets by their symbol (including dingbats such as "❑" and "➢", and several on one line) or number (a number on its own line joins its text), a short line repeated on many slides as a small label, a short line in capitals or Title Case without punctuation as a heading, and broken lines joined into sentences. Concepts without a stored reading version get one guessed when the Notes reader is shown, so existing modules are readable without importing them again. Lines that are only arrows or bullets leave no empty items (symbols are not words). The same-words check still applies.
6. **In the concept pop-up, as a study sheet, not a separate page** (the owner, 2026-12-02: "i dont like a seperate note reader, i just want to be able to read it in library when you click the arrow next to concepts"; style chosen: "Study sheet"): the Notes page of item 4 is removed. The module API sends each concept's reading version (stored, or guessed from its text), and the concept pop-up on the module page and in the import preview shows it as a study sheet: a short heading (or a repeated caption) and its text side by side as a row, a caption such as "Example DBMS" beside its term, three or more short headings in a row (a diagram's boxes) as a row of tags, bigger headings as sections, and lists and code as they are. Topics are marked in the body text only.

**Rationale:** students can study their own notes in Bybe, in a readable form, without any risk to the material: the structure comes from the PDF itself and from the text, never from Gemini, and a code check guarantees the words are unchanged.

**Alternatives considered:** formatting the plain text when shown (A: no database change and works for old modules, but it guesses, since the PDF's fonts are gone); Gemini rewriting each concept as formatted text (C: the best-looking, but it could change or drop the material, and costs a large request per import).

**Gemini cost:** none.

**Consequences:**

- **A database migration** (`b41c7e2d9a10`, adds `concept.reading`); `flask db upgrade` must be run on the development database.
- Modules imported before this, and pasted text, show their plain text in the reader; re-importing a PDF gives it a reading version.
- Code lines written with spaces for indentation now keep those spaces in `content` too (the words are unchanged).

**Paper differences:** the research paper has no way to read the notes as a study sheet; covered by the "Concepts" row under "Paper Revisions Needed" (updated below).

---

### DEC-042 — Phase 6: Lesson Types Chosen by Lino's State

**Classification:** Working decision

**Decision status:** Accepted (items 2 and 3 amended by DEC-043, 2026-12-02: follow-ups are detours inside the Teach Lino chat, whenever Lino's state calls for them)

**Approval source:** Project owner, 2026-12-02: "record then approve", after `PROPOSE: Phase 6` the same day. Approved scope: the whole decision below, with Claude Code's recommendations for the open questions (section "Settled open questions") and the build plan (item 9).

**Implementation status:** Implemented, with items 2 and 3 as amended by DEC-043 — steps 6.1 (`3401512`), 6.2 (`76fe509`), 6.3 (`dfb853d`), 6.4 (this UPDATE's commit), and 6.5 (`500e2aa`), verified 2026-12-02 (`pytest` 956 passed, 9 deselected; `tsc --noEmit` with no errors; `flask db current` at `580c198fb3ee (head)`, `flask db check` with no new operations; browser checks with headless Edge against throwaway servers with fake Gemini answers for each step, and live Gemini checks on Flash-Lite). Figma's "Replay example" was removed at the owner's request; `PROJECT_CONTEXT.md` §4 still needs updating with the owner's approval.

**Proposal source:** The project owner, 2026-12-02: "the lesson types should be decided depending on linos state, if hes confident he could try it himself, if he doesnt understand a jargon then jargon buster, if he wants more clarification then analogy, but main core is the back and forth still", and earlier: "make sure their design fits the ones assigned in figma, and then lets also add the seperate +xp and +mp for every concept explained or topic". Claude Code reviewed the Figma sections "Session — Jargon Buster", "Session — Analogy Craft", "Session — Mind Trace · Spot the mistake", "Session — Knowledge Check", and the frames "SESSION — XP gained" and "SESSION — XP and MP gained", and proposed this in `PROPOSE: Phase 6`.

**Context:**

- Teach Lino's back-and-forth is built (Phase 7: replies, the message cap, ending early when Lino gets it, DEC-035; the correction ladder's puzzled question and notes check, DEC-038; opening questions, DEC-040).
- DEC-026, DEC-027, and DEC-031 approved the five lesson types and that no type is ever forced (DEC-029), and left open questions for `PROPOSE: Phase 6`.
- Lino's listening already reports, each message: wrong ideas, unexplained terms, each topic's state (explained, mentioned, not yet), a simplicity score, and code decides "Lino gets it".

**Decision:**

1. **Teach Lino's back-and-forth is the core of every concept.** Every concept starts with it, as today.
2. **When it ends, Lino offers at most one follow-up for that concept in the session, chosen by code from his state:**

   | Lino's state after the back-and-forth | Follow-up | Signal (code, not Gemini's opinion) |
   |---|---|---|
   | Still believes a wrong idea | none: it stays in Teach Lino (DEC-038's correction ladder) | a believed wrong idea |
   | Did not understand a word | **Jargon Buster** on that word | an unexplained term from listening |
   | Wants more clarification | **Analogy Craft** | a topic only "mentioned", or a simplicity score below about 0.4 |
   | Confident | **Lino Tries It** | "Lino gets it" (every topic explained, no wrong idea), and the concept suits a table, code, or a flowchart |

   When several apply, the order is: wrong idea, then word, then clarification, then tries it.
3. **The follow-up is offered, never forced:** Lino asks in the chat in his own words ("I keep tripping over 'foreign key'... can you bust that jargon for me?"), with "Let's do it" and "Next concept". What is left stays in Lino's memory (`open_needs`) and is offered again at the next review.
4. **Each type follows its Figma frames, with Bybe's own SVG Lino** (not the Figma placeholder photo):
   - **Jargon Buster:** Lino holds a card with the term; the student explains it in a sentence or two; a "What Lino understood" card follows, and the card splits when he gets it. One term per Jargon Buster. 1 request.
   - **Analogy Craft:** the ticket ("The concept" and "Your analogy", with the "works like" stamp); the student describes how they work the same way; Lino lines up the matching parts and replies, asking a clarification only when part of the analogy is vague or misleading (DEC-027 item 4). The student makes the analogy. 1 request, plus 1 only for a clarification.
   - **Lino Tries It:** "Lino's first attempt" as a data table, code with its output per step, or a flowchart (Mermaid.js); the student selects the mistake, gets a hint if wrong, then "Mistake spotted", "Lino tries again" (the fixed version), and "Replay example". Gemini writes the attempt, the mistake, the hint, and the fix in one request, and picks the format from the concept (code if the notes have code, a table for records and data, a flowchart for processes and decisions), or reports that none fits (then it is not offered). Code checks the student's pick. Lino's mistake must come from a gap or an ambiguity in the student's own teaching (DEC-026's honesty rule), so the student debugs their own explanation.
   - **Knowledge Check:** as in DEC-031 item 3: before seatwork, the student chooses one taught concept, asks Lino one question, reads his answer (built only from what they taught), and can reply to fix it, or continue. Then the Figma seatwork progress screen ("Lino is doing his seatwork"). 1 request, plus 1 for a reply.
5. **Teaching that counts:** everything the student explains in a follow-up counts as teaching for seatwork (DEC-026 item 4); picking Lino's mistake and asking the Knowledge Check question do not.
6. **Rewards (DEC-029, unchanged rules):**
   - A concept is one lesson, whatever follow-ups it has; teaching XP is counted once.
   - A "+10 XP" moment (Figma "SESSION — XP gained") is shown when a concept's lesson ends, for the teaching XP that concept earns (`XP_PER_LESSON`, up to `XP_LESSONS_COUNTED`).
   - Mastery Points are shown per concept on the Report Card once graded ("+MP", Figma "SESSION — XP and MP gained"), since they come from Lino's memory after seatwork.
   - No XP or MP per topic explained or per follow-up: "explained" is Gemini's judgement and could be gamed (DEC-028, DEC-031 item 4).
7. **Names on screen:** "Teach Lino", "Jargon Buster", "Analogy Craft", "Lino Tries It", "Knowledge Check".
8. **Stored lesson types:** `feynman` stays the stored value for Teach Lino (no data change; shown as "Teach Lino"); the new values are `jargon`, `analogy`, and `tries_it`. Follow-up activity (Lino's attempt, the student's pick) and the session's Knowledge Check are stored, which needs a migration.
9. **Build plan (Phase 6 steps):**
   1. **6.1** Choosing the follow-up from Lino's state, and Jargon Buster.
   2. **6.2** Knowledge Check and the seatwork progress screen.
   3. **6.3** Analogy Craft.
   4. **6.4** Lino Tries It.
   5. **6.5** The "+10 XP" moment and per-concept "+MP" on the Report Card.

   Before the demo (2026-12-05): 6.5, 6.1, and 6.2, then Phase 7 step 7.11. After the demo: 6.3 and 6.4. *(Replaced by the amendment below.)*

**Settled open questions:**

- DEC-027 open question 1 (name): **Lino Tries It** on screen (the Figma section keeps "Mind Trace").
- DEC-027 open question 2 (format): Gemini picks a table, code, or a flowchart from the concept, or none (item 4).
- DEC-027 open question 3 (terms per Jargon Buster): **one**.
- DEC-027 open question 4 (Lino suggesting an analogy): **no**, the student makes it.
- DEC-031 open question 4 (Knowledge Check as a review type): **no**, only the one question before seatwork.
- DEC-031 open question 5 (Knowledge Check XP): **no**.
- DEC-031 open question 6 (a retry after grading): **not now**.
- DEC-031 open question 7 (names): item 7.
- DEC-031 open question 9 (renaming `feynman`): **no**, item 8.
- A small XP bonus for spotting Lino's mistake: **no**; the reward is a better seatwork score.

**Rationale:** the back-and-forth stays the heart of teaching, and each other type answers what Lino actually needs next, so lessons feel like a real learner reacting, not a fixed sequence. Making Lino Tries It the step after confidence turns "I get it" into "let me try it", the strongest check of understanding, while keeping Lino honest. Rewards stay on what code can count.

**Alternatives considered:** the session builder choosing types ahead of time from stored needs (DEC-026 item 2; less responsive to the conversation just held); a fixed mix of types per session (rejected by DEC-027 item 5); Lino Tries It for "lost the steps" only (DEC-026, DEC-031; it rarely comes up after a good back-and-forth); XP per topic or per follow-up (gameable, against DEC-028 and DEC-031 item 4).

**Gemini cost:** about 1 to 2 more requests per concept that takes a follow-up, and 1 to 2 per session for Knowledge Check; within Flash-Lite's limits (DEC-023).

**Consequences:**

- **Amends DEC-026** item 2: the lesson type for a need is chosen at the end of Teach Lino's back-and-forth (item 2 here), and "lost the steps" no longer leads to Lino's Mind Trace.
- **Amends DEC-031** item 1 (Lino Tries It answers confidence) and item 2 (the follow-up is offered in the conversation, not planned by the session builder), and settles its open questions 4 to 7 and 9.
- **Settles DEC-027** open questions 1 to 4.
- A migration for follow-up activity and the Knowledge Check.
- `PROJECT_CONTEXT.md` §4 describes the lesson types and needs updating (with the project owner's approval).

**Amendment (2026-12-02, the project owner: "we are gonna do all the other lesson types alright, regardless of demo date"):**

- **Build order (item 9):** all of Phase 6 is built in the order 6.1, 6.2, 6.3, 6.4, whatever the demo date; step 7.11 is no longer placed between them. A type not built by the demo is simply not offered (item 3), so the demo is not at risk.

**Implementation notes (step 6.1, 2026-12-02), within the approved scope:**

- **No migration yet (item 8):** a Jargon Buster message is a `TeachingAttempt` with `lesson_type` `"jargon"`; its word, whether Lino understood it, and "What Lino understood" are kept in the existing `needs` column. The migration for Lino Tries It's attempt and the Knowledge Check comes with steps 6.2 and 6.4.
- **When the back-and-forth ends (item 3):** Lino offers his follow-up when the conversation ends by itself ("Lino gets it", or no messages left), or, once per concept, when the student presses "Next concept" or "Finish session" first; the offer's second button then carries on ("Next concept →", "Finish session", or "Not now"). A declined offer is not repeated in that session.
- **Which word:** a word stays "not understood" from the message that flagged it until a later message uses it again without it being flagged, or a Jargon Buster busts it; the most recent is offered. Words left in Lino's memory (`open_needs`) are offered at the next session on that concept unless that session's messages use them (item 3).
- **Limits:** a Jargon Buster explanation has 3 to 80 words and up to 3 tries (`JARGON_MAX_WORDS`, `JARGON_MAX_MESSAGES`); its messages don't count towards Teach Lino's message limit. Lino understands the word (the card splits) only when Gemini says the explanation says what the word is or does, code finds no verified wrong idea, and "What Lino understood" is one usable sentence. Everything after the latest Teach Lino message (the topic guide, missing points, "Lino gets it") still comes from that message; a busted word is left out of Lino's memory and the Report Card's notes.
- **The card (Figma "Session · Jargon Buster"):** Figma's two card halves are cut for "foreign | key?", so the card is drawn in code with the same outline, shadow, zig-zag crack, and green busted colours, split between the word's words (or in the middle of a one-word term). The Figma fragment and sparkle assets are used as they are. The term uses the subheading font.

**Implementation notes (step 6.2, 2026-12-02), within the approved scope:**

- **Where it sits:** "Finish session" → the Knowledge Check (optional, "Skip to seatwork") → seatwork. Asked once per session, about one concept taught in it.
- **Lino's answer (1 request):** Gemini sees only the question and the student's messages from the whole session (DEC-039), never the notes. It quotes the messages its answer is built on; code keeps only quotes found in them, and without one Lino says "Hmm, you didn't teach me about that yet, so I don't know!". He repeats a wrong idea as he learned it, so the student can spot it.
- **Stored:** the question, Lino's answer, the kept quotes, and the reply's id in a new `teaching_session.knowledge_check` JSON column (migration `c52e8f1a7b34`). The question is never a lesson, so it can't count as teaching.
- **The reply ("Fix it", 1 request):** one extra Teach Lino message about that concept, allowed beyond the message limit, which Lino hears right after the question and his answer; it counts for seatwork and can correct a believed wrong idea (DEC-037). Then seatwork starts ("Send and continue"). No XP for the check (item 6).
- **Limits:** a question has 3 to 60 words (`CHECK_MIN_WORDS`, `CHECK_MAX_WORDS`), checked for length and words before any request.
- **Seatwork screen (Figma "Session · Seatwork"):** the three stages, "Lino is doing his seatwork", and the progress card with one row per concept taught. Grading is one request, so the rows move on as time passes (about 2.6 seconds each), the last waits as "Answering" until the results arrive, and then all are ticked.

**Implementation notes (step 6.3, 2026-12-02), within the approved scope:**

- **When it is offered:** Lino's latest Teach Lino message leaves a topic only "mentioned", or its simplicity is below 0.4, with no believed wrong idea and no word he didn't understand (item 2's order). Offered like Jargon Buster: when the conversation ends, or once on "Next concept" / "Finish session".
- **The ticket (Figma "Session · Analogy Craft"):** "The concept" and "Your analogy" (the student types its name on the ticket, at most 6 words and 40 characters), the "works like" stamp, then "How do they work the same way?" (at most 150 words). The big ticket is drawn in code with Figma's outline, notched corners, scalloped sides, shadow, and red inner line, so it grows with the matched parts; the small tickets, stamp, and icons are Figma's assets.
- **Lino makes the connection (1 request):** Gemini lines up the matching parts (short noun phrases, at most 4); code keeps a pair only if its quote is in the student's words. Lino sums up the connection in his own words, with no question.
- **A clarification only when needed (+1 request, the last):** when Gemini names a vague or misleading part of what the student said (never something left out), or code verifies a wrong idea. If Lino must ask but Gemini's reply has no question, a fixed puzzled line is used (quoting the student's words for a wrong idea), so he never goes along with one. The answer to his question is the second and last message; the analogy's name is kept from the first.
- **Live check (Flash-Lite, 2026-12-02):** a clear analogy (student ID) gave two pairs and no question; a vague one (a library) got one question about it; a misleading one (a first name, "two rows can share it") was caught as a wrong idea and questioned. A first version of the prompt asked about a detail the student never mentioned (hinting at the notes) and joined quotes with "..."; both were fixed before handover.

**Paper differences:** the paper's learning modes are chosen by the student; here Lino's state chooses a follow-up after the core back-and-forth, and Mind Trace is the challenge after confidence. Updates the "Learning modes" row under "Paper Revisions Needed".

---

### DEC-043 — Detours Inside the Teach Lino Chat

**Classification:** Working decision

**Decision status:** Accepted

**Approval source:** Project owner, 2026-12-02: "commit 6.3, record and approve DEC-043 with your recommendations", with two clarifications: "lino should decide the detour no need for asking" and "you can add a limit on the detour but always make sure that lesson types are not just done to fill that limit but done if necessary". Approved scope: items 1 to 7 below, with Claude Code's recommendations as proposed in chat the same day.

**Implementation status:** Implemented — step 6.6 (`72dd889`) and Lino Tries It as a detour (step 6.4, this UPDATE's commit), verified 2026-12-02 (`pytest` 956 passed, 9 deselected; `tsc --noEmit` with no errors; `flask db current` at `580c198fb3ee (head)`, `flask db check` with no new operations; browser checks with headless Edge against throwaway servers with fake Gemini answers for each step, and live Gemini checks on Flash-Lite).

**Proposal source:** The project owner, 2026-12-02, after trying steps 6.1 and 6.3: "a lesson type should not happen only at the end, again it happens whenever necessary and depending on linos state, the workflow is that the feynman socratic chat is the ultimate home for all lesson types", with an example run (the student teaches classes; Lino wants a comparison and starts Analogy Craft; the analogy uses a word Lino doesn't know, so Jargon Buster follows; Lino understands and returns to the chat; the student finishes explaining) and: "the socratic chat must always be the same one even if the user takes a detour with analogy craft and jargon buster or the other types, it should also keep that indication of detour in the same chat." The same day the owner also noted that a topic nudge read badly ("What about faster, smarter, and more connected?") and that Analogy Craft felt rare.

**Context:**

- As built in steps 6.1 and 6.3 (DEC-042 items 2 and 3), a follow-up came only when the conversation ended (or on "Next concept" / "Finish session"), at most one per concept, on its own screen in place of the chat.
- The development data (154 Teach Lino messages, read 2026-12-02) showed why Analogy Craft was rare: no message had a simplicity below 0.4 (146 were 0.6 or more); 70 (45%) had a word Lino didn't understand, so Jargon Buster came first; and "Lino gets it" by definition leaves no topic only "mentioned".
- 31 of the 703 topics are lists or phrases such as "faster, smarter, and more connected"; DEC-040 item 3 lets Lino name a topic only by its name, so "What about <topic>?" reads oddly for them.

**Decision:**

1. **The Teach Lino chat is the home of every lesson type.** Jargon Buster, Analogy Craft, and Lino Tries It are detours inside the same chat, never a separate screen, and the chat always continues afterwards with what Lino learned (his next reply hears the detour's messages).
2. **Lino decides, after every message, from his state (code, not Gemini's opinion), without asking:** after each message, in the chat or inside a detour, code reads Lino's state and chooses the next step, in this order:
   1. a believed wrong idea: stay in (or go back to) the chat, where Lino questions it (the correction ladder, DEC-038);
   2. a word from the latest message he didn't understand, which is a term of the concept (it appears in the concept's notes) and hasn't been asked about in this session: **Jargon Buster** on that word;
   3. he wants clarification (a topic still only "mentioned" after he has heard at least two Teach Lino messages, or a simplicity below 0.4): **Analogy Craft**;
   4. he is confident ("Lino gets it"): **Lino Tries It** (step 6.4);
   5. otherwise: the chat goes on.
   A detour can lead into another one (an analogy that uses a word Lino doesn't know leads into Jargon Buster); when a detour ends, Lino goes back to the chat.
3. **Lino leads the student into the detour:** his reply says what he needs ("I keep tripping over 'instantiate'..."), and the message box switches straight into that detour. A small "Skip this" link lets the student go back to the chat if they can't answer now; what was skipped stays in Lino's memory (`open_needs`) for the next session.
4. **One chat with the detours marked in it:** each detour opens with a marker ("Detour: Analogy Craft", "Detour: Jargon Buster · instantiate") and closes with "Back to teaching". Its parts (the term card and "What Lino understood", the ticket and its matching parts) appear inside the chat, smaller. The topic guide stays visible throughout, and the message box's label follows the detour ("Explain 'instantiate' in a sentence or two").
5. **Limits are a ceiling, never a target:** at most 3 detours per concept in a session, at most one Analogy Craft per concept per session, and the same word never asked about twice. A detour happens only when Lino's state calls for it (item 2); nothing is added to reach a limit, and a concept may have no detour at all.
6. **No offer on "Next concept" or "Finish session":** detours happen as they come up, and moving on is always the student's choice. The "Let's do it" / "Not now" offer of steps 6.1 and 6.3 goes away.
7. **Topic names in Lino's questions (amends DEC-040 item 3):** when Lino asks about a "not yet" topic, he may put the topic's own words into a sentence that reads naturally ("You said tech keeps changing things... what does it mean for it to be faster, smarter, and more connected?"), still adding nothing from the notes. New imports ask Gemini for topics that name ideas, not lists of adjectives.

**Rationale:** teaching is one conversation; the other lesson types are what a real learner does in the middle of it (asks what a word means, asks for a comparison, tries it out), not activities after it. Lino deciding keeps the flow natural, and the limits stop detours from taking over a lesson. Requiring Jargon Buster's word to be a term of the concept keeps it to words that matter, which also leaves room for Analogy Craft.

**Alternatives considered:** keeping follow-ups at the end and only making them more frequent (simpler, but not the owner's workflow); Lino offering each detour ("Let's do it" / "Not now") (rejected by the owner: "no need for asking"); true nesting, where a detour returns to the detour it came from (more complex; the owner's example returns to the chat); Jargon Buster for any word (with 45% of messages having one, it would come every other message).

**Consequences:**

- **Amends DEC-042** items 2 and 3 (when and how follow-ups happen) and the implementation notes of steps 6.1 and 6.3 (the separate screens, the one-follow-up rule, and the offer on "Next concept" / "Finish session" go); items 4 to 9 are unchanged. Step 6.4 builds Lino Tries It as a detour.
- **Amends DEC-040** item 3 (how Lino words a topic nudge).
- The Gemini requests and their checks (Jargon Buster, Analogy Craft), the term card, the ticket, and "What Lino understood" are reused; Analogy Craft and Jargon Buster answers also report the words Lino didn't understand, so one detour can lead into another.
- **Roadmap:** a new Phase 6 step, 6.6 (detours inside the chat), built before 6.4; steps 6.1 and 6.3 are completed by it.
- No migration: detours are lessons with their own lesson type, as in steps 6.1 and 6.3.
- `PROJECT_CONTEXT.md` §4 (lesson types) needs updating with the project owner's approval, as already noted for DEC-042.

**Implementation notes (step 6.6, 2026-12-02), within the approved scope:**

- **Lino's next step after every message** (`bybe/lessons/detours.py`, no Gemini request): computed from the session's messages about the concept, and sent with each lesson reply (`detour`) and with the session (`detours`). A detour is a run of messages of one detour type (and, for Jargon Buster, one word); "started" tells whether it goes on. Its first message keeps Lino's lead line (`needs["lead"]`) for the chat's history.
- **The order, as decided:** a believed wrong idea keeps the chat going (a detour still waiting for its own answer goes on); a word from the latest message that is in the concept's notes and wasn't asked about gives Jargon Buster (also from inside a detour, so an analogy can lead into it, as in the owner's example); an unfinished detour goes on; after a Teach Lino message, a topic still only "mentioned" after at least two Teach Lino messages (or a simplicity below 0.4) gives Analogy Craft; then Lino Tries It once built. Limits: 3 detours per concept per session (skips count), one Analogy Craft, never the same word twice.
- **"Skip this":** `POST /api/sessions/<id>/detours/skip` marks the message after which Lino chose the detour (`needs["skipped"]`); a skipped word is added to Lino's memory (`open_needs`). No migration.
- **The chat:** one chat with "↳ Detour: ..." and "↩ Back to teaching" markers; the term card (with Lino) and the ticket appear inside it; when Lino leads into a detour, his reply shows only what he took in, and his waiting question is asked again after "Back to teaching". The message box switches to the detour (its label, word limits, and the analogy's name on the ticket) and offers "Skip this". The separate screens, the "Let's do it" / "Not now" offer, and holding "Next concept" / "Finish session" are gone.
- **Prompts:** Jargon Buster and Analogy Craft answers also report words Lino didn't understand, and Lino doesn't ask about them in his reply (the next detour does). Topic nudges use the topic's own words in a natural question; new imports avoid list-like topics.
- **Live check (Flash-Lite, 2026-12-02):** for the owner's "Emerging Trends" example, Lino asked "What about communication? I haven't heard about that yet." instead of "What about faster, smarter, and more connected?"; a cookie-cutter analogy reported "instantiate" (a term in the notes) without asking about it, so Jargon Buster follows. Seen but not changed here: listening rated the list-like topics "not yet" although the student covered part of them (topic judging is DEC-035's).

**Implementation notes (step 6.4, 2026-12-02), within the approved scope (DEC-042 item 4, as a detour by this decision):**

- **When:** after a Teach Lino message where "Lino gets it", once per concept in a session (like Analogy Craft), counted among the 3 detours. Lino leads into it ("Ooh, I think I've got it! Can I try it myself?"), and the page asks for his attempt at once; the message box is hidden while he tries it, and "Skip this" stays.
- **His attempt (1 request, `bybe/ai/gemini_tries.py`):** Gemini picks code, a table, or a flowchart, or reports that none fits (then Lino says so and goes back to the chat). It writes the attempt, the mistake (from a gap in the student's teaching, with their words when found), the hint, the fixed version, and the explanation, and is told to check its own work.
- **Checks (`bybe/lessons/tries.py`):** sizes and shapes per format; the mistake must be one of the parts the student can pick; the fixed version must really change the mistaken part (the wrong code line gone, with indentation counting; the table's highlighted decision row different; the wrong box's label or arrows different), otherwise no try is shown. The flowchart's Mermaid.js text is built by code from the checked boxes (labels without Mermaid's syntax characters; < > and quotes as Mermaid entity codes).
- **Picking (not teaching, DEC-042 item 5):** a new `lino_try` table (migration `580c198fb3ee`) keeps the attempt, the picks, and whether it was solved or skipped; the answer is sent to the browser only once the mistake is spotted, or shown after 3 wrong picks. A wrong pick shows the hint. Endpoints: `POST /api/sessions/<id>/tries` and `POST /api/sessions/<id>/tries/<try_id>/pick`.
- **The chat (Figma "Session · Mind Trace"):** "Lino's first attempt" (code with "Result after each step", tables with Lino's highlighted decision, or a Mermaid.js flowchart), then the picker (statements A to C, a line by selecting or dropping it, or a box), the hint, then "Lino tries again" (green) and "Mistake spotted" (with the student's words when found). Figma's "Replay example" was built, then removed at the owner's request (2026-12-02: "remove replay example its useless").
- **Mermaid.js** 12.3.0 is a pinned npm dependency; `npm run build` copies its single file to `bybe/static/vendor/` (not committed, like the compiled JavaScript), and the page loads it only when a flowchart is shown.
- **Live check (Flash-Lite, 2026-12-02):** the first prompt gave two inconsistent attempts (Lino claiming a result his code didn't give; a "mistake" in a line that was right); after the self-check instruction and the code check, running totals and a pass-mark condition gave consistent, spot-able mistakes, and a history concept was not offered. Tables were the weakest format (a believable table, but a mistake that was only wrong because Lino said so).
- **Fix after the owner's testing (2026-12-02, "this happens a lot"):** on the owner's IT & Society module every try ended with "I can't think of a good way to try this one myself": Gemini declined all 6 replays because the format rules covered only code, records, and processes. The rules now add a sorting table (Lino applies what he was taught to 3 to 5 everyday examples, one wrongly) and flowcharts for how a system works, and Gemini declines only when nothing can be applied (6 of 6 replays then fitted). The page no longer announces a try before it exists: it shows "…" while the attempt is written and nothing at all if none fits. When Gemini says a format fits but its attempt fails the checks, it is asked once more (at most 2 requests). Each try is its own detour, even right after another one.
- **Flowchart labels (2026-12-02, the owner's screenshot):** box text was cut off because Bybe's global `.label` style (small capitals) also reached Mermaid's own "label" groups, which Mermaid measures to size its boxes; that style no longer applies inside SVG, and Mermaid waits for the page's fonts before measuring.
- **Seatwork progress (step 6.2, the owner's request):** the bar of the concept being answered is a loading animation (a light highlight sliding across).
- **Dev options (`/devoptions`, 2026-12-02, the owner's request "i need some way to test lesson types manually"):** typing `/devoptions` in the message box (never sent to Lino) opens a panel that starts Jargon Buster (on a chosen word), Analogy Craft, or Lino Tries It (Auto, code, table, or flowchart) on the current concept at once, or jumps to the Knowledge Check; real Gemini requests run, while Lino's rules and the limits are skipped. Only while the server runs in debug mode (a local `flask run`): the panel isn't rendered otherwise and `POST /api/sessions/<id>/dev/detour` answers 404. A forced detour is a mark on the latest message, followed until something new happens; "Skip this" removes it.

**Paper differences:** the paper's learning modes are separate modes the student chooses; here every lesson type is a detour inside one teaching conversation, chosen by Lino's state. Updates the "Learning modes" row under "Paper Revisions Needed".

---

### DEC-044 — Bite-Sized Sessions: One Concept, and a Bar of Lino's Understanding

**Classification:** Working decision

**Decision status:** Accepted

**Approval source:** Project owner, 2026-12-03: "a, record and approve then implement", after Claude Code's proposal the same day (draft DEC-044, items 1 to 6) and its explanation of XP, choosing option A (the XP rules unchanged). Approved scope: items 1 to 6 below.

**Implementation status:** Implemented — step 7.9j, verified 2026-12-03 (`pytest` 963 passed, 9 deselected; `tsc --noEmit` with no errors; a headless Edge browser check against a throwaway server with fake Gemini answers). See the implementation notes below.

**Proposal source:** The project owner, 2026-12-03: "i want it so that a session is only one concept instead of three, currently, one whole lesson feels like just the right amount. The progress bar shouldnt start halfway, i want the progress bar to advance whenever Lino understood something, until it fills, it is a visualized version of Lino's understanding. A single session could be this bite sized yet still great session that involves differing lesson types (when necessary)", and: "some question highlighting on the ducks questions still repeat the whole previous topic without coloring it a grey", and: "the cards in the teach now section should probably focus on telling what the concept to be taught is, and its parent module".

**Context:**

- Sessions planned up to 3 concepts (`PLAN_MAX_LESSONS = 3`, DEC-029 and DEC-036/037), and "Choose what to teach" up to `SESSION_MAX_LESSONS` (6). With detours inside the chat (DEC-043), one concept already makes a full lesson.
- The session screen's bar showed "Lesson 1 of 3", so it started a third or halfway full.
- In Lino's replies, everything from the first sentence ending in "?" was highlighted as his question; 87 of 130 replies with a question in the development data (read 2026-12-03) were highlighted whole, because his recap is often a question ("So the switch uses...?").

**Decision:**

1. **One concept per session.** The session builder plans one concept from the module (`PLAN_MAX_LESSONS = 1`): a wrong idea to fix first, then the most overdue review, then the next new concept (DEC-037's order, unchanged). "Choose what to teach" chooses one concept. Detours (DEC-043) still happen inside that lesson whenever Lino's state calls for them. Sessions already started with several concepts keep working ("Next concept" shows only when a plan has more than one).
2. **The bar is Lino's understanding.** The session screen no longer shows "Lesson x of y" or "Next concept" (for one-concept plans). Its bar starts empty and grows with the topic guide (DEC-035): an "explained" topic counts fully and a "mentioned" one half; it is full when Lino gets it. A concept without topics fills only when Lino gets it. Detours move it through the next Teach Lino reply, which judges the topics having heard them.
3. **After teaching, unchanged:** the Knowledge Check (its concept tabs hidden when there is one concept) and seatwork (up to 3 questions for the concept).
4. **XP unchanged (option A):** 10 teaching XP per concept, 10 per right seatwork answer, 5 per improvement, the day's first finished session doubled. A day of three one-concept sessions earns less than one three-concept session did (the double applies once), which favours a little every day over cramming.
5. **The Teach page cards (and Home's "Next up") lead with the concept** the next session will teach: its title large, its parent module (in its subject colour) and why it is next ("New concept", "Review", "Needs fixing", "Practice") above it, the module's progress below, and Start or Continue.
6. **Lino's question highlighting:** only his last question is highlighted; everything before it is grey, and anything after it plain (a fix, not a design change).

**Rationale:** one concept with Lino's detours is a complete, short lesson; showing Lino's understanding instead of a lesson count makes the bar mean what the student is working towards; cards that name the concept tell the student what they are about to teach.

**Alternatives considered:** keeping 3 concepts with a smaller plan when the student wants (more choices, less focus); doubling the first 3 sessions of each day (option B, keeps the old XP pace; not chosen); raising XP per concept (option C, changes every number levels were tuned on).

**Consequences:**

- **Amends DEC-029** (session size; the XP rules stay), **DEC-036/037** (session plans: one concept), and **DEC-033**'s session screen (the bar and "Next concept").
- `XP_LESSONS_COUNTED` (3) and `SESSION_MAX_LESSONS` (6) stay as limits but no longer bind for new sessions.
- Roadmap: Phase 7 step 7.9j, before 7.11.
- No migration.

**Paper differences:** no "Paper Revisions Needed" row covers session size; none added.

**Implementation notes (step 7.9j, 2026-12-03), within the approved scope:**

- `PLAN_MAX_LESSONS = 1` (`bybe/config.py`); the planner's message reads "Choose one ticked concept…" when the limit is 1. "Choose what to teach" shows radio buttons (`data-max` comes from the setting) and "Chosen: <concept>".
- `GET /api/pool` gives each module its `next_lesson` (the same `plan_module` the session builder uses), so the Teach cards show the module's name, the concept as the title, and its tag (the existing "New" / "Review" / "Practice" / "Needs fixing" tags). With nothing due, the title reads "All caught up" or "No concepts ticked yet". The card keeps its subject-coloured edge and chip from 2026-12-02. Home's "Next up" uses the same layout for a one-concept plan.
- Session screen: the bar is labelled "<Lino's name>'s understanding" (a `role="progressbar"` with `aria-valuenow`), starts at 0, counts the latest Teach Lino reply's topics (explained 1, mentioned ½, out of the concept's key terms), stops at 95% until Lino gets it, then shows 100% and turns green. It eases between values; with reduced motion it jumps. A plan with several concepts (started before this change, or a dev setting) still shows "Lesson x of y" and "Next concept".
- Lino's replies: `splitReply` (`frontend/src/chat_text.ts`) takes his **last** question as the highlight; everything before it is grey and anything after it is plain.
- Knowledge Check: with one concept the tabs are hidden and the concept's name is shown instead.
- Tests: `tests/test_one_concept_sessions.py` (new, 7 tests); the planner tests keep a 3-concept limit through a fixture, and the page tests were updated. Verified 2026-12-03: `pytest` 963 passed, 9 deselected; `tsc --noEmit` with no errors. Browser checks used headless Edge against a throwaway server with fake Gemini answers. They covered the Home and Teach cards, the radio choice, a one-lesson plan, the bar at 0 → 25 → 50 → 100% and green, the grey recap with only the last question highlighted, and the Knowledge Check without tabs.

---

## 4. Proposed Architectural Changes

## 5. Unresolved Decisions

## 6. Paper Revisions Needed

Differences between the built application's design and research paper Draft v0.7, to be applied when the paper is revised (DEC-019).

| Topic | Research paper Draft v0.7 | Project direction | Source |
|---|---|---|---|
| Extracted-text maximum | 8,000 words | 10,000 words | DEC-018 (Accepted) |
| PDF page limit | 20 pages | 100 pages | DEC-020 (Accepted) |
| PDF library | pypdf (given as an example in Operation 4; listed in the tools table) | pymupdf | DEC-001 (Not recorded) |
| PDF processing pipeline | Extract text, validate, Tier-2 domain check, create module | Adds grounded concept segmentation (labelled sections marked by line numbers; content is exact source text) and an analyse → preview/edit → save flow | DEC-004, DEC-021 (Accepted; amended 2026-11-23) |
| Concepts | Not described | `Concept` entity per module; no fixed concepts-per-module cap (safety limit 30; above it, the smallest neighbouring concepts are merged); only parts that explain something become concepts (icebreakers, discussion prompts, and similar are skipped, with a per-concept check), and the student can leave concepts out at review; each concept also keeps a reading version built from the PDF's structure (headings, paragraphs, lists, code; exactly the same words), shown as a study sheet in the concept pop-up | DEC-021 (Accepted; amended 2026-11-23), DEC-034 (Accepted 2026-11-30), DEC-041 (Accepted 2026-12-02) |
| Gemini models | "Gemini Flash" | A model setting per task: Flash-Lite for the CS/IT check; `gemini-3.6-flash` with a Flash-Lite backup for segmentation | DEC-023 (Accepted) |
| Caching AI answers | Not described | Recent successful Gemini splitting answers kept in memory (up to 50), keyed by a fingerprint of the prompt and material | DEC-024 (Accepted) |
| Gemini failures | HTTP 429, connection timeout, or network failure routes straight to the local offline engine (circuit breaker) | After 503 or 429, the next model in the task's list is tried first. Timeouts, connection failures, and other errors go straight to the offline fallback | DEC-023 (Accepted) |
| Active Pool | Spaced-repetition queue of 5 to 10 modules, adapted Leitner/SM-2; a module enters only after it has been taught once | Up to 3 modules; a session builder introduces new concepts in module order (no first-teach rule); a fixed review ladder of 1, 3, 7, 14, 30 days per concept (half right moves up, a fail steps down, a confirmed wrong idea goes back to 1 day) | DEC-025, DEC-029 (Accepted) |
| Gemini unavailable during import | Not described for segmentation | Offline draft of about 200-word page or paragraph groups that break and take titles at meaningful bookmarks, otherwise heading-like lines or page numbers; the PDF file name is the module title | DEC-021 (Accepted; amended twice on 2026-11-23) |
| PDF text extraction details | Not described | Repeated headers/footers stripped; code indentation preserved | DEC-022 (Accepted) |
| Evaluation of explanations | Per-submission `EvaluationResult` with an `accuracy_score`, feedback, and Lino's dialogue | Lino listens after each lesson (reaction and needs); at the end of a session Lino does seatwork on stored questions, graded with code-checked quotes; Lino's score is counted by code; Lino's needs choose later lessons; correction ladder for wrong ideas; a wrong idea the student corrects later in the conversation is no longer believed; seatwork graded by meaning against the whole notes, with the whole session's teaching as evidence, counting questions about what was taught first and at most one about a part not taught; Lino opens each lesson with a question written for the session from the concept's title, module, and topics (and, for a review, only what the student taught him), and may ask about a topic not covered yet by its name | DEC-026, DEC-028, DEC-037, DEC-039, DEC-040 (Accepted) |
| Copy-paste check | `difflib.SequenceMatcher` above 0.80 against segments of the reference text | Share of the explanation's 3-word phrases found in the concept's text; 0.40 or more is rejected; phrases that include the concept's title or a key term are not counted | DEC-028 (Accepted; amended 2026-12-03) |
| Tier 2 for submissions | Relevance check | "On topic" and "in English", judged inside Lino's listening request (no separate request) | DEC-028 (Accepted) |
| Explanation length | Minimum 25 words (Feynman Essay) | 5–600 words for the first explanation; replies in a Teach Lino conversation need 3 words; up to 4 messages per concept in a session, ending early when Lino gets it (every topic explained and no wrong idea, checked by code) | DEC-028, DEC-033, DEC-035 (Accepted; amended 2026-11-30) |
| Gemini unavailable during lessons | Local heuristic evaluator (circuit breaker) | No offline lesson evaluator: lessons are unavailable, sessions stay open, finished work is never lost | DEC-028 (Accepted) |
| Gemini retries | Not described | One retry of the same model after a 503, then the backup model list | DEC-028 (Accepted; amends DEC-023) |
| XP from evaluation | `raw_xp` returned with each evaluation | No XP in Phase 4; progression is to be based on Lino's code-counted seatwork score, never on Gemini-reported numbers | DEC-026, DEC-028 (Accepted) |
| Language | Not described | English only for explanations and Lino's replies (for now) | DEC-028 (Accepted) |
| XP source | `raw_xp` from each evaluated submission | 10 XP per lesson (up to 3), 10 per correct seatwork answer (Lino's code-counted score), 5 per improvement on a concept | DEC-029 (Accepted; amended 2026-11-28) |
| Daily bonus | Daily Soft-Capped XP Bonus: pet-tier and streak multipliers on the first 200 XP in a rolling 24-hour window, then base rate (or a "15% return rate") | Double XP for the first finished session of each calendar day in Manila time; no other cap and no multipliers | DEC-029 (Accepted) |
| Pet evolution | Egg → Hatchling (500 XP, 1.2×) → Adult Duck (2,500 XP, 1.5×; 5,000 in Rule 4) | Egg at sign-up with customisation → Duckling after the tutorial (first finished session) → Young Duck at Level 5 (1,360 XP) → Adult Duck at Level 10 (4,410 XP, about a month for an average student); no XP multipliers | DEC-029 (Accepted; amended 2026-11-28) |
| Streaks | Increment per new calendar day; reset after 48 hours unless a Streak Freeze is consumed; streak multipliers | +1 per new Manila day with a finished session, reset to 1 after a missed day, best streak kept; no multiplier; Streak Freeze postponed to Phase 8 | DEC-029 (Accepted) |
| Currency and wallet | Net XP converted to coins in a Wallet each session | Postponed to Phase 8 (Marketplace) | DEC-029 (Accepted) |
| Ranks and titles | Not described ("user rank" mentioned only) | 20 academic ranks (Kindergarten to Professor) from total Mastery Points (concepts' places on the review ladder, fading when overdue); rank down only after 7 days below, one tier at a time; titles per subject area from Undergraduate up, never lost but can become rusty; up to 3 titles on the profile | DEC-029 (Accepted) |
| Choosing and focusing concepts | Not described | Concepts of a module are ticked or unticked in the Library, only while the module is out of the Active Pool; all teaching happens in the pool; a learned concept that is set aside (unticked or paused) keeps its Mastery Points for 30 days, then loses 1 per week; returning a module makes only the concepts that came due while it was paused due today; sessions start from a module card ("Studying Now"): Lino plans within that module (wrong ideas, then overdue reviews, then new concepts in order; catch-up counted per module), with a "Next up" suggestion, or "Choose what to teach" (one module and up to 6 of its concepts, shown by priority), with extra practice that never moves the review ladder up | DEC-029 (Accepted; amended 2026-11-28), DEC-036, DEC-037 (Accepted 2026-11-30) |
| Non-punitive design | "No hard lockout or stamina loss"; non-punitive bonus | Eight written principles and a checklist for every feature (never block studying, never take away what was earned, mistakes become learning, honest but never accusing, and more) | DEC-008, DEC-029 (Accepted) |
| User accounts | User authentication (method not specified) | Username and password (hashed), Flask-Login cookie sessions, owners on modules and sessions | DEC-029 (Accepted) |
| Account level | Not described | A level from lifetime XP with no cap (250 XP for level 2, then 60 more per level); never goes down; level-ups are celebrated, with rewards possible from Phase 8 | DEC-029 (Accepted; amended 2026-11-28) |
| Teaching guidance | Not described | A topic guide under the concept's title while teaching: the concept's topics in three states (not yet, mentioned, explained), judged as the student teaches | DEC-035 (Accepted 2026-11-30) |
| Learning modes | Five modes: Feynman Essay, Socratic Back-and-Forth, Lino's Mind Trace, Analogy Craft, Jargon Flashcards | Five lesson types: **Teach Lino** (Feynman and Socratic merged: the student explains first at any length, then a back-and-forth until Lino has no questions or a turn cap); **Knowledge Check** (new: once per session, before seatwork, the student asks Lino one question about a concept they choose, and can fix the gap); Lino's Mind Trace broadened to applying ("Lino tries it": flowcharts, code traces, worked examples); Analogy Craft with a clarification only when Lino needs it, the analogy itself not graded; Jargon Flashcards renamed Jargon Buster and framed as explaining; every follow-up step need-driven; a Phase 6 build order; Jargon Buster, Analogy Craft, and Lino Tries It are detours inside the Teach Lino chat, chosen by Lino's state after any message (an unexplained term of the concept: Jargon Buster; wanting clarification: Analogy Craft; confident: Lino Tries It), with the chat continuing afterwards | DEC-002, DEC-027, DEC-031 (Accepted 2026-11-29), DEC-042, DEC-043 (Accepted 2026-12-02) |
| Frontend language | HTML, CSS, JavaScript | HTML, CSS, and TypeScript compiled to JavaScript with `tsc` (no framework) | DEC-032 (Accepted 2026-11-30) |

---

## 7. Instructions for Coding Agents

Before implementing a feature:

1. Check its classification, decision status, approval source, and any recorded implementation status in this document.
2. Do not implement proposed features as established requirements.
3. Report contradictions between documents.
4. Request a decision before making substantial architectural changes.
5. Update this register only after a decision has been explicitly confirmed.
6. Treat the research paper as reference material (DEC-019). Note differences from it under "Paper Revisions Needed"; do not treat them as blockers.

A proposal appearing in this file does not constitute approval.
