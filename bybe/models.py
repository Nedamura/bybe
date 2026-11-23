from datetime import datetime, timezone
from sqlalchemy import JSON, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.dialects.mysql import MEDIUMTEXT
from sqlalchemy.orm import Mapped, mapped_column, relationship

from bybe.extensions import db

LONG_TEXT = Text().with_variant(MEDIUMTEXT(), "mysql")  # up to 16 MB on MySQL


def utc_now():
    """Current time in UTC, without timezone info (stored as plain UTC)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class StudyModule(db.Model):
    __tablename__ = "study_module"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)
    content: Mapped[str] = mapped_column(LONG_TEXT)
    created_at: Mapped[datetime] = mapped_column(default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(default=utc_now, onupdate=utc_now)

    concepts: Mapped[list["Concept"]] = relationship(
        back_populates="study_module",
        order_by="Concept.position",
        cascade="all, delete-orphan",
    )
  
    def to_dict(self, include_concepts=False):
        data = {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "content": self.content,
            "created_at": self.created_at.isoformat() + "Z",
            "updated_at": self.updated_at.isoformat() + "Z",
        }
        if include_concepts:
            data["concepts"] = [concept.to_dict() for concept in self.concepts]
        return data


class Concept(db.Model):
    """One topic of a study module. Its content is exact text from the module (DEC-021)."""

    __tablename__ = "concept"
    __table_args__ = (
        UniqueConstraint("study_module_id", "position", name="uq_concept_module_position"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    study_module_id: Mapped[int] = mapped_column(
        ForeignKey("study_module.id", ondelete="CASCADE")
    )
    position: Mapped[int]
    title: Mapped[str] = mapped_column(String(200))
    content: Mapped[str] = mapped_column(LONG_TEXT)
    key_terms: Mapped[list[str]] = mapped_column(JSON, default=list)

    study_module: Mapped[StudyModule] = relationship(back_populates="concepts")

    def to_dict(self):
        return {
            "id": self.id,
            "position": self.position,
            "title": self.title,
            "content": self.content,
            "key_terms": self.key_terms,
        }
