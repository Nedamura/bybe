import os
from datetime import timedelta


class Config:
    """Settings shared by every environment."""

    SECRET_KEY = os.environ.get("SECRET_KEY")
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL")

    # Accounts (DEC-029): cookies are not sent with requests from other sites
    SESSION_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_DURATION = timedelta(days=30)  # stay signed in for 30 days
    PASSWORD_HASH_METHOD = "scrypt"  # Werkzeug's default, slow on purpose against guessing

    # Study material import limits (DEC-018, DEC-020)
    MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB: maximum PDF file size to accept.
    MAX_CONTENT_LENGTH = MAX_UPLOAD_BYTES + 64 * 1024  # whole request; Flask replies 413 above this
    MAX_PDF_PAGES = 100
    MODULE_MIN_WORDS = 100
    MODULE_MAX_WORDS = 10_000
    PDF_REPEATED_LINE_SHARE = 0.5  # header/footer lines repeat on 50%+ of pages (DEC-022)

    # Offline CS/IT check (DEC-021): accept if either threshold is met
    DOMAIN_MIN_DISTINCT_TERMS = 3  # different CS/IT terms found
    DOMAIN_MIN_TERM_SHARE = 0.02  # CS/IT terms as a share of all words (2%)
    DOMAIN_SAMPLE_WORDS = 1500  # words sent to Gemini for the CS/IT check: start, middle, end

    # Concept splitting (DEC-021, DEC-024)
    MAX_CONCEPTS_PER_MODULE = 30  # above this, the smallest neighbouring concepts are merged
    SEGMENT_CACHE_SIZE = 50  # recent Gemini splitting answers kept in memory
    OFFLINE_DRAFT_WORDS = 200  # target chunk size when splitting without Gemini

    # Free checks on a student's explanation, before Gemini (DEC-028)
    LESSON_MIN_WORDS = 5  # the first explanation of a concept in a session (DEC-035; was 25)
    LESSON_MAX_WORDS = 600
    COPY_PHRASE_WORDS = 3  # the copy check compares 3-word phrases
    COPY_MAX_SHARE = 0.40  # 40% or more of the phrases found in the concept's text = copied
    # Teach Lino replies (DEC-033 item 4, DEC-035): the student answers Lino's question in the
    # same conversation
    LESSON_REPLY_MIN_WORDS = 3  # a reply after the first explanation
    # Messages about one concept in one session; Lino often ends sooner, when he gets it
    # (DEC-035 and its amendment; was 4, then 6)
    LESSON_MAX_MESSAGES = 4
    # A text this short has too few 3-word phrases to tell copying from using the notes' words
    # ("rows and tables"), so it skips the copy check
    COPY_CHECK_MIN_WORDS = 12
    # Jargon Buster (DEC-042 item 4): one word explained "in a sentence or two"
    JARGON_MAX_WORDS = 80
    JARGON_MAX_MESSAGES = 3  # tries at explaining the word, then Lino lets it go
    # Analogy Craft (DEC-042 item 4): the student's comparison, and at most one clarification
    ANALOGY_MAX_MESSAGES = 2
    ANALOGY_MAX_WORDS = 150
    ANALOGY_NAME_MAX_WORDS = 6  # what the analogy is, written on the ticket ("Student ID")
    # Knowledge Check (DEC-031 item 3): the student's one question to Lino before seatwork
    CHECK_MIN_WORDS = 3
    CHECK_MAX_WORDS = 60

    # Progression (DEC-029, with its account level and XP tweak amendments)
    XP_PER_LESSON = 10  # a lesson is one concept taught, however many messages (DEC-031 item 4)
    XP_LESSONS_COUNTED = 3  # teaching XP counts at most this many lessons per session
    XP_PER_CORRECT_ANSWER = 10  # Lino's seatwork, counted by code ("unsure" earns nothing)
    XP_PER_IMPROVEMENT = 5  # each extra correct answer on a concept compared with last time
    FIRST_SESSION_MULTIPLIER = 2  # the first finished session of each Manila day
    LEVEL_FIRST_XP = 250  # XP from level 1 to level 2
    LEVEL_STEP_XP = 60  # each later level costs this much more than the one before
    YOUNG_DUCK_LEVEL = 5
    ADULT_DUCK_LEVEL = 10
    # Lino's memory (DEC-029): days until a concept's next review, one entry per ladder step
    REVIEW_LADDER_DAYS = (1, 3, 7, 14, 30)
    REVIEW_PASS_SHARE = 0.5  # at least this share of judged answers right moves a step up
    POOL_MAX_MODULES = 3  # modules in the Active Pool at once
    # The session builder (DEC-029)
    PLAN_MAX_LESSONS = 1  # one concept per session, with its detours (DEC-044; was 3)
    PLAN_MAX_REVIEWS = 2  # reviews planned before new concepts
    PLAN_NO_NEW_WHEN_OVERDUE = 8  # this many overdue reviews: reviews only, no new concepts
    SESSION_MAX_LESSONS = 6  # concepts taught in one session (each can have several messages)
    # Mastery Points and ranks (DEC-029)
    MASTERY_POINTS_BY_STEP = (1, 2, 4, 6, 10)  # one per ladder step; 10 is "mastered"
    SET_ASIDE_FROZEN_DAYS = 30  # a set-aside concept keeps its points this long
    SET_ASIDE_FADE_DAYS = 7  # then loses 1 point per this many days
    RANK_DOWN_DAYS = 7  # days in a row below a rank before it drops one tier
    RANKS = (  # (name, total Mastery Points needed)
        ("Kindergarten", 0),
        ("Elementary I", 8),
        ("Elementary II", 15),
        ("Elementary III", 24),
        ("Junior High School I", 35),
        ("Junior High School II", 48),
        ("Junior High School III", 65),
        ("Senior High School I", 85),
        ("Senior High School II", 105),
        ("Senior High School III", 130),
        ("Undergraduate I", 155),
        ("Undergraduate II", 185),
        ("Undergraduate III", 220),
        ("Master's I", 260),
        ("Master's II", 305),
        ("Master's III", 355),
        ("Doctorate I", 410),
        ("Doctorate II", 470),
        ("Doctorate III", 540),
        ("Professor", 620),
    )
    # Titles per subject area: the same thresholds as the ranks, without the tier (DEC-029)
    TITLE_LEVELS = (
        ("Undergraduate", 155),
        ("Master's", 260),
        ("Doctorate", 410),
        ("Professor", 620),
    )
    TITLE_RUSTY_DAYS = 7  # days in a row below a title's level before it becomes rusty
    TITLES_ON_PROFILE = 3

    # Gemini (DEC-021). Without a key or model, Gemini counts as unavailable and fallbacks run.
    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
    GEMINI_MODEL = os.environ.get("GEMINI_MODEL")  # used by any task without its own setting
    # Models per task (DEC-023): one name, or a comma-separated list tried in order
    GEMINI_DOMAIN_MODEL = os.environ.get("GEMINI_DOMAIN_MODEL")
    GEMINI_SEGMENT_MODEL = os.environ.get("GEMINI_SEGMENT_MODEL")
    GEMINI_TIMEOUT_SECONDS = 60  # importing: the CS/IT check and splitting
    # A busy model (503) is tried once more after this pause, then the next model (DEC-028)
    GEMINI_RETRY_DELAY_SECONDS = 3

    # Gemini for lessons (DEC-028): Lino listening, writing seatwork questions, grading
    GEMINI_LISTEN_MODEL = os.environ.get("GEMINI_LISTEN_MODEL")
    GEMINI_QUESTION_MODEL = os.environ.get("GEMINI_QUESTION_MODEL")
    GEMINI_GRADE_MODEL = os.environ.get("GEMINI_GRADE_MODEL")
    GEMINI_LISTEN_TIMEOUT_SECONDS = 20  # the student is waiting for Lino's reaction
    GEMINI_QUESTION_TIMEOUT_SECONDS = 45
    GEMINI_GRADE_TIMEOUT_SECONDS = 45
    # Lino's opening questions when a session starts (DEC-040): the listening model, and a short
    # wait, because the student is waiting; the fixed lines are used if it takes longer
    GEMINI_OPENER_TIMEOUT_SECONDS = 10


class DevelopmentConfig(Config):
    """Settings for running Bybe on your own computer."""


class TestingConfig(Config):
    """Settings for automated tests."""

    TESTING = True
    SECRET_KEY = "test-secret-key"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    GEMINI_API_KEY = None  # tests never call the real Gemini
    PASSWORD_HASH_METHOD = "pbkdf2:sha256:1000"  # quick hashing, for tests only
