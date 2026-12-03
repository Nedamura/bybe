# Bybe — Development Roadmap

**Project:** Bybe  
**Reference material:** Bybe Research Paper, Draft v0.7 (not binding; see DEC-019)  
**Development approach:** Incremental, test-driven where practical  
**Current phase:** Phase 6 — Remaining Learning Modes completed 2026-12-02; Phase 7's step 7.11 remains before the demo (2026-12-05). See "Current priority" below.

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

**Goal:** Ensure imported material belongs to CS/IT, split it into grounded concepts, and save it after the student confirms.

Design: DEC-021 (domain check, grounded concepts, analyse-then-save) and DEC-022 (extractor improvements).

### Tasks

- [x] 3.0 Improve the extractor: strip repeated headers/footers and preserve code indentation (DEC-022).
- [x] 3.1 Implement the local keyword-based domain classifier with a CS/IT term dictionary (fallback; moved from Phase 2 by DEC-020).
- [x] 3.2 Set up Gemini: `google-genai`, `GEMINI_API_KEY`/`GEMINI_MODEL` configuration, a client wrapper raising `AIServiceUnavailable`.
- [x] 3.3 Implement the Gemini domain classifier and `FallbackDomainClassifier`; reject off-topic material (moved from Phase 2 by DEC-020).
- [x] 3.4 Add the `Concept` model and migration; include concepts in module retrieval.
- [x] 3.5 Implement grounded concept segmentation (labelled sections marked by line numbers, per the 2026-11-23 DEC-021 amendment) with the offline-draft fallback and per-task Gemini models with a backup list (DEC-023). Planned in five smaller steps:
  - [x] 3.5a Segmentation core without AI: number lines, place sections (with the `first_words` cross-check), cut exact text, group revisits, keep only key terms found in the text, and merge down to 30 concepts.
  - [x] 3.5b Per-task model settings and the backup model list in `GeminiClient` (DEC-023): `GEMINI_DOMAIN_MODEL` and `GEMINI_SEGMENT_MODEL`, move on only after 503/429, 60-second timeout.
  - [x] 3.5c Gemini segmenter: instructions, answer shape, line-numbered material, and an in-memory cache of successful answers (DEC-024); a separate `gemini_segment` live-test marker.
  - [x] 3.5d Offline draft (DEC-021 second amendment): about 200-word page groups (paragraph groups for pasted text) that break and take titles at meaningful bookmarks, otherwise heading-like titles or "Pages X-Y"; the extractor also returns the PDF's bookmarks.
  - [x] 3.5e Fallback segmenter: Gemini first, offline draft when unavailable, `offline_mode` flag.
- [x] 3.6 Provide `POST /api/modules/analyze` through `ModuleImporter` (preview only; nothing saved).
- [x] 3.7 Save modules with concepts in one transaction, with the server-side grounding guard (per-passage, DEC-021 third amendment). Planned in three smaller steps:
  - [x] 3.7a Keep passages in source order: track section start positions in memory during splitting, so grouped and merged concepts join their passages in source order.
  - [x] 3.7b Grounding guard: split concept content at blank lines; every passage and key term must appear in the module content (normalised).
  - [x] 3.7c `POST /api/modules` accepts `concepts`, runs the guard, and saves the module and its concepts in one transaction.
- [x] Test API failures, invalid AI responses, and fallbacks using fake Gemini clients.

### Completion Criteria

- Accepted study material can be analysed into concepts whose content is exact source text, then saved as a private `StudyModule` with its concepts.
- Off-topic material is rejected and does not create a module.
- The domain check and segmentation fallbacks work when Gemini is unavailable.
- Tests pass without calling the real Gemini API.

**Status:** Completed — verified 2026-11-23.

**Progress:**

