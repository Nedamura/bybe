class LessonError(Exception):
    """Base class for problems with a lesson, each with an error code and a plain message."""

    def __init__(self, error_code, message):
        super().__init__(message)
        self.error_code = error_code
        self.message = message


class ExplanationRejected(LessonError):
    """The student's explanation can't be used: too short, too long, rude, or copied."""
