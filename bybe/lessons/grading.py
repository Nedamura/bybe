"""Grading Lino's seatwork at the end of a session (DEC-026, DEC-028).

One Gemini request grades every concept taught in the session. Code then checks each verdict:
- "correct" needs the student's quote to be found in that concept's explanations; otherwise the
  question counts as "not_taught"
- "wrong" needs the student's quote to be found AND listening to have found the same mistake (a
  verified wrong idea about the same part of the notes): two checks must agree before Lino is
  marked wrong. Otherwise it becomes "unsure" (DEC-028, added after the step 4.6 live run)
- a question Gemini skipped makes the whole answer unusable (AIServiceUnavailable)
Lino's score is counted here, by code, never taken from Gemini.
"""

from bybe.ai.exceptions import AIServiceUnavailable
from bybe.ai.gemini_seatwork import ConceptToGrade
from bybe.lessons.quotes import passages_overlap, quote_found
from bybe.lessons.seatwork import ensure_seatwork_questions, pick_questions, share_questions

NOT_TAUGHT_ANSWER = "You didn't tell me about this one yet!"
UNSURE_ANSWER = "Hmm, I'm not sure about this one."
DEFAULT_SUMMARY = "Thank you for teaching me today!"


def grade_session(attempts, question_writer, grader, times_graded_before):
    """Grade Lino's seatwork for a session's lessons. Returns the results as a dict.

    attempts: the session's TeachingAttempt rows, in the order they were taught.
    times_graded_before: a function giving how many earlier sessions graded a concept.
    New seatwork questions are attached to their concepts; the caller saves them, even if
    grading then fails. Raises AIServiceUnavailable if Gemini can't give a usable answer.
    """
    taught = concepts_in_order(attempts)

    # 1. Questions: stored ones, or written now (one request per new concept). Questions about a
    #    wrong idea Lino picked up while listening come first, so the mistake shows in his seatwork
    #    At most 6 questions in a session, shared out by concept size (share_questions)
    stored, mistakes = {}, {}
    for concept in taught:
        stored[concept.id] = ensure_seatwork_questions(concept, question_writer)
        mistakes[concept.id] = [idea["notes_quote"] for idea in lino_believes(concept, attempts)]
    counts = share_questions(
        [(concept, stored[concept.id]) for concept in taught],
        {concept.id for concept in taught if mistakes[concept.id]},
    )
    picked = {
        concept.id: pick_questions(
            stored[concept.id],
            times_graded_before(concept),
            mistakes[concept.id],
            counts[concept.id],
        )
        for concept in taught
    }

    # 2. One grading request for the whole session, with question ids q1, q2, ... across concepts
    to_grade, question_ids = [], {}
    for concept in taught:
        numbered = []
        for question in picked[concept.id]:
            question_id = f"q{len(question_ids) + 1}"
            question_ids[question_id] = (concept, question)
            numbered.append((question_id, question["question"], question["answer_quote"]))
        to_grade.append(
            ConceptToGrade(
                title=concept.title,
                text=concept.content,
                explanations=explanations_of(concept, attempts),
                questions=numbered,
            )
        )
    answer = grader.grade(to_grade)

    # 3. Check every verdict and build the results
    verdicts = first_verdict_per_question(answer.verdicts, question_ids)
    concept_results = []
    for concept in taught:
        explained = "\n".join(explanations_of(concept, attempts))
        seatwork = [
            checked_answer(question, verdicts[question_id], explained, mistakes[concept.id])
            for question_id, (owner, question) in question_ids.items()
            if owner is concept
        ]
        unsure = sum(1 for item in seatwork if item["verdict"] == "unsure")
        concept_results.append(
            {
                "concept_id": concept.id,
                "title": concept.title,
                "correct": sum(1 for item in seatwork if item["verdict"] == "correct"),
                "asked": len(seatwork),
                # "unsure" means we couldn't judge, not that the student failed: not counted
                "out_of": len(seatwork) - unsure,
                "seatwork": seatwork,
                "lino_believes": lino_believes(concept, attempts),
                "simplicity": average_simplicity(concept, attempts),
            }
        )

    return {
        "concepts": concept_results,
        # Lino's score: correct answers out of the questions that could be judged
        "score": {
            "correct": sum(result["correct"] for result in concept_results),
            "out_of": sum(result["out_of"] for result in concept_results),
        },
        "lino_summary": answer.lino_summary.strip() or DEFAULT_SUMMARY,
    }


def concepts_in_order(attempts):
    """The concepts taught, each once, in the order they were first taught."""
    concepts = []
    for attempt in attempts:
        if attempt.concept not in concepts:
            concepts.append(attempt.concept)
    return concepts


def explanations_of(concept, attempts):
    return [attempt.explanation for attempt in attempts if attempt.concept is concept]


def first_verdict_per_question(verdicts, question_ids):
    """Gemini's first verdict for each question we asked. Unknown question ids are ignored."""
    found = {}
    for verdict in verdicts:
        question_id = verdict.question_id.strip()
        if question_id in question_ids and question_id not in found:
            found[question_id] = verdict
    skipped = [question_id for question_id in question_ids if question_id not in found]
    if skipped:
        raise AIServiceUnavailable(f"Gemini skipped seatwork questions: {', '.join(skipped)}.")
    return found


def checked_answer(question, verdict, explained, mistake_passages):
    """One seatwork item, after checking the student's quote.

    mistake_passages: the notes passages behind wrong ideas listening verified for this concept.
    """
    result = verdict.verdict
    quote = verdict.student_quote.strip()
    lino_answer = verdict.lino_answer.strip()

    if result in ("correct", "wrong") and not quote_found(quote, explained):
        # Gemini says the student said something we can't find: don't trust its answer
        result = "not_taught" if result == "correct" else "unsure"
        lino_answer = ""
    if result == "wrong" and not any(
        passages_overlap(question["answer_quote"], passage) for passage in mistake_passages
    ):
        # Listening didn't find this mistake: two checks must agree before Lino is marked wrong
        result, lino_answer = "unsure", ""
    if result in ("not_taught", "unsure"):
        quote = ""

    if not lino_answer:  # Lino's answer when there is none we can use
        lino_answer = {"not_taught": NOT_TAUGHT_ANSWER, "unsure": UNSURE_ANSWER}.get(result, quote)

    return {
        "question": question["question"],
        "verdict": result,
        "lino_answer": lino_answer,
        "student_quote": quote,
        # what the notes say, shown next to a wrong answer
        "notes_quote": question["answer_quote"] if result == "wrong" else "",
    }


def lino_believes(concept, attempts):
    """The verified wrong ideas Lino picked up while listening to this concept, without repeats."""
    believed, seen = [], set()
    for attempt in attempts:
        if attempt.concept is not concept:
            continue
        for idea in attempt.needs.get("wrong_ideas", []):
            if idea["student_quote"] not in seen:
                believed.append(idea)
                seen.add(idea["student_quote"])
    return believed


def average_simplicity(concept, attempts):
    """The average simplicity of the explanations of this concept, a note only (never rewards)."""
    values = [
        attempt.simplicity
        for attempt in attempts
        if attempt.concept is concept and attempt.simplicity is not None
    ]
    return round(sum(values) / len(values), 2) if values else None
