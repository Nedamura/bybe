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

**Implementation status:** Not Started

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