- 2026-11-22 — Step 3.0 implemented per DEC-022. `PdfExtractor` now reads each line with its position (pymupdf `get_text("dict")`), removes header/footer lines that sit in the top or bottom 15% of the page and repeat on at least half of the pages (`PDF_REPEATED_LINE_SHARE = 0.5` in `Config`; documents under 3 pages are left unchanged), rebuilds code indentation only after lines ending in `:` or `{`, strips icon-font (private-use) characters, and rejects PDFs with no text but with images as `IMAGE_ONLY_PDF`. Verified: `pytest` passes (47 tests, including 15 extractor tests); before the code was handed over, the same code was run on five real lecture PDFs in a scratch copy (headers and page numbers removed, code indented, prose and list numbers unchanged, an image-only PDF rejected); the project owner uploaded a PDF to the running dev server with `curl.exe` and got the expected result, and Claude Code repeated the upload on a separate port (704 words, code indented). Uncommitted at verification time.
- 2026-11-22 — Step 3.1 implemented per DEC-021. `KeywordDomainClassifier` (`bybe/importing/domain_classifier.py`) returns a `DomainResult` (`is_cs_it`, `reason`). It accepts text with at least 3 different CS/IT terms or with CS/IT terms making up at least 2% of its words (`DOMAIN_MIN_DISTINCT_TERMS`, `DOMAIN_MIN_TERM_SHARE` in `Config`). Terms come from a 314-term dictionary (`bybe/importing/cs_it_terms.py`) that leaves out everyday words such as "class", "table", and "memory" and keeps specific forms such as "base class" and "primary key". Matching is whole-word, ignores case, treats hyphens as spaces, and accepts plural endings. `find_cs_it_terms` is kept separate so the step 3.5 offline draft can reuse it for key terms. The shared `DomainClassifier` base class is deferred to step 3.3 (project owner's choice). Verified: `pytest` passes (58 tests, including 11 domain-classifier tests). The same code was run on real PDFs: four CS lecture PDFs were accepted (15–78 different terms, 4.7–10.6% of words), a real ethics PDF was rejected (0 terms), and an IT-and-society course handout was accepted (6 terms); the project owner confirmed that such IT material is in scope. Short pieces of the CS PDFs are sometimes rejected (0–12% of 100-word pieces, 0–1.4% of 300-word pieces). This only matters when Gemini is unavailable. Uncommitted at verification time.
- 2026-11-22 — Step 3.2 implemented per DEC-021. `google-genai` 3.6.1 and `pydantic` 2.14.4 are pinned. `Config` reads `GEMINI_API_KEY` and `GEMINI_MODEL` from the environment and sets `GEMINI_TIMEOUT_SECONDS = 30`; `TestingConfig` sets `GEMINI_API_KEY = None` so tests never reach the real API. The new `bybe/ai/` package has `AIServiceUnavailable` and `GeminiClient.generate_json(instructions, content, answer_shape)`, which sends the instructions as a system instruction, requests JSON in a Pydantic answer shape with temperature 0, and validates the reply. Any request failure or invalid reply raises `AIServiceUnavailable` and is logged. There are no automatic retries. `create_gemini_client(config)` returns an unconfigured client when the key or model is missing, so the app runs without Gemini. Tests inject a fake SDK client. An optional live test is marked `gemini`; normal runs leave it out (`addopts = -m "not gemini"`) and `pytest -m gemini` runs it. Verified: `pytest` passes (70 tests, 1 deselected), including 11 Gemini client tests covering a quota error (429), a timeout, and empty, non-JSON, wrongly typed, and incomplete replies. Before the code was handed over, the SDK's behaviour was checked against the installed library: no retries by default; a wrong key raises `ClientError`; timeouts and connection failures raise `httpx2` errors. Live check: `pytest -m gemini` passed with `gemini-3.5-flash-lite`, run by the project owner and repeated by Claude Code. The answer came back in the expected shape in about 2 seconds. On the same day, `gemini-3.8-flash`, `gemini-3.7-flash`, `gemini-3.6-flash`, and `gemini-3.5-flash` were temporarily overloaded (503 "high demand", 504, or a timeout), and `gemini-2.5-flash` is no longer offered to new users (404). Each failure became `AIServiceUnavailable` as designed. The model is a one-line `.env` setting; the choice between Flash and Flash-Lite will be revisited with real PDFs in steps 3.3 and 3.5. Response time (one Flash answer took 27 seconds against the 30-second timeout) will be measured in step 3.3. Uncommitted at verification time.
- 2026-11-23 — Step 3.3 implemented per DEC-021.
  - **Classes and functions.**
    - `DomainClassifier` is an abstract base class with `classify(text)`.
    - `DomainResult` gains `checked_by` (`"gemini"` or `"keyword"`).
    - `GeminiDomainClassifier` (`bybe/ai/gemini_domain_classifier.py`) asks Gemini through `GeminiClient.generate_json` with a Pydantic `DomainAnswer` (`is_cs_it`, `reason`).
    - `FallbackDomainClassifier(main, backup)` uses the keyword check only when Gemini raises `AIServiceUnavailable`, so other errors are not hidden.
    - `check_domain` raises `OffTopicMaterialException` (`OFF_TOPIC`) with a plain, friendly message and logs the reason.
  - **Prompt.** The text sent to Gemini is wrapped in `<study_material>` tags. Copies of the tags hidden in the material are removed. The instructions say to treat the material only as data, never as instructions. They count the study of IT in society as CS/IT (project owner's ruling).
  - **Owner's choices (2026-11-23).**
    - Gemini receives up to `DOMAIN_SAMPLE_WORDS = 1500` words: three 500-word pieces from the start, middle, and end. Shorter text is sent whole.
    - The `OFF_TOPIC` check is connected to an endpoint in step 3.6 (`/analyze`). `/extract` stays a plain text preview.
  - **Verified.**
    - `pytest` passes: 81 tests, 4 deselected. This includes 22 domain-classifier tests, covering the fallback, the rejection, the tag safeguard, and the sampling.
    - `pip check` reports no broken requirements.
    - `pytest -m gemini` with `gemini-3.5-flash-lite`: 4 live checks passed (the IT-in-society text accepted; the ethics text and a recipe containing an "ignore all earlier instructions" trick rejected). One check first hit a temporary 503 "high demand" error and passed when re-run.
    - Before handover, the same code was run on real material with `gemini-3.5-flash-lite`. Four CS lecture texts and the IT-in-society handout were accepted, and the ethics PDF and the trick recipe were rejected. Responses took 1.1–6.4 seconds (most about 1 second; 1.7 seconds for a 15,404-word document thanks to sampling), well within the 30-second timeout.
    - Flash vs Flash-Lite could not be compared: `gemini-3.8-flash` returned 503 and 429. The comparison moves to step 3.5.
  - **Uncommitted** at verification time.
- 2026-11-23 — Step 3.4 implemented per DEC-021.
  - **Model.** New `Concept` model in `bybe/models.py`:
    - Fields: `id`; `study_module_id`, a foreign key to `study_module` with `ON DELETE CASCADE`; `position`; `title`, up to 200 characters; `content`, `MEDIUMTEXT` on MySQL; and `key_terms`, a JSON list that defaults to `[]`.
    - A unique constraint `uq_concept_module_position` stops two concepts in one module from sharing a position.
    - `StudyModule.concepts` is ordered by `position` and deletes its concepts along with the module.
    - The `MEDIUMTEXT` variant is now a shared `LONG_TEXT` constant. `flask db check` confirmed this changes nothing in the database.
  - **API.**
    - `GET /api/modules/<id>` and the `POST /api/modules` response include `concepts` in position order (`[]` for a new module).
    - `GET /api/modules` adds `concept_count` without sending concept text.
  - **Owner's choices (2026-11-23).**
    - `key_terms` is stored as a JSON column.
    - `concept_count` comes from one database count query (outer join and group by, so modules with no concepts show 0), instead of loading every concept.
  - **Migration.** `f0276b1ccf34` ("Create concept table") was generated, reviewed, and applied to `bybe_dev` by the project owner. Its contents match a copy generated independently by Claude Code before handover.
  - **Verified.**
    - `flask db current` shows `f0276b1ccf34 (head)`, and `flask db check` reports no pending changes.
    - Inspecting `bybe_dev` shows the six `NOT NULL` columns (`content mediumtext`, `key_terms json`), the cascade rule, and the unique constraint.
    - `pytest` passes: 90 tests, 4 deselected. This includes 5 new model tests (save and load, empty key-term default, position order, cascade delete, duplicate position rejected) and 2 new endpoint tests (concepts in order, concept counts without concept text).
    - `pytest -m mysql` passes 3 tests on `bybe_test`. The two new ones check 100,000-character concept content, JSON key terms with non-English characters ("café"), position order, and the count query on MySQL.
    - `flask routes` lists the four module routes, and `pip check` reports no broken requirements.
    - No concepts are created through the API yet (step 3.7).
  - **Uncommitted** at verification time.
- 2026-11-23 — Step 3.5a implemented per DEC-021 (amended 2026-11-23). New module `bybe/importing/segmentation.py`. It uses no AI and no database.
  - **Steps.** `segment(pages, marks, key_terms, max_concepts)`:
    - numbers every non-empty line and records where it starts in the text and which page it is on (`number_lines`)
    - checks each `SectionMark` (`start_line`, `first_words`, `title`) against the text, comparing without case, whitespace, curly quotes, or long dashes. A line number off by up to 3 lines is corrected. Marks with no matching line, an empty title, or a backwards position are rejected and counted.
    - cuts the original text from each accepted line to the next, so concept content is always an exact slice
    - sets aside `skip` sections and any text before the first section as `SkippedPart`s
    - groups revisited titles into one concept, ignoring case
    - keeps only key terms that appear in the concept's text, without duplicates
    - merges the smallest concept into its smaller neighbour until at most `max_concepts` remain (the merged concept takes the neighbour's title)
    - when no mark can be placed, returns no concepts and skips the whole text; step 3.5e will treat this as Gemini being unusable
  - **Verified.**
    - `pytest` passes: 103 tests, 4 deselected, including 13 new segmentation tests and `pip check` clean.
    - The project's code was also run on the 10 line-number answers saved from the 2026-11-23 real-Gemini experiment (five documents, two models). Concept counts matched the experiment (8–14 per document), no marks were rejected, every concept was exact source text, and forcing a limit of 5 merged without losing or reordering any word.
  - **Not yet wired** into an endpoint (step 3.6); the 30-concept limit is passed in as an argument and is not yet in `Config`.
  - **Notes.**
    - The project owner turned on Ruff formatting in their editor. It flags one optional simplification, SIM114 in `merge_down_to`, which is left as is.
    - **Uncommitted** at verification time.
- 2026-11-23 — Step 3.5b implemented per DEC-023 and the DEC-021 amendment of 2026-11-23.
  - **Settings.** `Config` adds `GEMINI_DOMAIN_MODEL` and `GEMINI_SEGMENT_MODEL`. Each holds one model name or a comma-separated list tried in order; empty means use `GEMINI_MODEL`. `GEMINI_TIMEOUT_SECONDS` is now 60. `.env.example` documents the new settings. The project owner's `.env` sets `GEMINI_SEGMENT_MODEL=gemini-3.6-flash,gemini-3.5-flash-lite`, and the domain check keeps `GEMINI_MODEL=gemini-3.5-flash-lite`.
  - **Client.**
    - `GeminiClient` takes a list of `models`. `generate_json` moves to the next model only after a 429 or 503 `APIError`, and logs a warning when it does.
    - Timeouts, connection failures, other API errors (such as 500 and 400), and badly shaped answers raise `AIServiceUnavailable` at once.
    - It logs the model that answered, and raises `AIServiceUnavailable` when every model was busy or out of quota.
    - `create_gemini_client(config, model_setting)` reads the task's setting (for example `"GEMINI_SEGMENT_MODEL"`).
  - **Formatting.** With the project owner's approval, `ruff.toml` sets Ruff's line length to 100 to match the existing code. Lines that Ruff had wrapped at its default of 88 were unwrapped, including in `tests/test_segmentation.py` (formatting only). About 22 older files still differ from Ruff's formatting and will change as they are edited.
  - **Verified.**
    - `pytest` passes: 111 tests, 4 deselected. `tests/test_gemini_client.py` has 19 tests, covering moving on after 503 and 429, stopping after a timeout, 500, 400, or a bad answer, all models failing, the log message, reading the model list, and falling back to `GEMINI_MODEL`.
    - `pytest -m gemini` passes 4 of 4 through the new client (domain setting falling back to `gemini-3.5-flash-lite`).
    - Before handover, the same code was run against real Gemini with `gemini-3.8-flash,gemini-3.5-flash-lite`. `gemini-3.8-flash` returned 503, the client moved on, and `gemini-3.5-flash-lite` answered: 3.4 seconds in total.
    - Ruff reports all changed Python files formatted, and `pip check` is clean.
  - **Not yet used by a task:** the domain classifier and the segmenter are connected to their settings in steps 3.5c and 3.6.
  - **Uncommitted** at verification time.
- 2026-11-23 — Step 3.5c implemented per DEC-021 (amended 2026-11-23), DEC-023, and DEC-024 (accepted the same day).
  - **What `GeminiSegmenter.split(pages)` does** (`bybe/ai/gemini_segmenter.py`):
    - numbers the lines (`L1: ...`) and wraps them in `<study_material>` tags (reusing `wrap_material`)
    - reuses a cached answer when the fingerprint of instructions and material matches; otherwise asks Gemini through `GeminiClient` for a `SegmentAnswer` (suggested title, sections with `start_line`, `first_words`, and `concept`, and key terms per concept)
    - passes the answer to the step 3.5a `segment()`
    - raises `AIServiceUnavailable` when no concept could be placed
    - stores only answers that produced concepts
    - sets the trimmed suggested title
  - **Prompt.** The instructions are the ones used in the experiment, with the concept limit taken from configuration.
  - **Cache.** `AnswerCache` keeps up to `SEGMENT_CACHE_SIZE = 50` answers in memory and drops the oldest.
  - **Other changes.**
    - `Config` adds `MAX_CONCEPTS_PER_MODULE = 30`.
    - `Segmentation` gains a `suggested_title` field (default `""`).
    - `pytest.ini` adds a `gemini_segment` marker. Plain `pytest` leaves out both live groups, so live splitting runs only with `pytest -m gemini_segment`.
  - **Verified.**
    - `pytest` passes: 119 tests, 5 deselected. This includes 8 new splitter tests with a fake Gemini, covering the numbered and tagged request, exact concepts, unusable answers, passing on unavailability, cache hits and misses, failures not cached, and the cache limit.
    - `pip check` is clean, and Ruff reports the changed files formatted.
    - **Live:** before handover, the same code split the live-test lecture with `gemini-3.6-flash` in 10.6 seconds (3 concepts, 0 rejected marks, exact text), and a second split was served from the cache with no request.
    - At UPDATE time, `pytest -m gemini_segment` **failed twice**: `gemini-3.6-flash` returned 504 DEADLINE_EXCEEDED after the full 60 seconds. A one-sentence request to `gemini-3.6-flash` also timed out after 60 seconds, so the model was degraded generally. As DEC-023 specifies, a 504 does not move on to the backup model.
    - The project's code split the same lecture with `gemini-3.5-flash-lite` in 2.1 seconds (3 concepts, 0 rejected, exact text).
  - **Open point raised for the project owner:** while 3.6 Flash is degraded in this way, every split waits 60 seconds before the offline draft, even though Flash-Lite is answering.
  - **Resolved the same day:** the project owner reversed the development order to `GEMINI_SEGMENT_MODEL=gemini-3.5-flash-lite,gemini-3.6-flash`, recorded in DEC-023, to revisit before Phase 9. Moving on after a 504 was not adopted.
  - **Not yet connected to an endpoint** (steps 3.5e and 3.6).
  - **Uncommitted** at verification time.
- 2026-11-23 — Step 3.5d implemented per DEC-021 (second amendment, approved 2026-11-23).
  - **Extractor.** `PdfExtractor` now also returns the PDF's bookmarks as `(title, page)` pairs (`ExtractionResult.bookmarks`, empty by default).
  - **New module `bybe/importing/offline_draft.py`.** It uses no AI. `offline_draft(pages, bookmarks, max_concepts, target_words)`:
    - cleans bookmarks: removes `Slide N:`, ignores names left empty or longer than 10 words, skips repeats and pages outside the material
    - groups pages, or paragraphs for single-page and pasted text, into chunks of about `OFFLINE_DRAFT_WORDS = 200` words. A chunk breaks when full, or at a meaningful bookmark once half full, and a very small last chunk joins the previous one.
    - titles each chunk from its bookmark, else the first heading-like line among its first three lines, else "Page N" or "Pages X-Y"
    - adds key terms from the CS/IT dictionary that appear in the chunk
    - cuts the exact text with the step 3.5a `cut_sections` and merges down to the concept limit
    - skips nothing
    - suggests the first heading-like line as the module title; for PDFs, step 3.6 will use the file name
  - **Verified.**
    - `pytest` passes: 134 tests, 5 deselected. This includes 13 offline-draft tests and 2 extractor bookmark tests.
    - `pip check` is clean, and Ruff reports the changed files formatted.
    - The project's code on the five real test documents gave 3, 7, 9, 27, and 18 concepts of 101–527 words (as in the approved prototype). Every concept was exact text, and the concepts together contain every word of the material in order.
  - **Not yet used:** the switch from Gemini to the offline draft comes in step 3.5e.
  - **Uncommitted** at verification time.
- 2026-11-23 — Step 3.5e implemented per DEC-021, completing step 3.5.
  - **`FallbackSegmenter.split(pages, bookmarks)`** (in `bybe/importing/offline_draft.py`):
    - returns the `GeminiSegmenter` result unchanged when Gemini answers
    - runs the offline draft when it raises `AIServiceUnavailable`, and logs that it did. This covers busy or out-of-quota models, timeouts, no key, a badly shaped answer, or an answer where no section could be placed.
    - lets any other error through
  - `Segmentation` gains `offline_mode` (default `False`); the offline draft sets it to `True`.
  - **Verified.**
    - `pytest` passes: 137 tests, 5 deselected, including 3 fallback tests and `offline_mode` checks on both paths. `pip check` is clean, and Ruff reports the changed files formatted.
    - With no Gemini key, the project's code turned the real database lecture PDF into 7 offline concepts of exact text, with `offline_mode=True`.
    - With the real key (`GEMINI_SEGMENT_MODEL=gemini-3.5-flash-lite,gemini-3.6-flash`), it split the live-test lecture into 3 concepts of exact text with `offline_mode=False`, taking 10.3 seconds. This was slower than Flash-Lite's 2–4 seconds earlier the same day; which model answered was not logged in this check.
  - **Step 3.5 summary (3.5a–3.5e):** line-number segmentation core, per-task models with a backup list, the Gemini segmenter with an answer cache, the offline draft, and the fallback switch. It is not yet connected to an endpoint (step 3.6).
  - **Uncommitted** at verification time.
- 2026-11-23 — Step 3.6 implemented per DEC-021, DEC-023, and DEC-024.
  - **New `bybe/importing/module_importer.py`.**
    - `StudyMaterial` holds the source, file name, pages, and bookmarks; its `text` joins the pages the way the extractor does.
    - `ModuleImporter.analyze(material)` runs `check_domain` (off-topic raises `OFF_TOPIC` before any splitting), then `FallbackSegmenter.split`. It returns the DEC-021 preview: `source`, `filename`, `word_count`, `text`, `suggested_title`, `domain` (`checked_by`, `reason`), `offline_mode`, `concepts` (`position`, `title`, `content`, `key_terms`, `pages`), and `skipped`.
    - **Suggested title:** Gemini's suggested title is used. An offline PDF draft is titled from the file name (`title_from_filename`), per the DEC-021 second amendment.
    - `create_module_importer(config)` builds the domain check (Gemini with `GEMINI_DOMAIN_MODEL`, keyword backup) and the splitter (Gemini with `GEMINI_SEGMENT_MODEL` and an `AnswerCache`, offline-draft backup).
    - `create_app` builds the importer once and stores it in `app.extensions["module_importer"]`, so the cache is shared by all requests.
  - **Route.** `POST /api/modules/analyze` reads a PDF upload or pasted text (shared helpers `make_extractor` and `pasted_text`, also used by `/extract`), checks the word count, and returns the preview. `StudyMaterialError` errors return 400 `{error_code, error}`. It saves nothing.
  - **Verified.**
    - `pytest` passes: 149 tests, 5 deselected. This includes 5 importer unit tests with fakes and 7 endpoint tests. The tests have no Gemini key, so they exercise the keyword check and the offline draft. The existing `/extract` tests pass after the refactor.
    - `flask routes` lists `POST /api/modules/analyze`, `pip check` is clean, and Ruff reports the changed files formatted.
    - **Live**, with the real `.env` through the app's test client and the project's code: the database lecture PDF gave 12–13 concepts with `offline_mode=False`, and every part of every concept was exact text. One concept grouped separate sections of a revisited topic, so its content is not a single continuous slice.
    - A repeat request was served from the cache in 1.0–1.3 seconds instead of 4.8–6.2 seconds.
    - Before handover, with identical code, Flash-Lite returned 503 and `gemini-3.6-flash` returned 504 at 60 seconds. The endpoint then returned the offline draft after about 72 seconds: the worst-case wait under DEC-023 as recorded.
  - **For step 3.7:** the grounding guard must check each section of a grouped concept, as the parts are separated by blank lines, rather than the whole concept as one slice.
  - **Uncommitted** at verification time.
- 2026-11-23 — Step 3.7a implemented by Claude Code at the project owner's request (`IMPLEMENT: 3.7a`), per the DEC-021 third amendment (option A′).
  - **Changes in `bybe/importing/segmentation.py`:**
    - `cut_sections` now returns `Section` objects with each piece's start position.
    - `DraftConcept` gains `passages`, the `(start, text)` pairs of its passages, kept in memory only. They are not in the preview, the cache, or the database.
    - `join_passages()` joins passages sorted by start, separated by a blank line.
    - `group_concepts` and `combine` build content through `join_passages`, and `combine` stores the merged passages sorted.
  - **Change in the offline draft:** each chunk records its single passage, so offline chunks also merge in order.
  - **Fixed:** a grouped concept (A + C) merged with the concept between its parts (B) now reads A, B, C instead of A, C, B.
  - No migration, and no change to the API or the preview shape.
  - **Verified.**
    - `pytest` passes: 150 tests, 5 deselected. The merge-test helper now gives positions, and the new `test_merging_keeps_passages_in_source_order` covers the A, C, B case.
    - `pip check` is clean, and Ruff reports the changed files formatted.
    - With the project's code and no Gemini requests: the offline draft on the five real test documents gave unchanged results (exact text, nothing lost).
    - The 10 saved line-number answers from the 2026-11-23 experiment, at concept limits of 30, 5, and 3, gave 197 of 197 concepts whose passages are exact text, in source order, and equal to the content.
  - **Uncommitted** at verification time.
- 2026-11-23 — Step 3.7b implemented by Claude Code at the project owner's request (`IMPLEMENT: 3.7b`), per the DEC-021 third amendment.
  - **New `bybe/importing/grounding.py`:**
    - `passages_of(content)` splits concept content at blank lines (including blank lines with spaces and `

` line endings) into non-empty passages.
    - `check_grounding(module_content, concepts)` raises `UngroundedConceptException` (new in `bybe/importing/exceptions.py`, a `StudyMaterialError`) with code:
      - `UNGROUNDED_CONCEPT` when a concept has no text, or any passage, normalised with the existing `squash`, is not in the normalised module text
      - `UNGROUNDED_KEY_TERM` when a key term is empty or not in its own concept's text
    - Messages name the concept's position. Passage order and repetition are not checked.
  - **Verified.**
    - `pytest` passes: 159 tests, 5 deselected, including 9 grounding tests (splitting, exact and grouped concepts accepted, case, spacing, line-ending and curly-quote differences tolerated, invented passages and empty content rejected, key terms from elsewhere in the module and empty key terms rejected).
    - `pip check` is clean, and Ruff reports the files formatted.
    - With the project's code and no Gemini requests, the guard accepted all 35 of Bybe's own splits: the 10 saved line-number answers at concept limits of 30, 5, and 3, and the offline drafts of the five real documents, including all key terms. It rejected all 35 copies with one invented sentence added.
  - **Not yet used:** it is called when saving in step 3.7c.
  - **Uncommitted** at verification time.
- 2026-11-23 — Step 3.7c implemented by Claude Code at the project owner's request (`IMPLEMENT: 3.7c`), per DEC-021 (third amendment). This completes step 3.7 and Phase 3.
  - **Change in `POST /api/modules`.** It accepts an optional `concepts` list:
    - `concept_shape_problem()` enforces a list of at most `MAX_CONCEPTS_PER_MODULE`, where each item is an object with a title (non-empty, at most 200 characters), text content, and key terms as a list of text.
    - `read_concepts()` trims titles and key terms and runs `check_grounding` against the module content.
    - Any problem returns 400 `{"errors": {"concepts": "<message naming the concept>"}}` and saves nothing.
    - Otherwise the module and its concepts (positions 1..n in request order) are written in a single commit.
    - Without `concepts`, behaviour is unchanged.
  - **Verified.**
    - `pytest` passes: 173 tests, 5 deselected, including 14 save tests:
      - saving in order (including a grouped concept) and reading back identically
      - trimming of titles and key terms
      - saving without concepts
      - invented text and wrong key terms rejected with nothing saved
      - seven shape rules
      - the full analyse-then-save round trip
      - a MySQL save
    - `pytest -m mysql` passes 4 tests on `bybe_test`.
    - `flask db current` shows `f0276b1ccf34 (head)`, and `flask db check` reports no pending changes; no migration was needed.
    - `flask routes` lists the five module routes, `pip check` is clean, and Ruff reports the files formatted.
    - **Live, before handover:** with the project's code and real Gemini, saved to an in-memory database, the database lecture PDF was analysed into 13 concepts (50 key terms) and the relational lecture PDF into 12 concepts (43 key terms). Both saved with 201 and all concepts stored. During the run, Flash-Lite returned 503 and the backup list moved on to `gemini-3.6-flash`, which answered.
    - **Live on the development server, run by the project owner:**
      - `flask run` on port 5001; the database lecture PDF was posted to `/api/modules/analyze` with `curl.exe` (real Gemini, `offline_mode` false), and the preview was saved with `POST /api/modules`.
      - The project owner confirmed the rows in MySQL with a SELECT query.
      - Claude Code then read `bybe_dev` without changes: module 2, "Fundamentals of Database Systems", has 14 concepts in positions 1..14, and every passage is exact text of the module content.
  - **Uncommitted** at verification time.
- 2026-11-23 — **Phase 3 completed.** All four completion criteria were verified:
  - **Analysed and saved:** accepted material is analysed into concepts of exact source text and saved as a `StudyModule` with its concepts. Shown by the tests and by the live development-server run above.
  - **Off-topic rejected:** off-topic material returns `OFF_TOPIC` from `/analyze`, before any splitting, and `/analyze` never saves.
  - **Fallbacks work:** when Gemini is unavailable, the keyword check and the offline draft take over. Shown by the tests, which run without a key, and by live runs in steps 3.5c and 3.6, including an offline draft after 503 and 504 responses.
  - **No real Gemini in tests:** the suite never calls the real API (`TestingConfig` has no key; live tests are marked `gemini` or `gemini_segment` and left out by default).
  - The remaining task, "Test API failures, invalid AI responses, and fallbacks using fake Gemini clients", is covered by the client, domain-classifier, segmenter, fallback, importer, and endpoint tests.

---

## PHASE 4 — First Learning Experience: Feynman Essay

**Goal:** Build the first working learning-by-teaching session.

### Tasks

Plan: DEC-028 (Accepted 2026-11-25), building the foundations of DEC-026 (Accepted 2026-11-25). Step 4.0 (experiment on real concepts) was run on 2026-11-25 before approval.

- [x] 4.1 Free checks (Tier 1): sanitising, 25–600 words, starter profanity list, 3-word-phrase copy check (0.40).
- [x] 4.2 Storage: `teaching_session` and `teaching_attempt` tables and the `concept.seatwork_questions` column, with a migration.
- [x] 4.3 `GeminiClient`: one retry after a 503, per-task timeouts, and the `GEMINI_LISTEN_MODEL`, `GEMINI_QUESTION_MODEL`, and `GEMINI_GRADE_MODEL` settings (amends DEC-023).
- [x] 4.4 Lino listens after a Feynman Essay: reaction and needs, "in English" and "on topic" checks (Tier 2), quote-checked wrong ideas.
- [x] 4.5 Seatwork questions (once per concept, passage-checked, stored) and grading (quote-checked verdicts, "what Lino believes", score counted by code).
- [x] 4.6 Session endpoints (`/api/sessions`, `/lessons`, `/finish`), "Lino is taking a nap" when Gemini is unavailable, and a live run on saved concepts.
- [x] Tests with a fake Gemini for every step.

### Completion Criteria

A student can teach Lino one or more concepts of an imported study module in a session, and then see Lino's seatwork, graded with Lino's score, what he got wrong, and what he was never taught.

Invalid submissions (too short or long, not allowed words, copied, not in English, off topic) are rejected with plain messages.

Gemini failures never lose a student's work: lessons say Lino is unavailable, sessions stay open, and lessons resume when Gemini is available.

**Status:** Completed — verified 2026-11-26.

**Progress:**

- 2026-11-25 — Step 4.1 (free checks, Tier 1) implemented per DEC-028 (commit `accf51c`). New `bybe/lessons/` package: `LessonError` and `ExplanationRejected` (error code plus plain message); `sanitize` removes invisible characters (zero-width, soft hyphen, text-direction marks, byte order mark, control characters) and tidies whitespace while keeping the student's own characters; `check_length` (25–600 words, `TOO_SHORT` / `TOO_LONG`, message gives the count); `check_allowed_words` (starter list of 45 words in `not_allowed_words.py`, whole words, look-alike spellings such as `sh1t`, `NOT_ALLOWED_WORDS`, never repeats the word); `check_not_copied` (share of the explanation's 3-word phrases found in the concept's text, 0.40 or more is `COPIED`); `check_explanation` runs them in that order and returns the sanitised text and word count. New `Config` settings `LESSON_MIN_WORDS`, `LESSON_MAX_WORDS`, `COPY_PHRASE_WORDS`, `COPY_MAX_SHARE`. Not yet connected to an endpoint (step 4.6). Verified: `pytest` passes (203 tests, 5 live-Gemini tests deselected; 35 in `test_free_checks.py` and `test_config.py`, covering the exact limits, a copy stitched from different parts of the notes, a short quote that is allowed, ordinary words containing a not-allowed word, and the order of checks); Ruff reports no problems in the new files; a scan found no hidden characters in any `.py` file.
- 2026-11-25 — Step 4.2 (storage) implemented per DEC-028 (commit `ded7f85`). `bybe/models.py`: `TeachingSession` (`teaching_session`: `created_at`, `finished_at`, `results` JSON; `is_finished`; `to_dict()` with its lessons and results); `TeachingAttempt` (`teaching_attempt`, one lesson: session, concept, `lesson_type`, explanation, `lino_reaction`, `needs` JSON, `simplicity`, `created_at`; lessons load in the order taught; deleting a session deletes its lessons; `ON DELETE CASCADE` from concept); `Concept.seatwork_questions` (JSON, empty until written, left out of `Concept.to_dict()` because questions carry their answers); `iso_utc()` helper. Migration `349b35886f61` applied to `bybe_dev`, and its downgrade and re-upgrade tested; the 14 saved concepts are unchanged. Verified: `pytest` passes (216 tests, 5 live-Gemini tests deselected; 13 in `test_teaching_models.py`); `pytest -m mysql` passes (6 tests against `bybe_test`, including MySQL storage of a 600-word explanation and JSON with an emoji, and lessons deleted with their module); `flask db current` reports `349b35886f61 (head)`; `flask db check` reports no new upgrade operations.
- 2026-11-25 — Step 4.3 (`GeminiClient`) implemented per DEC-028, amending DEC-023 (commit `c29d122`). `send_with_one_retry`: after a 503 the same model is tried once more after `GEMINI_RETRY_DELAY_SECONDS` (3 s); a model still busy, or out of quota (429, no pause), moves to the next model; other failures and bad answers stop as before. The retry applies to every task, including importing. `create_gemini_client` takes an optional per-task timeout setting (importing keeps `GEMINI_TIMEOUT_SECONDS`, 60 s). New settings: `GEMINI_LISTEN_MODEL`, `GEMINI_QUESTION_MODEL`, `GEMINI_GRADE_MODEL` (empty means `GEMINI_MODEL`), `GEMINI_LISTEN_TIMEOUT_SECONDS` (20), `GEMINI_QUESTION_TIMEOUT_SECONDS` and `GEMINI_GRADE_TIMEOUT_SECONDS` (45); `.env.example` updated. Verified: `pytest` passes (225 tests, 5 live-Gemini tests deselected; 34 in `test_gemini_client.py` and `test_config.py`, covering a successful retry, busy twice then the next model, 429 without a pause, failures on the retry, the per-task timeout, and the retry pause); `pytest -m gemini` passes (4 live domain-check tests against real Gemini with the new client). The lesson model settings are not yet used (step 4.4 onward).
- 2026-11-26 — Step 4.4 (Lino listens) implemented per DEC-028 (commit `6efac69`). `bybe/ai/gemini_listener.py`: the listening prompt (step 4.0 round 2 plus an "in English" check), the `ListenAnswer` shape, `GeminiListener` (concept title, notes, and explanation in tags; hidden copies of the tags removed), and `create_lino_listener` (`GEMINI_LISTEN_MODEL`, 20-second timeout). `bybe/lessons/quotes.py`: `quote_found` ignores case, spaces, punctuation, and look-alike characters, and accepts 2-letter terms. `bybe/lessons/listening.py`: `listen_to_explanation` rejects `NOT_ENGLISH` then `OFF_TOPIC` (Tier 2); keeps a wrong idea only when its student quote is found in the explanation and its notes quote in the concept's text (otherwise "unsure"); keeps unexplained terms only if they appear in the explanation; caps the lists; limits simplicity to 0–1; treats an empty reaction as unavailable; returns `LinoHeard` (reaction, needs, simplicity). Not yet saved or connected to an endpoint (step 4.6). Verified: `pytest` passes (254 tests, 8 live-Gemini tests deselected; 29 new); `pytest -m gemini` on `test_gemini_listen_live.py` passes (3 live tests: a wrong idea caught with both quotes verified, an off-topic explanation rejected, a Filipino explanation rejected); a live run with Flash-Lite busy twice moved to `gemini-3.6-flash`, which answered in about 20 seconds, and an earlier run in which 3.6 Flash also timed out ended as unavailable, as designed. Observation: 3.6 Flash is a slow listening backup (about 20 seconds, sometimes over the timeout).
- 2026-11-26 — Step 4.5 (seatwork and grading) implemented per DEC-028 (commit `aa6c106`). `bybe/ai/gemini_seatwork.py`: the question and grading prompts (step 4.0 round 2), answer shapes, `GeminiQuestionWriter` and `GeminiGrader` (hidden tags removed; a concept title can't add attributes), and `create_question_writer` / `create_grader` (`GEMINI_QUESTION_MODEL` and `GEMINI_GRADE_MODEL`, 45-second timeouts). `bybe/lessons/seatwork.py`: questions kept only if their answer passage is found in the concept's text; stored on the concept only if at least 3 pass (otherwise unavailable, nothing stored); 3 asked per session, rotated across gradings; questions whose answer overlaps a wrong idea Lino picked up while listening are asked first (added at the project owner's request). `bybe/lessons/grading.py`: `grade_session` sends one request for every concept in the session with all of its explanations; "correct" without the student's quote becomes "not taught", "wrong" without it becomes "unsure"; a skipped question makes the answer unusable; adds "Lino believes" from listening, Lino's score counted by code, and average simplicity as a note. New questions stay attached to the concept if grading fails, for step 4.6 to save. The shared `sdk_options` test fixture moved to `tests/conftest.py`. Not yet saved or connected to an endpoint (step 4.6). Verified: `pytest` passes (296 tests, 9 live-Gemini tests deselected); `pytest -m mysql` passes (6 tests); `test_gemini_seatwork_live.py` passed against real Gemini (questions written and passage-checked, a partial explanation graded "not taught" for what it left out); live runs showed a wrong idea graded "wrong" next to the notes' passage and the rotation asking the next 3 questions. Observations: Flash-Lite was busy almost throughout, so 3.6 Flash answered after the retry (questions plus grading about 40 seconds); the same answer was graded "wrong" in one run and "not taught" in another, with no false accusation either time.
- 2026-11-26 — Step 4.6 (session endpoints) implemented per DEC-028 (commits `9e1c1dd`, `ba34517`). `bybe/lessons/teaching.py`: `LessonServices` (listener, question writer, grader; built once in `create_app`), `teach_lesson` (free checks, then Lino listens, then the lesson is saved; rejections and unavailability save nothing), `finish_session` (grades and saves the results and finish time; a finished session is returned without a request; if grading fails the session stays open and new seatwork questions are kept), `times_graded_before` (earlier finished sessions on a concept, for rotation). `bybe/routes/sessions.py`: `POST /api/sessions`, `GET /api/sessions/<id>`, `POST /api/sessions/<id>/lessons`, `POST /api/sessions/<id>/finish`; replies `400` (rejections and bad requests), `404`, `409 SESSION_FINISHED`, and `503 LINO_UNAVAILABLE` ("Lino is taking a nap. Please try again in a few minutes."). Refinements after the live run, at the project owner's request: a seatwork answer is shown as wrong only when listening verified the same mistake (otherwise "unsure"); the grading prompt makes something described without naming the term the question asks about "not taught", never wrong; "unsure" answers are not counted in Lino's score (results gain `out_of`; the session score is `{correct, out_of}`); lessons include `concept_title`, for the Phase 7 requirement to show the current concept's title at the top of the teaching screen. Verified: `pytest` passes (321 tests, 9 live-Gemini tests deselected; 21 in `test_sessions.py`); `pytest -m mysql` passes (7 tests, including a whole session in MySQL); `flask routes` lists the four endpoints; `flask db check` reports no new upgrade operations. Live run through the real endpoints with real Gemini on the project owner's saved concepts #6 (Relational DBMS) and #13 (Database Languages and SQL): a copied explanation was rejected (`COPIED`, no request); two lessons were saved with Lino's reactions (24 s and 5 s); finishing wrote and stored seatwork questions for both concepts and graded the session (14 s), with both key mix-ups graded wrong next to the notes and listed under "Lino believes". Teaching session 1 is saved in `bybe_dev` (its results use the score format from before `out_of` was added). A live re-grade of the same explanation after the prompt change graded the DQL question "not taught" instead of a false "wrong".
- 2026-11-26 — **Phase 4 completed.** Completion criteria checked: (1) a student can teach Lino one or more concepts of an imported module in a session and then see Lino's seatwork, graded with his score, what he got wrong, and what he was never taught — verified by the live run above; (2) invalid submissions are rejected with plain messages — too short or long, not allowed words, and copied (tests, and `COPIED` in the live run), not in English and off topic (tests, and the step 4.4 live tests); (3) Gemini failures never lose a student's work — endpoint tests show nothing is saved and `503 LINO_UNAVAILABLE` is returned when Lino can't listen, and a session whose grading fails stays open, keeps its new questions, and can be finished later; the retry and backup model path was seen working live in steps 4.4 and 4.5. Known limitations: no offline lesson evaluator (by design, DEC-028); slow replies when Flash-Lite is busy (about 15–40 seconds with the 3.6 Flash backup); Lino sometimes asks what an abbreviation stands for despite the prompt; grading verdicts can vary between runs.

---

## PHASE 5 — User Progression and Gamification

**Goal:** Connect learning sessions to meaningful student progress.

### Tasks

Plan: DEC-029 (Accepted 2026-11-28), with DEC-025 (Accepted 2026-11-28) and the non-punitive principles of DEC-008 (Accepted 2026-11-28). Step 5.0 (simulation of the progression rules) was run on 2026-11-27 and 2026-11-28 before approval. Currency and the wallet moved to Phase 8.

- [x] 5.1 Accounts and ownership: sign up, sign in, sign out, `GET /api/me` (Flask-Login, hashed passwords); owners on modules and sessions; `flask claim-data`; duck customisation fields (name, colour).
- [x] 5.2 Progression: XP ledger; 10 XP per lesson (up to 3), 10 per correct seatwork answer, 5 per improvement; double XP for the first session of each Manila day; streaks; an account level from lifetime XP (250 XP for level 2, then 60 more per level, no cap); Lino's growth (Egg, Duckling after the first finished session, Young Duck at Level 5, Adult Duck at Level 10); awarded at finish in the same transaction.
- [x] 5.3 Active Pool and Lino's memory per concept: up to 3 modules, pause and return; ticking a module's concepts in the Library (editable while the module is in the pool); the per-concept review ladder (1, 3, 7, 14, 30 days) updated at finish; set-aside concepts frozen for 30 days, then a slow fade.
- [x] 5.4 Session builder: `POST /api/sessions/plan` (reviews first, new concepts taking turns between the pool's modules, each in module order, up to 3 lessons, template lines, plan saved with the session); seatwork of at most 6 questions shared by concept size; a cap of 6 lessons per session; "Choose what to teach" (one pool module and up to 6 of its ticked concepts, shown in groups: needs fixing, due, new, practice; extra practice never moves the ladder up); ticking only while a module is out of the pool, teaching only in the pool, and returning a module makes only what came due while paused due today (DEC-029 amendment "simpler Library and Active Pool", Accepted 2026-11-28).
- [x] 5.5 Ranks and titles: subject areas at import (suggested by the CS/IT check, editable); Mastery Points; 20 ranks from total MP with the 7-day rank-down rule; titles per area from Undergraduate up, rusty but never lost; up to 3 titles on the profile.
- [x] Test progression boundaries, the non-punitive principles, and database transactions.

### Completion Criteria

Students have their own accounts, and only see their own modules, sessions, and progress.

Finishing a session updates the student's XP, streak, Lino's growth, the review schedule of the concepts taught, Mastery Points, rank, and titles, in one transaction.

The session builder plans sessions from the student's Active Pool, mixing due reviews with new concepts.

Progression follows DEC-029 and the non-punitive principles: studying is never blocked, and nothing earned is ever taken away.

**Status:** Completed (2026-11-29)

**Progress:**

- 2026-11-27 and 2026-11-28 — Step 5.0 (simulation of the progression rules, no Gemini, no project code): 300–400 simulated months for casual, regular, and keen students; results recorded in DEC-029.
- 2026-11-28 — Step 5.1 (accounts and ownership) implemented per DEC-029 (commit `2e443f3`). New `User` model (username stored in lowercase, Werkzeug scrypt password hash, duck name and colour); `bybe/accounts.py` (username 3–30 letters, digits, or underscores; password 8–128 characters; duck colours yellow, white, brown, grey, blue, pink; a login check that takes about the same time whether or not the username exists; the Flask-Login user loader and a JSON `401 NOT_SIGNED_IN` reply; write requests to `/api/` must be JSON, except file uploads to the two upload endpoints, otherwise `415 JSON_REQUIRED`); `bybe/routes/auth.py` (`POST /api/auth/signup`, which signs in, `/login`, `/logout`; `GET` and `PATCH /api/me`); every module and session endpoint requires sign-in, and other students' modules, sessions, and concepts return 404; `/health` stays public; `flask claim-data <username>` gives ownerless data to an account. Settings: `SESSION_COOKIE_SAMESITE` and `REMEMBER_COOKIE_SAMESITE` `Lax`, 30-day remember cookie, `PASSWORD_HASH_METHOD`. New dependency `Flask-Login==0.6.3`. Migration `41018e28a4e5` (user table; nullable `user_id` on `study_module` and `teaching_session` with named foreign keys) applied to `bybe_dev`, with its downgrade and re-upgrade tested; the project owner's 2 modules and 1 teaching session are kept, ownerless until claimed with `flask claim-data`. Verified: `pytest` passes (369 tests, 9 live-Gemini tests deselected; 48 new in `test_auth.py`, `test_ownership.py`, and `test_commands.py`; existing endpoint tests now sign in as a test student); `pytest -m mysql` passes (7 tests); `flask db current` reports `41018e28a4e5 (head)`; `flask db check` reports no new upgrade operations; `flask routes` lists the five account endpoints; `pip check` reports no broken requirements. Not yet done: the project owner signing up and running `claim-data` on `bybe_dev`. Test-only detail: tests share one app context, so a test hook clears Flask-Login's cached user before each request (a real server starts every request fresh). Flask-Login 0.6.3 emits a Python 3.14 deprecation warning (`datetime.utcnow`) during tests; harmless.
- 2026-11-28 — Step 5.2 (progression) implemented per DEC-029 with its account level and XP tweak amendments (commit `f360882`). `bybe/progress/rules.py`: Manila calendar days (fixed UTC+8); base XP of 10 per lesson (counted for up to 3), 10 per correct seatwork answer, and 5 per extra correct answer on a concept compared with its last grading (never negative); the account level from lifetime XP (250 for level 2, then 60 more per level, no cap); Lino's stage (Egg until the first finished session, Duckling, Young Duck at Level 5, Adult Duck at Level 10); streaks (same day unchanged, next day +1, a missed day back to 1; the shown streak is 0 once a whole day is missed, and the best streak is kept). `bybe/progress/awards.py`: `award_session` doubles the first finished session of each Manila day, finds each concept's last graded score, and updates the student's total XP, streak, best streak, and last study day; `progress_summary` for the account. New `xp_award` table (one row per finished session, with a snapshot of the XP breakdown, level and Lino's stage before and after, and the streak; kept if a session is deleted) and `user` fields `total_xp`, `streak`, `best_streak`, `last_study_day`. `finish_session` awards progress in the same commit as the grading results; failed grading awards nothing and finishing again never awards twice; finished sessions include a `progress` block, and `GET /api/me` (and the sign-up and sign-in replies) include the progress summary. All numbers are settings in `Config`. Migration `58871346b498` applied to `bybe_dev`, with its downgrade and re-upgrade tested; the project owner's account starts at 0 XP as an Egg (teaching session 1, finished before step 5.2, earns nothing retroactively). Verified: `pytest` passes (424 tests, 9 live-Gemini tests deselected; 55 new in `test_progress_rules.py` and `test_progress_awards.py`, using a test clock for days, doubling, streaks, a missed day, improvement, the three-lesson cap, a level-up, Young Duck, no double award, and failed grading); `pytest -m mysql` passes (8 tests, including progress saved with the results); `flask db current` reports `58871346b498 (head)`; `flask db check` reports no new upgrade operations.
- 2026-11-28 — Step 5.3a (Lino's memory per concept, the first part of step 5.3) implemented per DEC-029 (commit `2e5585b`). New `concept_progress` table (one row per student and concept: ladder step 0–4, next review day, last graded day, times graded, last score as correct out of judged answers, and open needs: the wrong ideas Lino believes plus the unsure ideas, missing points, and unexplained terms from the last lesson). `next_ladder_step` in `bybe/progress/rules.py`: a concept graded for the first time starts on the 1-day step; at least half right moves one step up (30 days at most); less than half moves one step down; a confirmed wrong idea goes back to 1 day; all answers "unsure" keep the step and come back the next day; an overdue concept moves like a due one; extra practice before a concept is due keeps its step and restarts its timer (from the focus-mode amendment, applied now because any concept can be taught at any time until the session builder exists). `bybe/progress/memory.py`: `remember_session` runs in `finish_session` after `award_session`, in the same commit; improvement XP now reads each concept's last score from this memory (`previous_correct`, which scanned earlier sessions, was removed). The ladder and pass share are settings (`REVIEW_LADDER_DAYS`, `REVIEW_PASS_SHARE`). Migration `2fff8e504a5a` applied to `bybe_dev`, with its downgrade and re-upgrade tested; teaching session 1, finished before this step, is not copied into the memory, so its concepts count as new at their next grading. Verified: `pytest` passes (443 tests, 9 live-Gemini tests deselected; 19 new in `test_progress_memory.py` for the ladder rule, memory saved at finish, moving up the next day, extra practice the same day, a believed wrong idea, failed grading, improvement XP, and ownership); `pytest -m mysql` passes (8 tests, the progress test now also checking the memory row); `flask db current` reports `2fff8e504a5a (head)`; `flask db check` reports no new upgrade operations. Step 5.3 stays unticked until 5.3b (the Active Pool, Library ticking, and the set-aside freeze) is done.
- 2026-11-28 — Step 5.3b (the Active Pool and Library ticking, completing step 5.3) implemented per DEC-029 and its library selection amendment (commit `559d367`). New `pool_module` table (one row per module in a student's pool; removing a module deletes the row and keeps the module in the Library), `concept.included` (ticked by default; existing concepts ticked by the migration), and `concept_progress.set_aside_on`. `bybe/progress/pool.py`: a learned concept is active while it is ticked and its module is in the pool; when it stops being active its day is recorded (an earlier day is kept) and its ladder step is kept; when it becomes active again (ticked, or its module returned) it is due today on the same step; unticking a never-taught concept just leaves it out. `remember_session` also records whether each graded concept is active, so teaching a set-aside concept by hand still counts and sets it aside from that day. Endpoints: `GET /api/pool` (modules with concept and ticked counts, and the limit), `POST /api/pool` (`{"module_id"}`; adding a module already in the pool changes nothing; `409 POOL_FULL` with a friendly message past `POOL_MAX_MODULES` = 3; other students' modules `404`), `DELETE /api/pool/<module_id>`, and `PATCH /api/modules/<id>/concepts/<concept_id>` (`{"included": true or false}`, `400` otherwise); module replies include `in_pool` and each concept's `included`. Migration `5e1d908475fc` applied to `bybe_dev`, with its downgrade and re-upgrade tested; the project owner's 14 concepts are ticked. Verified: `pytest` passes (467 tests, 9 live-Gemini tests deselected; 23 new in `test_pool.py` for the pool limit, ownership, sign-in, pausing and returning, the set-aside day, ticking and unticking in and out of the pool, and teaching an unticked concept); `pytest -m mysql` passes (8 tests); `flask db current` reports `5e1d908475fc (head)`; `flask db check` reports no new upgrade operations; `flask routes` lists the four new endpoints. Not yet tested: removing a deleted module from the pool by the database's cascade (SQLite in the tests does not enforce foreign keys, and there is no endpoint to delete a module yet). The Mastery Points freeze (30 days, then 1 MP per week) that uses the set-aside day comes with step 5.5; planning sessions from the pool comes with step 5.4.
- 2026-11-28 — Step 5.4a (the session builder) implemented per DEC-029 (commit `3db3b5c`). `bybe/progress/planner.py`: `plan_session` plans from the Active Pool's ticked concepts: reviews first (at most `PLAN_MAX_REVIEWS` = 2; a wrong idea Lino believes first, then the most overdue), then new concepts, up to `PLAN_MAX_LESSONS` = 3 lessons, with room left over going to more reviews; no new concepts while `PLAN_NO_NEW_WHEN_OVERDUE` = 8 or more reviews are overdue (past their day; due today is not overdue). Each lesson has the concept and module titles, the reason ("review" or "new"), the lesson type (`feynman`), and a line from Lino chosen from templates (no Gemini requests; the same all day). Situations: ready, catching up, all caught up (with the next review day), empty pool, nothing ticked. `POST /api/sessions/plan` previews the plan (saves nothing); `POST /api/sessions` builds it on the server and saves it with the session (`teaching_session.plan`, migration `2d80d03322f6`), so a refresh does not change it. A cap of `SESSION_MAX_LESSONS` = 6 lessons per session (`409 SESSION_FULL`). Seatwork: at most 6 questions per session, 1–3 per concept (`share_questions`: a concept with a wrong idea gets a second question first, then the bigger concepts by stored questions and notes length; for example 3 concepts get 2 each, 4 get 2, 2, 1, 1). In this first version, new concepts came in pool order.
- 2026-11-28 — Step 5.4b (the simpler Library and Active Pool, completing step 5.4) implemented per the DEC-029 amendment "simpler Library and Active Pool" (Accepted 2026-11-28; commit `2241061`), replacing the live ticking, Library teaching, and on/off focus mode planned before. Teaching only on concepts that are ticked and in the pool (`409 NOT_IN_POOL`; lessons already taught are still graded if the module is removed before finish, and the concept is then set aside); ticking only while a module is out of the pool (`409 MODULE_IN_POOL`); returning a module makes only the ticked learned concepts that came due while it was paused due today, others keeping their review days; new concepts take turns between the pool's modules, each in module order; "Choose what to teach": `POST /api/sessions` with `{"module_id", "concept_ids"}` (one pool module, 1–6 different ticked concepts, planned in module order with the reason "new", "review", or "practice" for a concept not yet due, which never moves up the ladder; `400 BAD_CHOICE` or `400 NOT_IN_POOL` otherwise); progressive disclosure: `GET /api/pool` gives each module's counts (needs fixing, due, new), and `GET /api/pool/<module_id>/concepts` lists its ticked concepts grouped as needs fixing, due (with days overdue), new, and practice, using the same status rule as the planner (`concept_status`). Verified for step 5.4: `pytest` passes (514 tests, 9 live-Gemini tests deselected; 47 new across steps 5.4a and 5.4b in `test_planner.py`, `test_seatwork.py`, and the rewritten `test_pool.py`, with a shared `put_in_pool` test helper); `pytest -m mysql` passes (8 tests); `flask db current` reports `2d80d03322f6 (head)`; `flask db check` reports no new upgrade operations; `flask routes` lists the plan and pool endpoints. Not yet done: the project owner's modules in `bybe_dev` are not in the Active Pool, so they must be added before teaching.
- 2026-11-29 — Step 5.5a (subject areas, Mastery Points, and ranks; the first part of step 5.5) implemented per DEC-029 (commit `3c1f289`). `bybe/importing/subject_areas.py`: the 12 areas (General Computing as the fallback), an offline keyword guess, and matching a name to the list. The CS/IT check suggests an area in the same Gemini request (an area not on the list, or the offline check, uses the keyword guess); the import preview shows `subject_area`; saving a module accepts it (`400` if not on the list); `PATCH /api/modules/<id>` changes it at any time. `bybe/progress/mastery.py`: Mastery Points worked out from Lino's memory and the day whenever shown (1, 2, 4, 6, 10 by ladder step; 0 never taught; an overdue concept −1 per overdue day; a set-aside concept frozen at what it had that day for 30 days, then −1 per week; never below 1); the rank from total MP (20 ranks from Kindergarten to Professor, all settings in `Config`): up at once, and down one tier only after `RANK_DOWN_DAYS` = 7 days in a row below it, with a warning (`drops_on`) first; checked when a session is finished (after Lino's memory is saved) and when the app is opened (`GET /api/me`, sign-in, sign-up). The account's progress gains `mastery` (points, rank and tier, next rank, warning); session results gain the rank before and after and `ranked_up`, saved on the XP award; the Choose what to teach list shows each concept's Mastery Points. Migration `72afeed769f0` (`study_module.subject_area`, `user.rank_index` and `rank_below_since`, and the rank fields on `xp_award`) applied to `bybe_dev`, with its downgrade and re-upgrade tested. Verified: `pytest` passes (566 tests, 9 live-Gemini tests deselected; 52 new in `test_mastery.py` and `test_subject_areas.py`); `pytest -m mysql` passes (8 tests); `flask db current` reports `72afeed769f0 (head)`; `flask db check` reports no new upgrade operations; `flask routes` lists `PATCH /api/modules/<id>`. On the running app, the project owner set the two modules' subject areas (Programming and Databases, as DEC-029 asks for the Databases module) and added a module to the Active Pool. Known limit: a student away for weeks starts the 7 days of warning on returning, since the rank is only checked when the app is used. Titles (step 5.5b) are not started, so step 5.5 stays unticked.
- 2026-11-29 — Step 5.5b (titles, completing step 5.5) implemented per DEC-029 (commit `f71cc31`). `bybe/progress/titles.py`: a subject area's Mastery Points are the MP of every concept in the student's modules of that area; titles use the rank thresholds without the tier (`TITLE_LEVELS`: Undergraduate 155, Master's 260, Doctorate 410, Professor 620), named "Undergraduate in Databases" ... "Professor of Databases"; a higher level upgrades the title. Titles are never lost: below its level a title gets a warning (`rusts_on`), becomes rusty after `TITLE_RUSTY_DAYS` = 7 days in a row below, and is polished as soon as the area's MP is back at its level; the hint asks to review the area's due concepts ("Review 16 Databases concepts to polish it!") or, when none are due, to return its modules to the Active Pool. The account's progress gains `titles`: `shown` (the top `TITLES_ON_PROFILE` = 3: highest level, then polished before rusty, then more MP, then the area studied most recently), `all`, and `next_title` (the area closest to a first title, for a student with none). Session results gain the title moments (new, upgraded, polished), saved on the XP award (`title_events`). Titles are checked with the rank, at finish and when the app is opened. New `title` table (one row per student and area: best level, day earned, warning and rusty days); migration `9ec9406ab243` applied to `bybe_dev`, with its downgrade and re-upgrade tested. Verified for step 5.5: `pytest` passes (589 tests, 9 live-Gemini tests deselected; 23 new in `test_titles.py`); `pytest -m mysql` passes (8 tests); `flask db current` reports `9ec9406ab243 (head)`; `flask db check` reports no new upgrade operations. Remaining in Phase 5: the test pass on progression boundaries, the non-punitive principles, and database transactions.
- 2026-11-29 — Phase 5 test pass (completing Phase 5; commit `5bfd406`). New `tests/test_progression_guarantees.py` (17 tests), grouped by DEC-029 item 1's principles: boundaries (sessions at 11:59 pm and midnight in Manila fall on different days: doubled again, streak +1, the concept due that day planned; the other edges were already tested next to their code); never blocking studying (a full session never stops the next one; a rank warning never blocks a session; every session of a day earns XP); earned things kept (a bad session the next day lowers no XP, best streak, rank, or Lino's stage; a title with no points left stays, rusty); mistakes as learning (a wrong idea brings the concept back tomorrow and still earns XP; a bad score never lowers the rank that day); honest grading (answers that cannot be judged score 0 out of 0, still earn teaching XP, and come back tomorrow); Gemini failures (the lesson is kept and finishing later earns full XP); a friendly next step (all seven refusal messages are real sentences without blaming words; the rank warning gives the day and the points); and transactions (a failure while saving Lino's memory or the rank and titles saves nothing, on SQLite and MySQL). Fix from the codebase review (project owner's choice A): `finish_session` locks the session's row (`SELECT ... FOR UPDATE`) until it commits, so a second finish sent at the same moment waits and returns the saved results; a MySQL test with two simultaneous finishes failed before the fix (graded twice, then a duplicate XP award) and passes after it (graded once; run four times). Verified: `pytest` passes (606 tests, 9 live-Gemini tests deselected); `pytest -m mysql` passes (10 tests); `flask db current` reports `9ec9406ab243 (head)`; `flask db check` reports no new upgrade operations; `pip check` reports no broken requirements. Completion criteria checked: students only see their own modules, sessions, and progress (ownership tests); finishing updates XP, the streak, Lino's growth, the review schedule, Mastery Points, the rank, and titles in one transaction (Mastery Points are worked out from the saved schedule); the session builder plans from the Active Pool, mixing due reviews with new concepts; progression follows DEC-029 and the non-punitive principles.

---

## PHASE 6 — Remaining Learning Modes

**Order:** built after Phase 7 (DEC-030, Accepted 2026-11-28). The lesson types are set by DEC-027 and DEC-031 (Accepted 2026-11-29); how they are chosen, their designs, and the build plan by DEC-042 (Accepted 2026-12-02): Teach Lino's back-and-forth is the core of every concept, and when it ends Lino offers at most one follow-up chosen by code from his state. Each type follows its Figma frames. Build order (DEC-042 amendment, 2026-12-02): 6.5, then 6.1, 6.2, 6.3, and 6.4, whatever the demo date (2026-12-05); a type not built yet is simply not offered.

**Goal:** Complete Bybe's five lesson types.

### Tasks

- [x] Teach Lino's back-and-forth (DEC-031): built in Phase 7 (steps 7.6, 7.8c, 7.9f; DEC-033, DEC-035, DEC-038, DEC-040).
- [x] 6.1 Choosing the follow-up from Lino's state (DEC-042 item 2: a wrong idea stays in Teach Lino; an unexplained word gives Jargon Buster; a topic only mentioned or a hard-to-follow explanation gives Analogy Craft; "Lino gets it" gives Lino Tries It), offered in the chat and never forced; and Jargon Buster (one term, the Figma card and "What Lino understood").
- [x] 6.2 Knowledge Check (DEC-031 item 3): one optional question before seatwork about a chosen concept, Lino answering only from what was taught, a reply to fix it; and the seatwork progress screen.
- [x] 6.3 Analogy Craft: the Figma ticket, the matching parts, a clarification only when needed.
- [x] 6.6 Detours inside the Teach Lino chat (DEC-043, Accepted 2026-12-02), built before 6.4: after every message Lino's state chooses the next step (a wrong idea stays in the chat; an unexplained term of the concept gives Jargon Buster; wanting clarification gives Analogy Craft; confident gives Lino Tries It); Lino leads into the detour without asking, with "Skip this"; one chat with detour markers and "Back to teaching"; at most 3 detours per concept per session, one Analogy Craft, never the same word twice, and never a detour just to fill a limit; no offer on "Next concept" or "Finish session"; Lino's wording of topic nudges (DEC-040 item 3 amendment). Completes 6.1 and 6.3.
- [x] 6.4 Lino Tries It (as a detour, DEC-043): Lino's first attempt as a table, code, or a Mermaid.js flowchart, selecting the mistake, a hint, "Lino tries again", and "Replay example".
- [x] 6.5 The "+10 XP" moment when a concept's lesson ends, and "+MP" per concept on the Report Card (DEC-042 item 6).
- [x] Type-specific validation and tests for each step, and the migrations for the Knowledge Check (`c52e8f1a7b34`) and Lino Tries It (`580c198fb3ee`).

### Completion Criteria

All five lesson types are reachable as Lino's state calls for them, follow their Figma designs, and use the shared evaluation and progression systems while keeping their distinct teaching interactions.

**Status:** Completed — verified 2026-12-02.

### Progress Notes

- **2026-12-02 — `UPDATE`: Phase 6 complete.** Committed: 6.1 Jargon Buster (`3401512`), 6.2 Knowledge Check and the seatwork progress screen (`76fe509`), 6.3 Analogy Craft (`dfb853d`), 6.6 detours inside the Teach Lino chat (`72dd889`, DEC-043, which reworked 6.1 and 6.3 into detours), and 6.4 Lino Tries It with the owner's follow-up fixes and the dev options (this commit). Verified 2026-12-02 (`pytest` 956 passed, 9 deselected; `tsc --noEmit` with no errors; `flask db current` at `580c198fb3ee (head)`, `flask db check` with no new operations; browser checks with headless Edge against throwaway servers with fake Gemini answers for each step, and live Gemini checks on Flash-Lite). All five lesson types are reachable as Lino's state calls for them, inside one chat: Teach Lino; Jargon Buster, Analogy Craft, and Lino Tries It as detours (after any message, at most 3 per concept per session); Knowledge Check before seatwork. Live findings recorded in DEC-042 and DEC-043: Flash-Lite's Lino Tries It attempts needed a self-check instruction and a code check (a fix must change the mistaken part), tables are the weakest format, and the format rules were broadened after the owner's IT & Society module never got a try (0 of 6, then 6 of 6). Dev options (`/devoptions`, debug mode only) start any detour on demand for testing. Not done in Phase 6: `PROJECT_CONTEXT.md` §4 (lesson types) still describes the older design and needs updating with the owner's approval.
- **2026-12-02 — `UPDATE`.** Step 6.5 committed in `500e2aa`: the "+10 XP" moment when a concept's lesson ends (once per concept per session, only for the lessons that earn teaching XP) and "+MP" per concept on the Report Card (`mastery_points` saved in the results when a session is finished). Also in `500e2aa` and `406bfe4`, the project owner's polish requests: the Report Card's notes as cards with dots, the Figma level-up, rank-up, and streak milestones, Home's stat pills, the Profile's streak week, subject colours, and the owner's fonts (kept out of the repository; see `bybe/static/fonts/README.md`). Verified 2026-12-02 (`pytest` 830 passed, 9 deselected; `tsc --noEmit` with no errors; `flask db current` at `b41c7e2d9a10 (head)`, `flask db check` with no new operations; browser checks with headless Edge against throwaway servers when the step was built).

---

## PHASE 7 — Frontend and Lino Integration

**Order:** built right after Phase 5, before Phase 6 (DEC-030, Accepted 2026-11-28). The build plan is DEC-033 (Accepted 2026-11-30):
- separate Flask pages with TypeScript;
- two passes with a checkpoint;
- Teach Lino replies brought forward from Phase 6 (step 7.6);
- placeholder SVG Lino art until Jacob's illustrations are ready;
- Claude Code builds each step and the project owner reviews it.

The demo is on 2026-12-05; the date does not cut what this phase delivers.

**Goal:** Provide a usable browser interface for Bybe's backend.

### Steps (DEC-033)

**Pass 1:**
- [x] 7.1 Setup: `package.json`, `tsconfig.json`, build scripts; a pages blueprint, base template, and static files; sign-in redirects for pages; `api.ts`, `types.ts`; CSS colour and font variables; page-route tests.
- [x] 7.2 Sign up and Log in, with their errors.
- [x] 7.3 App frame (sidebar with the Active Pool) and Home.
- [x] 7.4 Library: list, Import (with the error screens), module details, ticking concepts, subject area, adding to and removing from the Active Pool.
- [x] 7.5 Teach: the session plan and Choose what to teach.
- [x] 7.6 Backend: Teach Lino replies:
  - Lino hears the earlier messages on the same concept;
  - a reply minimum;
  - the session cap counts concepts, with a per-concept message cap;
  - a conversation earns teaching XP once.
- [x] 7.7 The teaching chat, with "Lino is taking a nap" and the refusal messages.
- [x] 7.8 Seatwork, the answer reveal, the Report Card, and the level-up, rank-up, and streak moments.
- [x] 7.8b Imports keep only concepts that explain something (DEC-034): a clearer splitting prompt, a per-concept check that moves non-explaining parts to the skipped parts, a friendly message when nothing teachable is left, and "Leave this out" on the import review screen; tests and a live check on 2 or 3 real handouts.
- [x] 7.8c Teach Lino feels natural (DEC-035): a 5-word first explanation, up to 4 messages per concept with Lino ending the conversation when he gets it (amendment, 2026-11-30), Lino's rewritten listening prompt, incomplete never counted as wrong (listening and grading), the topic guide in three states, and 3 to 6 core-idea key terms at import; tests and live checks.
- [x] 7.9 Profile.

**Checkpoint:** the core loop works in the browser. **Reached 2026-11-30** (see the progress note below).

**Pass 2:**
Demo refinement (DEC-036 and DEC-037, Accepted 2026-11-30), before 7.10:
- [x] 7.9b Fair corrections: a wrong idea the student corrects later in the conversation is no longer believed (listening reports corrections; code checks them).
- [x] 7.9c Module-started sessions: module cards on the Teach page ("Studying Now") with Start or Continue and "Choose concepts…"; Lino plans within the chosen module; the pool-wide session removed; "Next up" on the most urgent card and on Home; catch-up counted per module; "N of M introduced" progress.
- [x] 7.9d A tidier teaching screen: counters only when needed, a smaller topic legend.
- [x] 7.9f Misconception handling (DEC-038, Accepted 2026-12-01): Lino questions a wrong idea instead of playing along, checks the notes once if it is not corrected, and the results list everything Lino got mixed up.
- [x] 7.9e Live evaluation (scratch scripts only): Teach Lino conversations, grading cases, splitting of the saved modules, and Gemini request counts; plus the misconception evaluation of DEC-038 (Flash-Lite vs Flash); prompt changes only on its findings.
- [x] 7.9g Fair seatwork (DEC-039, Accepted 2026-12-02): grading by meaning against the whole notes, the whole session's teaching as evidence, questions about what was taught first with at most one stretch question, and topics counted in any words.
- [x] 7.9h Lino guides toward the topics (DEC-040, Accepted 2026-12-02): opening questions written by Gemini when a session starts (from the title, module, and topics; for a review, only what the student taught Lino), the fixed lines as fallback, and topic nudges in the conversation.
- [x] 7.9i Readable notes (DEC-041, Accepted 2026-12-02): each PDF line's look kept at extraction, a reading version per concept (headings, paragraphs, lists, code; the same words, checked by code), the `concept.reading` column (migration), and the notes as a study sheet in the concept pop-up (text-guessing for older modules).
- [x] 7.10 Figma styling; Lino's SVG moods and simple reactions; "Name the egg". (No phone layout for now: DEC-033 amendment, 2026-11-30.) Done 2026-12-01 for the demo screens (DEC-037 item 8), as 7.10 and 7.10b; Lino's SVG moods and reactions beyond the chat, and "Name the egg", were not built (optional under DEC-037).
- [x] 7.9j Bite-sized sessions (DEC-044, Accepted 2026-12-03): one concept per session (detours inside it as needed), the session bar as Lino's understanding (from the topic guide, full when he gets it), Teach and Home cards that lead with the concept and its module, and Lino's last question highlighted (the recap grey). XP rules unchanged.
- [ ] 7.11 Browser checklist, basic accessibility (keyboard, focus, contrast), then `UPDATE`; a tested sample module and a backup demo recording (DEC-037).
- [ ] Stretch goal (DEC-037): Knowledge Check, only if the steps above are done and stable by about 2026-12-03.

### Tasks

- [ ] Build desktop HTML/CSS/TypeScript interfaces (TypeScript compiled to JavaScript with `tsc`, no framework; DEC-032, Accepted 2026-11-30). No phone layout for now; pages only wrap so narrow windows don't scroll sideways (DEC-033 amendment, 2026-11-30).
- [x] Implement study-module management screens (step 7.4).
- [x] Implement teaching-session screens (steps 7.5, 7.7, 7.8c; the concept's title is shown at the top, with the topic guide under it). Requirement (project owner, 2026-11-26): during a session, the title of the concept currently being taught is shown at the top of the teaching screen, as a simple visible guide to what is being taught; it changes when the session moves to another concept. Lesson data includes `concept_title` for this (step 4.6). Guidance beyond the title (for example, key terms behind an optional "need a hint?" button) is to be decided with the Phase 5 and Phase 7 designs; the seatwork questions are never shown while teaching.
- [x] Display feedback, progression, and review information (steps 7.8 and 7.9).
- [ ] Integrate Jacob's approved Lino illustrations and SVG animations.
- [ ] Connect mascot animation states to application events.
- [ ] Test core interactions and accessibility.

**Note:** Minimal frontend screens may be built during earlier phases to test functionality. This phase focuses on the integrated interface.

### Completion Criteria

A student can complete the core learning workflow through the browser.

**Status:** In Progress — Pass 1 and the checkpoint are complete (verified 2026-11-30); the demo refinement steps 7.9b–7.9f and step 7.10 are complete (verified 2026-12-01); steps 7.9g–7.9i are complete (verified 2026-12-02); step 7.9j is complete (verified 2026-12-03); step 7.11 remains (Knowledge Check moved to Phase 6 step 6.2 by DEC-042).

### Progress Notes

- **2026-12-03 — the copy check ignores the concept's names (DEC-028 amendment, Accepted 2026-12-03).** The project owner's own one-line definition ("a data structure is a way to represent, manipulate, and store data") was rejected as copied at exactly 0.40, because the matching phrases all came from the concept's name. Phrases that include the concept's title or a key term are no longer counted. Verified: `pytest` 969 passed (9 deselected); on the owner's real concept the sentence scores 0.14, and a sentence pasted from the notes still scores 1.00.
- **2026-12-03 — `UPDATE` after step 7.9j (bite-sized sessions, DEC-044).** One concept per session (`PLAN_MAX_LESSONS = 1`), the session bar as Lino's understanding (from the topic guide; full and green when he gets it), Teach and Home cards led by the concept and its module, Lino's last question highlighted with the recap grey, and the Knowledge Check without tabs for one concept; XP rules unchanged. Verified on `main` with these changes: `pytest` 963 passed (9 deselected); `tsc --noEmit` with no errors; `flask db current` at `580c198fb3ee (head)` (no migration). Browser check with headless Edge against a throwaway server with fake Gemini answers (all passed): the cards, the one-concept choice, a one-lesson plan, the bar at 0 → 25 → 50 → 100% and green, the grey recap, and the Knowledge Check without tabs. Not yet done: step 7.11.
- **2026-11-30 — `UPDATE: Phase 7 checkpoint`.** Steps 7.1–7.9, 7.8b, and 7.8c are committed (`a55c433`, `68fb89b`, `04d7d8d`, `33e9a10` smoother page changes, `d858d72`, `c4e53cb`, `eb816a0`, `26a5f68`, `cc2aa67`, `718809c`, `3cf6154`, `72542c3`). Verified on `main` at `e43da59`: `pytest` 738 passed (9 deselected); `tsc --noEmit` with no errors. Browser checks with headless Edge against throwaway servers using fake Gemini answers: each step was checked when it was built; on 2026-11-30 the teaching chat and topic guide (15 of 15), "Lino gets it" (25 of 25), and the results flow were checked again. The results flow passed 6 of 8 checks: one failure came from the test server's sample student, set up as a returning student so Lino had already hatched (hatching on a first session is covered by passing route tests), and the other was a phone-width check that no longer applies (DEC-033 amendment). Live Gemini checks of imports (7.8b) and of listening and grading (7.8c) were run on 2026-11-30 when those steps were built. Not yet done: the written browser checklist and accessibility checks (7.11).
- **2026-12-01 — `UPDATE` after the demo refinement steps 7.9b–7.9f.** Committed: 7.9b fair corrections (`6a849c5`), 7.9c module-started sessions (`11d639a`), 7.9f misconception handling (`fdcf7a7`), the 7.9e findings (`329cc3e`), and 7.9d the tidier teaching screen (`c861390`). Verified on `main` at `c861390`: `pytest` 776 passed (9 deselected); `tsc --noEmit` with no errors. Browser checks with headless Edge against throwaway servers using fake Gemini answers: the module cards, Start, Continue, Next up, the grouped plan, and the empty state (19 of 19, 7.9c); "Lino got mixed up" on the Report Card (2 of 2, 7.9f); the counters, the smaller legend, and "Lino gets it" again (30 of 30, 7.9d). Live Gemini checks: corrections and a reply that does not correct (7.9b); Lino questioning a mistake and checking the notes (7.9f). The 7.9e evaluation (scratch scripts, nothing saved): on 16 sample explanations Flash-Lite caught 9 of 9 mistakes and flagged 0 of 6 fair answers, at about 1.6 s per listening request; Flash (gemini-3.6-flash) timed out on 14 of 17 listening attempts at the 20-second limit; after the honesty-rule prompt change, Lino's replies using facts from the notes dropped from about 5 of 16 to about 2 of 15; today's splitting prompt on four of the saved modules skipped the non-teaching parts, with minor issues (a few very small concepts, one repeated topic, some example-like key terms, one concept without key terms), and module 6 could not be split while Gemini was busy and out of quota. Free-tier limits seen: gemini-3.6-flash 20 requests a day, gemini-3.5-flash-lite 15 requests a minute. Still open: the project owner's choice of listening model and backup models (DEC-038 item 4), and whether to make the splitting fixes before the demo.
- **2026-12-02 — `UPDATE`: the Log in / Sign up switch (step 7.10b polish, the project owner's request).** The colours now fade instead of wiping, and the other page opens at once: a small script in its `<head>` puts its first frame in a "switching" look (the page just left's colours, the art panel on that page's side, no form), then `account_switch.ts` plays the switch (the panel glides across, the old colours fade away, the form fades in); the "switching" look lifts itself after 2 seconds if the page script never runs. Verified on `main` with these changes: `pytest` 956 passed (9 deselected); `tsc --noEmit` with no errors; a headless Edge check recording every frame of the new page in both directions (its first frame matches the page just left: panel at the same position, old colours at full opacity, form hidden; then a smooth move to its own layout).
- **2026-12-02 — `UPDATE` after steps 7.9g–7.9i.** Committed: 7.9g fair seatwork (`182abfd`), 7.9h Lino guides toward the topics (`54b11f4`), 7.9i readable notes (`4b39bc5`, then `2ab4c9a` for the study sheet in the concept pop-up, DEC-041 amendment), and the owner's polish requests (`93ffa63`, `f54f51d`, `0800820`, `916c358`, `e838bd8`: the duck's own name everywhere, Lino's memory on Home, the Home fade on the first visit only, server-picked greetings). Verified on `main` at `406bfe4`: `pytest` 830 passed (9 deselected); `tsc --noEmit` with no errors; `flask db current` reports `b41c7e2d9a10 (head)` (the `concept.reading` migration) and `flask db check` no new operations. Browser checks with headless Edge against throwaway servers were run when each step was built; this UPDATE re-ran the tests and checks above, not the browser checks. Not yet done: step 7.11.
- **2026-12-01 — `UPDATE` after steps 7.10 and 7.10b (styling the demo screens).** Committed: `caf6b31` (the seatwork reveal's Figma answer cards, the centred Teach hero, Home's compact Next up, the Library's Figma details, and a fix that keeps the page column centred on wide windows), `d8eae81` (the Report Card matched to the Figma frame "SESSION - REAL TEST RESULTS", with Figma's lettering, ticket strip, and star assets, the Figma fonts, and time spent as MM:SS), and `dbdb1c4` (the Report Card at one fixed size with a skippable entrance played once per session, turning rays and a vignette, punched-out notches, Lino's notes, Lino's written Report Card lines, the Import and Module details Figma touches, three Teach cards side by side, one button style, and the animated Log in / Sign up switch). Verified on `main` at `dbdb1c4`: `pytest` 779 passed (9 deselected); `tsc --noEmit` with no errors. Browser checks with headless Edge against throwaway servers using fake Gemini answers: screenshots of each screen next to its Figma frame; the Report Card's entrance (17 of 17: the ticket pop-up, the empty strip before the first ticket, the ticket shape, Lino's notes, the final state, skipping, a refresh, the fit on a 933-pixel-tall window, no sideways scrolling, and the same size for two sessions); the Log in / Sign up switch in both directions (screenshots partway through). Not checked visually: the stars stamping in (the test grader scores 0 of 3). The browser's own cross-page transitions ("smoother page changes") did not run on the project owner's Edge, so the Log in / Sign up switch is script-driven. Not recorded as decisions yet (the project owner's directions while polishing): Lino's written Report Card lines in place of Gemini's summary, Lino's notes on the Report Card, and the Report Card's Figma items replaced with real data. Remaining in Phase 7: step 7.11 and the Knowledge Check stretch goal.

---

## PHASE 8 — Marketplace and Supporting Features

**Goal:** Implement remaining research-scope functionality.

### Tasks

Added by DEC-029 (Accepted 2026-11-28): in-game currency and the wallet (moved from Phase 5), and Streak Freeze items.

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
- The Active Pool and the session builder depend on Lino's memory per concept (the review ladder, DEC-029).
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

**Current priority:** Phase 7 step 7.11 (the browser checklist, accessibility checks, a tested sample module, and a backup demo recording) before the demo on 2026-12-05, which runs on the project owner's laptop (DEC-037). Phases 1–6 are complete: Phase 6 (all five lesson types, DEC-042 and DEC-043) was verified on 2026-12-02. With Lino choosing detours from his state, the sample module should reliably show each one (a term worth a Jargon Buster, a topic easy to half-explain, and a code or process concept for Lino Tries It); the dev options (`/devoptions`) can start any of them on cue.

Phases 0, 1, 2, 3, and 4 are complete. Phase 4 delivered the first learning-by-teaching session: free checks, Lino listening, seatwork questions, grading, and the session endpoints (DEC-026, DEC-028). Phase 3 delivered the CS/IT domain check, grounded concept segmentation with its fallbacks, the `Concept` table, the analyse endpoint, and saving with concepts (DEC-021 to DEC-024). Phase 2 delivered local PDF and pasted-text extraction with validation and a preview endpoint (DEC-018, DEC-020). Phase 1 delivered the application structure (DEC-012), environment-based configuration (DEC-013), MySQL connection (DEC-014), migrations (DEC-015), test-database strategy (DEC-016), and the `StudyModule` model with its create/retrieve/list API (DEC-017).

Do not begin complex AI functionality before the backend foundation has been tested.