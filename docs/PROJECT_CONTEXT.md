# Bybe — Project Context

**Project:** Bybe: A Gamified Web-Based Teachable Agent Application and Conceptual Retention in Computer Science and Information Technology Education

**Reference material:** Bybe Research Paper, Draft v0.7, October 2026 (not binding; see DEC-019)

**Project stage:** Initial development

## 1. Project Overview

Bybe is a gamified, web-based learning-by-teaching application designed for undergraduate Computer Science (CS) and Information Technology (IT) students.

Rather than simply receiving answers from an AI, students take the role of teachers and explain computing concepts to an AI teachable agent named **Lino the Duck**.

Lino acts as a novice learner who responds to student explanations, asks questions, and provides feedback. The application encourages active recall, conceptual understanding, and repeated practice.

## 2. Problem Being Addressed

Bybe aims to address three educational challenges:

1. **Passive learning and the illusion of competence:** Students may recognize familiar material without being able to explain or apply it independently.
2. **Overreliance on generative AI:** Students may use AI to obtain solutions without developing their own understanding.
3. **Conceptual forgetting and study fatigue:** Students need repeated practice without punitive restrictions that discourage learning.

## 3. Target Users

- Primary: Undergraduate BSCS and BSIT students.
- Secondary: Student peer tutors, teaching assistants, and contributors who create educational study materials.

The application's educational scope is limited to Computer Science and Information Technology.

## 4. Core Learning Experience

Students provide study material, teach its concepts to Lino, receive feedback, and earn progression rewards.

The research paper specifies five learning modes:

### Feynman Essay
Students explain a concept using clear, simple language. The system evaluates completeness, simplicity, and conceptual accuracy.

### Socratic Back-and-Forth
Lino participates in a multi-turn dialogue and asks probing questions that encourage deeper understanding.

### Lino's Mind Trace
Students inspect a visual representation of Lino's reasoning steps and identify or correct logical mistakes.

### Analogy Craft
Students explain computing concepts through real-world analogies and demonstrate whether the comparisons are accurate.

### Jargon Flashcards
Students translate complex technical terminology into understandable explanations.

**Initial implementation priority:** Feynman Essay. The other modes will be developed incrementally.

## 5. Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, Flask |
| Database | MySQL, Flask-SQLAlchemy |
| AI evaluation | Google Gemini |
| Frontend | HTML, CSS, JavaScript |
| PDF text extraction | pymupdf |
| Reasoning visualizations | Mermaid.js |
| Mascot | Lino the Duck |
| Initial mascot animation | SVG |

The SVG animation direction is a project design decision; it is not a detailed implementation requirement from Research Paper v0.7.

## 6. Study Material Import

Students can create private study modules by pasting text or uploading supported PDFs.

Current PDF processing direction (see DEC-003 and DEC-018 in `DECISIONS.md` for where it differs from the research paper):

- Text-based, English-language PDFs only.
- Maximum file size: 5 MB.
- Maximum page count: 100.
- Extracted text: 100–10,000 words.
- Validate file signatures and reject corrupted or encrypted files.
- Extract text locally.
- Reject study material outside the CS/IT domain.
- Store accepted material as a `StudyModule`.

- IMPORTANT -> CS/IT Relevance is determined by sending the parsed pdf (turned into properly structured .json file) through an AI (Gemini).

URL importing and interpretation of embedded images are outside the defined scope.

## 7. Student Submission and AI Evaluation

The research paper defines the following processing pipeline:

1. Receive and sanitize the student's explanation.
2. Run local Tier-1 validation, including minimum length, profanity filtering, and anti-copy similarity checks.
3. Perform Tier-2 which checks user answer relevance to the specific lesson question and if it answered it.
4. Evaluate an accepted explanation through Google Gemini.
5. Keep asking questions tailored to get more explanations or context from user via socrathic method (until we reach a cap for the session end).
6. Vary the lesson type while maintaining consistency on what is currently being taught. 
7. Return structured accuracy feedback and Lino's dialogue.
8. Apply progression and reward rules.

The backend must provide a local heuristic fallback for supported AI operations when Gemini is unavailable.

## 8. Gamification and Progression

The research paper specifies:

- XP and in-game currency.
- Lino's evolution through Egg, Hatchling, and Adult Duck stages.
- Daily streak tracking.
- A daily soft-capped XP bonus.
- An Active Pool for spaced repetition.
- A first-teach requirement before placing a module in the Active Pool.

The Active pool is capped by concept, around 15 concepts is the max. (e.g The user selects a module to add to the pool, that module contains 7 concepts, the pool then becomes 7/15)

## 9. Additional Research Scope

The broader research scope includes:

- User authentication and profiles.
- Pet customization and evolution.
- A Marketplace for in-game items and community-curated study modules.
- Contributor publishing and moderation.
- Functional testing, performance evaluation, and usability testing.

These features are part of the research scope but do not all need to be implemented in the first development milestone.

## 10. Technical Boundaries

Bybe is an English-language, browser-based application.

It evaluates natural-language explanations, conceptual descriptions, and pseudocode.

It does not execute student-submitted code, compile programs, or provide live peer-to-peer video interactions.

## 11. Development Principles

- Prioritize working core functionality before visual polish.
- Build incrementally, starting with a minimal Flask backend.
- Separate responsibilities between validation, evaluation, persistence, and progression.
- Follow the documented object-oriented architecture.
- Test components independently where possible.
- Never assume a proposed feature is approved.
- Consult `DECISIONS.md` before implementing architectural changes.
- Consult `ROADMAP.md` to determine the next development milestone.

## 12. Source and Approval Notes

This document describes Bybe as the project owner currently intends it. It began as a summary of the research paper together with explicitly identified project technology decisions.

The research paper (Draft v0.7) was written before development began and is reference material, not a binding specification (DEC-019). Development decisions are made on their merits by the project owner, and where they differ from the paper, the difference is recorded under "Paper Revisions Needed" in `DECISIONS.md`. Such differences do not block implementation. The paper will be revised after the application is built to match the decisions actually made.