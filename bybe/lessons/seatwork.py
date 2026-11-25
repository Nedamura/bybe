"""Seatwork questions: written once per concept, checked, stored, and rotated (DEC-028).

A question is kept only if the passage that answers it is found in the concept's text. A set is
stored only if at least MIN_QUESTIONS_TO_STORE questions pass; failures are never stored.
"""

from bybe.ai.exceptions import AIServiceUnavailable
from bybe.lessons.quotes import passages_overlap, quote_found

QUESTIONS_PER_CONCEPT = 5  # how many Gemini is asked to write
MIN_QUESTIONS_TO_STORE = 3
QUESTIONS_PER_SESSION = 3  # how many Lino answers for each concept in a session


def checked_questions(questions_answer, concept_text):
    """Gemini's questions whose answer passage is found in the concept's text, as plain dicts."""
    kept = []
    for question in questions_answer.questions:
        text, passage = question.question.strip(), question.answer_quote.strip()
        if text and quote_found(passage, concept_text):
            kept.append({"question": text, "answer_quote": passage, "kind": question.kind})
    return kept[:QUESTIONS_PER_CONCEPT]


def ensure_seatwork_questions(concept, question_writer):
    """Return the concept's seatwork questions, asking Gemini to write them the first time.

    New questions are attached to the concept; the caller saves them (commits). Raises
    AIServiceUnavailable if Gemini can't write at least MIN_QUESTIONS_TO_STORE usable questions.
    """
    if concept.seatwork_questions:
        return concept.seatwork_questions

    answer = question_writer.write(concept.title, concept.content)
    questions = checked_questions(answer, concept.content)
    if len(questions) < MIN_QUESTIONS_TO_STORE:
        raise AIServiceUnavailable(
            f"Only {len(questions)} usable seatwork questions for concept {concept.id}."
        )

    concept.seatwork_questions = questions
    return questions


def pick_questions(questions, times_graded_before, wrong_idea_passages=()):
    """Pick QUESTIONS_PER_SESSION questions, starting further along each time the concept is graded.

    With 5 questions: first grading 1-2-3, then 4-5-1, then 2-3-4, and so on.
    wrong_idea_passages are the notes passages behind wrong ideas Lino picked up while listening.
    Questions about them come first, so the mistake shows up in Lino's seatwork.
    """
    count = min(QUESTIONS_PER_SESSION, len(questions))
    start = times_graded_before * QUESTIONS_PER_SESSION
    rotated = [questions[(start + offset) % len(questions)] for offset in range(len(questions))]

    about_mistakes = [
        question
        for question in rotated
        if any(passages_overlap(question["answer_quote"], p) for p in wrong_idea_passages)
    ]
    others = [question for question in rotated if question not in about_mistakes]
    return (about_mistakes + others)[:count]
