class StudyMaterialError(Exception):
    """Base class for problems with uploaded or pasted study material."""

    def __init__(self, error_code, message):
        super().__init__(message)
        self.error_code = error_code
        self.message = message


class InvalidFileException(StudyMaterialError):
    """The file can't be used: not a PDF, too big, encrypted, corrupted, or too many pages."""


class UnreadableDocumentException(StudyMaterialError):
    """The text can't be used: too few or too many words."""


class OffTopicMaterialException(StudyMaterialError):
    """The material is not about computer science or IT."""


class NothingToTeach(StudyMaterialError):
    """Every part of the material only asks, introduces, or lists, and none explains an idea
    (DEC-034), so there is no concept to teach."""


class UngroundedConceptException(StudyMaterialError):
    """A concept's text or key terms are not taken from the module's own text."""
