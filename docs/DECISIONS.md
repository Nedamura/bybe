# Bybe — Architecture and Decision Register

**Project:** Bybe  
**Primary reference:** Bybe Research Paper, Draft v0.7  
**Status:** Living development document

## 1. Purpose

This document tracks Bybe's architectural requirements, development decisions, proposed revisions, and unresolved questions.

AI coding agents must not treat proposed features as approved requirements.

### Decision statuses

- **Research requirement:** Explicitly defined in the research paper.
- **Working decision:** A direction selected for current development, subject to consistency with approved specifications.
- **Proposed:** Discussed but not formally approved.
- **Unresolved:** Requires clarification before implementation.

---

## 2. Established Requirements

### DEC-001 — Technology Stack
**Status:** Research requirement

- Backend: Python and Flask
- Database: MySQL
- ORM: Flask-SQLAlchemy
- AI: Google Gemini
- Frontend: HTML, CSS, JavaScript
- PDF extraction: pymupdf
- Flowcharts: Mermaid.js

Do not replace these technologies without explicit approval.

### DEC-002 — Learning Modes
**Status:** Research requirement

Bybe supports five learning modes:

1. Feynman Essay
2. Socratic Back-and-Forth
3. Lino's Mind Trace
4. Analogy Craft
5. Jargon Flashcards

### DEC-003 — PDF Import Restrictions
**Status:** Research requirement

The original paper specifies:

- Maximum file size: 5 MB
- Maximum pages: 100
- Extracted text: 100–10,000 words
- English-language PDFs

### DEC-004 - PDF Parsing

**Status:** Research requirement

The user uploaded pdf goes through a parser file in this project that turns the PDF into a structured JSON file. An AI (Gemini) then checks if the context of the whole PDF (turned to json for efficiency) is within the bounds or relevant to CS or IT. If Gemini is not available it goes through a local heuristic evaluator by comparing segments to a large dictionary of words and jargon related to CS or IT. Modules who pass this are deemed approved and rejected otherwise.

Approved modules are then run through the AI again to be segmented into topics within the PDF.

The final converted User-uploaded PDF to Bybe Module is then shown to the user for confirmation, and is able to be edited (editable content, title, etc.), the final Bybe Module includes the title of the module, overview / description of the module, concept count, and the actual concepts found within the module.

### DEC-004 — Submission Validation
**Status:** Research requirement

Tier 1 uses deterministic local validation:

- Minimum explanation length
- Profanity filtering
- Segment-based copy-paste similarity detection

For Feynman Essay, the minimum is 25 words.

Tier 2 uses an AI (Gemini) to check whether the explanation or answer of the user correctly answers the current question.

### DEC-005 — AI Evaluation and Fallback
**Status:** Research requirement

Google Gemini performs semantic evaluation and generates feedback.

When the AI service is unavailable, Bybe uses a local heuristic evaluator.

### DEC-006 — Active Pool
**Status:** Research requirement

The Active Pool consists of a concept cap of 15.

A module must be successfully taught at least once before entering the Active Pool.

### DEC-007 — Non-Punitive Progression
**Status:** Research requirement

Bybe includes XP, currency, streaks, pet evolution, spaced repetition, and a daily soft-capped XP bonus.

Students must never be prevented from continuing to study simply because their daily bonus has ended.

---

## 3. Working Development Decisions

### DEC-008 — Incremental Implementation
**Status:** Working decision

Build the application in small, testable milestones.

Begin with Flask, database persistence, study-material import, and Feynman Essay before expanding to other learning modes.

### DEC-009 — Shared AI Development Instructions
**Status:** Working decision

- `AGENTS.md` provides shared instructions for coding agents.
- `CLAUDE.md` imports `AGENTS.md`.
- `docs/PROJECT_CONTEXT.md` describes the application.
- `docs/DECISIONS.md` records decisions and unresolved changes.
- `docs/ROADMAP.md` tracks implementation progress.

Git is the version-control system, and GitHub hosts the remote repository.

### DEC-010 — Mascot Animation
**Status:** Working design direction

Use SVG for Lino's initial animations.

Rive remains under consideration and is not an approved replacement.

---

## 4. Proposed Architectural Changes

### PROP-001 — Increase PDF Word Limit
**Status:** Proposed

Increase the maximum extracted text limit from 8,000 to 10,000 words.

**Pending:** Explicit approval and corresponding research-paper revision.

Do not change validation thresholds until this decision is finalized.


## 5. Unresolved Decisions

The following require confirmation:

- Final PDF word limit: 8,000 or 10,000.
- Whether `StudyTopic` will be introduced.
- Final Active Pool capacity and scheduling unit.
- Whether student Tier 2 will be revised to lesson-specific relevance.
- Whether the research paper needs updating to reflect revised team assignments.
- Any conflicting progression thresholds or reward calculations identified in the paper.

---

## 6. Instructions for Coding Agents

Before implementing a feature:

1. Check its status in this document.
2. Do not implement proposed features as established requirements.
3. Report contradictions between documents.
4. Request a decision before making substantial architectural changes.
5. Update this register only after a decision has been explicitly confirmed.

A proposal appearing in this file does not constitute approval.