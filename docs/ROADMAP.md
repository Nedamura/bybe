# Bybe — Development Roadmap

**Project:** Bybe  
**Reference material:** Bybe Research Paper, Draft v0.7 (not binding; see DEC-019)  
**Development approach:** Incremental, test-driven where practical  
**Current phase:** Phase 3 — Domain Validation and Module Persistence (not started; Phase 2 completed 2026-11-22)

## 1. Purpose

This roadmap defines the implementation order for Bybe.

It serves as the shared development plan for the project owner, Codex, and Claude Code.

The project owner's accepted decisions in `DECISIONS.md` determine requirements. The research paper is reference material (DEC-019); differences from it are recorded in `DECISIONS.md` for a later paper revision and do not block development.

A milestone must not be marked completed until its functionality has been verified.

### Milestone Statuses

- **Not Started** — Development has not begun.
- **In Progress** — Implementation has started.
- **Blocked** — A dependency or decision prevents progress.
- **Completed** — Implementation and acceptance checks have passed.

---

## PHASE 0 — Development Environment

**Goal:** Establish a stable local development environment.

### Tasks

- [x] Initialize the Git repository.
- [x] Configure the Python virtual environment.
- [x] Install and verify Flask.
- [x] Create a working Flask application.
- [x] Configure `.gitignore` and `requirements.txt`.
- [x] Connect the repository to GitHub.
- [x] Create `PROJECT_CONTEXT.md`.
- [x] Create `DECISIONS.md`.
- [x] Create `ROADMAP.md`.
- [x] Configure Codex through `AGENTS.md`.
- [x] Configure Claude Code through `CLAUDE.md`.

### Completion Criteria

- Flask starts successfully.
- The `/health` endpoint returns a successful response.
- Git tracks the project without including secrets or `.venv/`.
- Project documentation is available to both coding agents.

**Status:** Completed — verified 2026-11-16.

**Verification:**

- Flask 3.1.3 runs on Python 3.14 in `.venv`; `GET /health` returns `200` with `{"status": "ok"}` in the browser.
- Automated test `tests/test_app.py` passes (`pytest`, 1 passed).
- `.venv/` and `.env` are ignored by Git; no secrets are tracked.
- `requirements.txt` pins `Flask==3.1.3` and `pytest==9.2.0`.

---

## PHASE 1 — Backend and Database Foundation

**Goal:** Establish persistent storage and a maintainable Flask architecture.

### Tasks

- [x] Organize Flask into appropriate application modules.
- [x] Configure environment variables.
- [x] Connect Flask to MySQL using Flask-SQLAlchemy.
- [x] Configure database migrations.
- [x] Implement the initial `StudyModule` model.
- [x] Implement basic module creation and retrieval.
- [x] Add relevant automated tests.

### Completion Criteria

- Flask connects to MySQL successfully.
- A test study module can be created and retrieved.
- Tests pass without requiring external AI services.

**Status:** Completed — verified 2026-11-18.

**Progress:**

