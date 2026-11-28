"""Seatwork questions: written once per concept, checked, stored, and rotated (DEC-028).

A question is kept only if the passage that answers it is found in the concept's text. A set is
stored only if at least MIN_QUESTIONS_TO_STORE questions pass; failures are never stored.
"""

from bybe.ai.exceptions import AIServiceUnavailable
from bybe.importing.text_validator import count_words
from bybe.lessons.quotes import passages_overlap, quote_found

QUESTIONS_PER_CONCEPT = 5  # how many Gemini is asked to write
MIN_QUESTIONS_TO_STORE = 3
QUESTIONS_PER_SESSION = 3  # the most Lino answers for one concept in a session
MAX_QUESTIONS_PER_SESSION = 6  # the most Lino answers in a whole session (DEC-029)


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


def pick_questions(questions, times_graded_before, wrong_idea_passages=(), count=None):
    """Pick `count` questions (QUESTIONS_PER_SESSION if not given), starting further along each
    time the concept is graded.

    With 5 questions: first grading 1-2-3, then 4-5-1, then 2-3-4, and so on.
    wrong_idea_passages are the notes passages behind wrong ideas Lino picked up while listening.
    Questions about them come first, so the mistake shows up in Lino's seatwork.
    """
    count = min(QUESTIONS_PER_SESSION if count is None else count, len(questions))
    start = times_graded_before * QUESTIONS_PER_SESSION
    rotated = [questions[(start + offset) % len(questions)] for offset in range(len(questions))]

    about_mistakes = [
        question
        for question in rotated
        if any(passages_overlap(question["answer_quote"], p) for p in wrong_idea_passages)
    ]
    others = [question for question in rotated if question not in about_mistakes]
    return (about_mistakes + others)[:count]


def share_questions(concepts, has_wrong_idea):
    """{concept id: how many seatwork questions} for a session's concepts (DEC-029).

    concepts: (concept, its stored questions) pairs, in the order taught.
    has_wrong_idea: concept ids with a wrong idea Lino believes.
    Every concept gets at least 1 and at most QUESTIONS_PER_SESSION, and the session at most
    MAX_QUESTIONS_PER_SESSION. With more concepts than fit 3 each, the extra questions go first to
    concepts with a wrong idea (their mistake question plus a normal one), then to the biggest
    concepts (more stored questions, then longer notes), never by how much the student wrote.
    """
    counts = {concept.id: 1 for concept, _ in concepts}
    limits = {
        concept.id: min(QUESTIONS_PER_SESSION, len(questions)) for concept, questions in concepts
    }
    left = MAX_QUESTIONS_PER_SESSION - len(counts)

    for concept, _ in concepts:  # a wrong idea's mistake question, plus a normal one
        if left > 0 and concept.id in has_wrong_idea and counts[concept.id] < limits[concept.id]:
            counts[concept.id] += 1
            left -= 1

    biggest_first = sorted(
        concepts, key=lambda pair: (len(pair[1]), count_words(pair[0].content)), reverse=True
    )
    while left > 0:
        given = 0
        for concept, _ in biggest_first:  # one more each, biggest first, round after round
            if left > 0 and counts[concept.id] < limits[concept.id]:
                counts[concept.id] += 1
                left -= 1
                given += 1
        if given == 0:
            break  # every concept is full
    return counts
