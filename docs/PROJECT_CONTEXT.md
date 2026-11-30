# Bybe — Project Context

**Project:** Bybe: A Gamified Web-Based Teachable Agent Application and Conceptual Retention in Computer Science and Information Technology Education

**Reference material:** Bybe Research Paper, Draft v0.7, October 2026 (not binding; see DEC-019)

**Project stage:** Backend core complete (Phases 0–5, 2026-11-29); building the frontend (Phase 7). Progress: `docs/ROADMAP.md`.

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

Bybe has five lesson types (DEC-002, DEC-027, DEC-031, Accepted 2026-11-29). They refine the research paper's five modes; the differences are listed under "Paper Revisions Needed" in `DECISIONS.md`. Lino's needs decide which type comes next, and no type or follow-up step is mandatory.

### Teach Lino
The Feynman Essay and Socratic Back-and-Forth merged into one conversation. On a new concept, the student always speaks first: Lino asks "What is *concept*?" and the student explains it in their own words, at any length. Then the student and Lino go back and forth. Each turn, Lino asks one curious question about a wrong idea, a missing point, or an unexplained word. The conversation ends early when Lino has nothing left to ask, or at a turn cap. Any needs left over are handled by the type that fits them, later in the session or at the next review, and the student is never forced to stay on a concept.

### Knowledge Check
New, not in the paper. Once per session, just before seatwork, the student asks Lino one question about a concept they choose from the session. Lino answers only from what the student taught him. If his answer shows a gap, the student can "Fix it" with one more Teach Lino turn. It is optional and not graded.

### Lino's Mind Trace (or "Lino Tries It")
Lino applies what he was taught to something concrete (a flowchart, a short code trace, or a worked example), and the student finds and fixes where he went wrong. Offered only for concepts that suit it.

### Analogy Craft
The student explains a concept through a real-world analogy. Lino asks for a clarification only when part of it is vague or could plant a wrong idea. The analogy itself is not graded; Lino's seatwork shows how well it worked.

### Jargon Buster
Renamed from Jargon Flashcards. Lino holds up a term he didn't understand, and the student explains it in a sentence or two. It is a teaching activity, not recall from a card.

**Built so far:** Teach Lino's first step (Phase 4: one explanation, Lino's reaction, explain again). The back-and-forth and the other types come in Phase 6, after the frontend (DEC-030). Its build order is Teach Lino's back-and-forth, Knowledge Check, Jargon Buster, Analogy Craft, then Lino's Mind Trace. Open details (the turn cap, the opener's minimum, names) are settled in `PROPOSE: Phase 6`.

## 5. Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, Flask |
| Database | MySQL, Flask-SQLAlchemy |
| AI evaluation | Google Gemini |
| Frontend | HTML, CSS, TypeScript (compiled to JavaScript with `tsc`, no framework; DEC-032) |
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

A session follows **teach → seatwork → grade** (DEC-026, DEC-028). Built so far, with Teach Lino's first step (the Feynman Essay as built in Phase 4):

1. **Free checks first** (no AI): the explanation must be 25–600 words, in English, without rude words, and not copied from the notes.
2. **Lino listens** (Gemini): he replies in 1–3 short, curious sentences about what the student said, ending with at most one question about a wrong idea, a missing point, or an unexplained word. He never teaches, corrects, or hints at the answer. What he still needs (wrong ideas, unsure ideas, missing points, unexplained terms) is saved with the lesson. The student can explain again or move on.
3. **Seatwork** at the end of the session: Lino answers up to 6 questions from the notes using only what the student taught him.
4. **Grading** (Gemini, checked by code): each answer is correct, wrong (only when the same mistake was confirmed while listening), not taught, or unsure (not counted). Lino's score is counted by code, and a summary from Lino is shown.
5. **Progress** is awarded in the same save (see §8).

If Gemini is unavailable, nothing is lost: the lesson is not saved and the student is told "Lino is taking a nap" and can try again, and a session that fails to grade stays open and can be finished later. Importing has an offline fallback (a keyword CS/IT check and an offline concept split).

**Planned (Phase 6, DEC-031, Accepted 2026-11-29):**
- **Teach Lino becomes a back-and-forth.** Lino hears the earlier turns, the opener's 25-word minimum is lowered, and every turn counts as teaching for seatwork.
- **An optional Knowledge Check comes between teaching and seatwork:** one question to Lino, answered only from what the student taught, then "Fix it".
- **The session builder picks the lesson type that fits Lino's remaining needs** while staying on what is being taught (§4).
- **Rewards are unchanged:** a Teach Lino conversation is one lesson however many turns it has, and XP never depends on Gemini saying Lino is satisfied.
- **A session would use about 8–15 Gemini requests,** against 4–7 today.

## 8. Gamification and Progression

As decided in DEC-029 (Accepted 2026-11-28) and its amendments, and built in Phase 5. Progress is never punitive: nothing earned is taken away, and studying is never blocked.

- **Library and Active Pool:** the Library holds a student's modules; there they tick which concepts to study (only while the module is out of the pool). Teaching happens only in the **Active Pool**, which holds up to **3 modules**. Removing a module pauses it; Lino remembers its concepts.
- **Sessions:** "Start session" plans up to 3 lessons (due reviews first, then new concepts taking turns between modules). "Choose what to teach" lets the student pick concepts from one pool module, with counts and groups (needs fixing, due, new, practice) shown step by step.
- **Spaced repetition:** a fixed review ladder of 1, 3, 7, 14, and 30 days per concept; a good score moves a concept up, a weak one down, and a wrong idea brings it back tomorrow.
- **XP and the account level:** XP from teaching, Lino's seatwork score, and improvement; the first session of each day earns double.
- **Lino's growth:** Egg → Duckling → Young Duck (Level 5) → Adult Duck (Level 10).
- **Daily streaks**, with the best streak kept.
- **Mastery Points and ranks:** points per concept from the review ladder, slowly fading when overdue or set aside (never below 1); 20 ranks from Kindergarten to Professor, going down a tier only after a 7-day warning.
- **Titles per subject area** (12 areas), such as "Undergraduate in Databases" up to "Professor of Databases": never lost, but they become rusty and can be polished again.
- **Planned (Phase 8):** in-game currency, the wallet, Streak Freezes, and the Marketplace.

The research paper's daily soft-capped bonus, its first-teach requirement, and a concept-based pool of about 15 were replaced; see "Paper Revisions Needed" in `DECISIONS.md`.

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