- 2026-11-16 — Application structure implemented per DEC-012: `bybe/` package with `create_app()` factory, `/health` moved to a blueprint in `bybe/routes/health.py`, shared test fixtures in `tests/conftest.py`. Verified: `pytest` passes (1 test); `flask --app bybe routes` lists `/health`; `GET /health` returns 200. Settings and database modules are covered by the following tasks.
- 2026-11-18 — Environment-based configuration implemented per DEC-013 (commit `af3a8d4`): `python-dotenv` loads `.flaskenv` (shared, committed) and `.env` (private, git-ignored); `.env.example` documents required settings; `bybe/config.py` defines `Config`, `DevelopmentConfig`, and `TestingConfig`; `create_app()` accepts a config class and refuses to start without `SECRET_KEY`. Verified: `pytest` passes (3 tests); plain `flask run` starts in debug mode on the configured port and `GET /health` returns 200; `.env` has never been committed.
- 2026-11-18 — MySQL connection implemented per DEC-014; SQLite test database per DEC-016 (partial). MySQL: `bybe_dev` and `bybe_test` databases (`utf8mb4`) and least-privilege account `bybe_user@localhost`. Flask: `bybe/extensions.py` holds the shared `db` object; `DATABASE_URL` from `.env` feeds `SQLALCHEMY_DATABASE_URI`; `TestingConfig` uses in-memory SQLite; `create_app()` refuses to start without a database URL. Verified: `pytest` passes (5 tests, no MySQL required); `flask shell` query returns `('bybe_dev', 'bybe_user@localhost', 'utf8mb4')` via `mysql+pymysql`. `GET /health` covered by the automated test (dev server not running at verification time). Remaining DEC-016 work (`mysql`-marked tests) is planned for step 1.5.
- 2026-11-18 — Database migrations configured per DEC-015: Flask-Migrate (Alembic) installed and pinned; `migrate` extension registered in `create_app()`; `migrations/` initialized and tracked (empty `versions/` kept via `.gitkeep`). Verified: `pytest` passes (6 tests, including extension registration); `flask db current` connects to MySQL with no revisions yet; no credentials stored in `migrations/`. The first migration will be generated with the `StudyModule` model.
- 2026-11-18 — `StudyModule` model implemented per DEC-017; DEC-016 test strategy completed. `bybe/models.py` defines the model (`content` is `MEDIUMTEXT` on MySQL); first migration `538e37856dec` reviewed and applied to `bybe_dev`. Test fixtures create/drop tables per test; `mysql`-marked tests run against `bybe_test` and are protected by a `_test` database-name guard. Verified: `pytest` passes (9 tests, including save/load, required title, and 100,000-character content on MySQL); `flask db check` reports no pending changes; `bybe_test` is left empty after tests.
- 2026-11-18 — Study-module API implemented per DEC-017; Phase 1 completed. `StudyModule.to_dict()` serializes modules (UTC timestamps with `Z`); `bybe/routes/modules.py` blueprint (`/api/modules`) provides `POST /api/modules` (201, or 400 with per-field errors for missing/blank `title` or `content`, or a title over 200 characters), `GET /api/modules/<id>` (200, or JSON 404), and `GET /api/modules` (200, ordered by id); registered in `create_app()`. Verified: `pytest` passes (17 tests, including 8 route tests in `tests/test_modules.py`); `flask routes` lists the three routes; `flask db check` reports no pending changes (`538e37856dec (head)`); manual check on the dev server: a module was created in `bybe_dev` via POST and retrieved via GET, a POST without a title returned 400 and saved nothing, and `GET /api/modules/999` returned JSON 404. Phase 1 completion criteria met: Flask connects to MySQL, a study module can be created and retrieved, and tests need no external AI services. Endpoints have no authentication and are for local development only until Phase 5.

---

## PHASE 2 — Study Material Import

**Goal:** Allow the application to accept and validate study materials.

### Tasks

Design: DEC-020 (AI-free; extract-only preview; nothing is saved in this phase).

- [x] Write the PDF extractor (`bybe/importing/pdf_extractor.py`); there is no existing extraction code to integrate.
- [x] Validate PDF signatures and file sizes.
- [x] Enforce the 100-page limit (DEC-020).
- [x] Extract text locally using pymupdf.
- [x] Validate extracted word count.
- [x] Enforce the 100–10,000-word limit (maximum per DEC-018).
- [x] Handle corrupted, encrypted, and unreadable files.
- [x] Support pasted text as defined by the approved requirements.
- [x] Provide `POST /api/modules/extract`, returning a preview for a PDF upload or pasted text (DEC-020).
- [x] Add tests for valid and invalid material.

### Completion Criteria

- Valid text-based PDFs can be processed.
- Invalid documents are rejected with appropriate errors.
- No external AI call is needed for PDF text extraction.

**Status:** Completed — verified 2026-11-22.

**Progress:**

