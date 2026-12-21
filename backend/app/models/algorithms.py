"""Reference library for algorithms and data structures.

These tables are standalone study content: they are not linked to users,
projects or practice problems. Categories are generic so new sections (sorting,
data structures, and later anything else) only need new rows, not new tables.
"""
import uuid
from datetime import datetime, timezone

from app import db


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class AlgorithmCategory(db.Model):
    __tablename__ = "algorithm_categories"

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    slug = db.Column(db.String(64), unique=True, nullable=False)
    title = db.Column(db.String(128), nullable=False)
    description = db.Column(db.Text, nullable=True)
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, default=_now)
    updated_at = db.Column(db.DateTime, default=_now, onupdate=_now)

    algorithms = db.relationship(
        "Algorithm",
        back_populates="category",
        cascade="all, delete-orphan",
        order_by="Algorithm.sort_order",
    )


class Algorithm(db.Model):
    """One entry in the library: a sorting algorithm or a data structure."""

    __tablename__ = "algorithms"

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    category_id = db.Column(
        db.String(36),
        db.ForeignKey("algorithm_categories.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    slug = db.Column(db.String(128), unique=True, nullable=False)
    name = db.Column(db.String(128), nullable=False)
    tagline = db.Column(db.String(512), nullable=False)
    definition = db.Column(db.Text, nullable=False)
    video_url = db.Column(db.String(512), nullable=True)
    video_title = db.Column(db.String(256), nullable=True)
    python_example = db.Column(db.Text, nullable=False)
    notes = db.Column(db.Text, nullable=True)
    when_to_use = db.Column(db.JSON, nullable=False, default=list)
    when_not_to_use = db.Column(db.JSON, nullable=False, default=list)
    interview_note = db.Column(db.Text, nullable=True)
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    is_published = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=_now)
    updated_at = db.Column(db.DateTime, default=_now, onupdate=_now)

    category = db.relationship("AlgorithmCategory", back_populates="algorithms")
    steps = db.relationship(
        "AlgorithmStep",
        back_populates="algorithm",
        cascade="all, delete-orphan",
        order_by="AlgorithmStep.position",
    )
    diagrams = db.relationship(
        "AlgorithmDiagram",
        back_populates="algorithm",
        cascade="all, delete-orphan",
        order_by="AlgorithmDiagram.position",
    )
    complexities = db.relationship(
        "AlgorithmComplexity",
        back_populates="algorithm",
        cascade="all, delete-orphan",
        order_by="AlgorithmComplexity.position",
    )
    attributes = db.relationship(
        "AlgorithmAttribute",
        back_populates="algorithm",
        cascade="all, delete-orphan",
        order_by="AlgorithmAttribute.position",
    )


class AlgorithmStep(db.Model):
    __tablename__ = "algorithm_steps"
    __table_args__ = (db.UniqueConstraint("algorithm_id", "position", name="uix_algorithm_steps_position"),)

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    algorithm_id = db.Column(
        db.String(36),
        db.ForeignKey("algorithms.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    position = db.Column(db.Integer, nullable=False)
    title = db.Column(db.String(200), nullable=False)
    detail = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=_now)

    algorithm = db.relationship("Algorithm", back_populates="steps")


class AlgorithmDiagram(db.Model):
    __tablename__ = "algorithm_diagrams"
    __table_args__ = (db.UniqueConstraint("algorithm_id", "position", name="uix_algorithm_diagrams_position"),)

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    algorithm_id = db.Column(
        db.String(36),
        db.ForeignKey("algorithms.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    position = db.Column(db.Integer, nullable=False)
    title = db.Column(db.String(200), nullable=False)
    caption = db.Column(db.Text, nullable=True)
    html = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=_now)

    algorithm = db.relationship("Algorithm", back_populates="diagrams")


class AlgorithmComplexity(db.Model):
    __tablename__ = "algorithm_complexities"
    __table_args__ = (db.UniqueConstraint("algorithm_id", "position", name="uix_algorithm_complexities_position"),)

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    algorithm_id = db.Column(
        db.String(36),
        db.ForeignKey("algorithms.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    position = db.Column(db.Integer, nullable=False)
    label = db.Column(db.String(64), nullable=False)
    value = db.Column(db.String(64), nullable=False)
    note = db.Column(db.Text, nullable=True)
    tone = db.Column(db.String(16), nullable=True)  # good | mid | bad
    created_at = db.Column(db.DateTime, default=_now)

    algorithm = db.relationship("Algorithm", back_populates="complexities")


class AlgorithmAttribute(db.Model):
    __tablename__ = "algorithm_attributes"
    __table_args__ = (db.UniqueConstraint("algorithm_id", "position", name="uix_algorithm_attributes_position"),)

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    algorithm_id = db.Column(
        db.String(36),
        db.ForeignKey("algorithms.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    position = db.Column(db.Integer, nullable=False)
    label = db.Column(db.String(64), nullable=False)
    value = db.Column(db.String(128), nullable=False)
    created_at = db.Column(db.DateTime, default=_now)

    algorithm = db.relationship("Algorithm", back_populates="attributes")