- 2026-11-22 — Phase 2 implemented per DEC-020 in four steps. 2.1: PyMuPDF 2.1 pinned; import limits added to `Config` (`MAX_UPLOAD_BYTES` 5 MB, `MAX_CONTENT_LENGTH`, `MAX_PDF_PAGES` 100, `MODULE_MIN_WORDS` 100, `MODULE_MAX_WORDS` 10,000). 2.2: `bybe/importing/` package with `StudyMaterialError` (base), `InvalidFileException`, `UnreadableDocumentException`, and whitespace-based word counting with limit validation. 2.3: `PdfExtractor` checks size, `%PDF-` signature, corruption, password protection, and page count, then extracts text page by page into an `ExtractionResult`. 2.4: `POST /api/modules/extract` returns a JSON preview for a PDF upload or pasted text and saves nothing; errors return `{error_code, error}` with 400, and oversized requests return JSON 413. Verified: `pytest` passes (41 tests, including 6 word-validation, 9 extractor, and 8 endpoint tests; test PDFs are generated in code); `flask routes` lists `POST /api/modules/extract`; `flask db check` reports no pending changes; `pip check` reports no broken requirements; earlier the same day, a PDF uploaded with `curl.exe` to the running dev server returned the expected preview (confirmed by the project owner and by Claude Code). The dev server was not running at UPDATE time, so the live check was not repeated. Steps 2.1–2.3 committed (`c69bb1f`, `9b2a66e`); step 2.4 uncommitted at verification time.

---

## PHASE 3 — Domain Validation and Module Persistence

**Goal:** Ensure imported material belongs to CS/IT before saving it.

### Tasks

- [ ] Integrate CS/IT domain classifier: Gemini checks whether the extracted text (structured JSON, per DEC-004) is relevant to CS or IT. Moved from Phase 2 by DEC-020.
- [ ] Connect extracted text to the domain classification workflow.
- [ ] Implement the local keyword-based fallback: when Gemini is unavailable, compare segments of the extracted text against a large dictionary of CS/IT words and jargon. Moved from Phase 2 by DEC-020.
- [ ] Connect the validator and database through `ModuleImporter`.
- [ ] Persist accepted study modules.
- [ ] Reject off-topic material.
- [ ] Test API failures and invalid classification responses.

### Completion Criteria

- Accepted study material is saved as a private `StudyModule`.
- Rejected material does not create a module.
- The fallback works when Gemini is unavailable.

**Status:** Not Started

---

## PHASE 4 — First Learning Experience: Feynman Essay

**Goal:** Build the first working learning-by-teaching session.

### Tasks

- [ ] Implement the Feynman Essay lesson session.
- [ ] Integrate Tier-1 submission validation.
- [ ] Enforce the 25-word minimum.
- [ ] Implement profanity and anti-copy checks.
- [ ] Follow the documented Tier-2 validation workflow unless an approved revision supersedes it.
- [ ] Build the Gemini evaluation service.
- [ ] Validate structured AI responses.
- [ ] Implement heuristic evaluation fallback.
- [ ] Return accuracy feedback and Lino dialogue.
- [ ] Add tests using mocked Gemini responses.

### Completion Criteria

A student can submit an explanation about an imported study module and receive structured feedback from Lino.

Invalid submissions are rejected appropriately.

Gemini failures do not prevent supported offline practice.

**Status:** Not Started

---

## PHASE 5 — User Progression and Gamification

**Goal:** Connect learning sessions to meaningful student progress.

### Tasks

- [ ] Implement user accounts and authentication.
- [ ] Implement XP and reward rules.
- [ ] Implement the daily soft-capped XP bonus.
- [ ] Implement streak tracking.
- [ ] Implement Lino's evolution stages.
- [ ] Implement in-game currency and wallet handling.
- [ ] Implement the first-teach requirement.
- [ ] Implement the Active Pool spaced-repetition system.
- [ ] Test progression boundaries and database transactions.

### Completion Criteria

Completed learning sessions update the appropriate user, XP, streak, and pet records.

Progression rules follow the approved specifications.

Students can continue studying after the daily bonus cap.

**Status:** Not Started

---

## PHASE 6 — Remaining Learning Modes

**Goal:** Complete Bybe's five-mode learning system.

### Tasks

- [ ] Implement Socratic Back-and-Forth.
- [ ] Implement Lino's Mind Trace.
- [ ] Integrate Mermaid.js visualizations.
- [ ] Implement Analogy Craft.
- [ ] Implement Jargon Flashcards.
- [ ] Add mode-specific validation and tests.

### Completion Criteria

All five modes are accessible and use the shared evaluation and progression systems while preserving their distinct teaching interactions.

**Status:** Not Started

---

## PHASE 7 — Frontend and Lino Integration

**Goal:** Provide a usable browser interface for Bybe's backend.

### Tasks

- [ ] Build responsive HTML/CSS/JavaScript interfaces.
- [ ] Implement study-module management screens.
- [ ] Implement teaching-session screens.
- [ ] Display feedback, progression, and review information.
- [ ] Integrate Jacob's approved Lino illustrations and SVG animations.
- [ ] Connect mascot animation states to application events.
- [ ] Test core interactions and accessibility.

**Note:** Minimal frontend screens may be built during earlier phases to test functionality. This phase focuses on the integrated interface.

### Completion Criteria

A student can complete the core learning workflow through the browser.

**Status:** Not Started

---

## PHASE 8 — Marketplace and Supporting Features

**Goal:** Implement remaining research-scope functionality.

### Tasks

- [ ] Implement the in-app Marketplace.
- [ ] Support eligible community-curated study modules.
- [ ] Implement the required publishing and moderation workflows.
- [ ] Connect marketplace modules to learning sessions.
- [ ] Implement approved cosmetic and inventory features.

### Completion Criteria

Supporting features work with established authentication, database, learning, and progression components.

**Status:** Not Started

---

## PHASE 9 — Integration, Testing, and Evaluation

**Goal:** Verify the complete application against the research objectives.

### Tasks

- [ ] Test complete student workflows.
- [ ] Verify backend and frontend integration.
- [ ] Test validation and error handling.
- [ ] Test Gemini failure scenarios.
- [ ] Review security and secret handling.
- [ ] Test database consistency.
- [ ] Run performance and functional tests.
- [ ] Conduct planned usability evaluation.
- [ ] Resolve critical defects.
- [ ] Prepare deployment and project-defense documentation.

### Completion Criteria

Bybe satisfies the approved requirements and passes the agreed functional, integration, and usability checks.

**Status:** Not Started

---

## 2. Architectural Dependencies

The implementation order should respect these dependencies:

- Study-module persistence depends on a working database.
- Module import depends on local extraction and validation.
- Learning sessions depend on accepted study material.
- AI evaluation depends on valid session submissions.
- XP progression depends on completed learning sessions.
- The Active Pool depends on valid learning history and first-teach status.
- The full frontend depends on stable backend contracts.

Avoid implementing dependent features before their underlying components are sufficiently stable.

## 3. Development Workflow

For each milestone:

1. Read the relevant requirements and accepted decisions.
2. Inspect the existing code.
3. Propose a small implementation plan.
4. Obtain authorization to implement.
5. Write the code and relevant tests.
6. Run tests and manually verify the feature.
7. Review changes before committing.
8. Commit the completed work to Git.
9. Update this roadmap based on verified progress.
10. Record any newly approved architectural decisions.

Coding agents must not mark tasks completed based solely on intended behavior.

## 4. Immediate Next Milestone

**Current priority:** Prepare Phase 3 — Domain Validation and Module Persistence. Plan it through `PROPOSE:`. Open design questions (DEC-020): the `Concept` table and concept-segmentation tasks, which are not yet in this roadmap; the contents of a `Concept`; segmentation behaviour when Gemini is unavailable; and Gemini API setup.

Phases 0, 1, and 2 are complete. Phase 2 delivered local PDF and pasted-text extraction with validation and a preview endpoint (DEC-018, DEC-020). Phase 1 delivered the application structure (DEC-012), environment-based configuration (DEC-013), MySQL connection (DEC-014), migrations (DEC-015), test-database strategy (DEC-016), and the `StudyModule` model with its create/retrieve/list API (DEC-017).

Do not begin complex AI functionality before the backend foundation has been tested.