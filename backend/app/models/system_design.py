"""System design reference library.

Components are grouped into categories and described by an ordered list of
sections (title + markdown), so each component can carry the details that
actually matter for it instead of a fixed column set.
"""
import uuid
from datetime import datetime, timezone

from app import db


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class SystemDesignCategory(db.Model):
    __tablename__ = "system_design_categories"

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    slug = db.Column(db.String(64), unique=True, nullable=False)
    title = db.Column(db.String(128), nullable=False)
    description = db.Column(db.Text, nullable=True)
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, default=_now)
    updated_at = db.Column(db.DateTime, default=_now, onupdate=_now)

    components = db.relationship(
        "SystemDesignComponent",
        back_populates="category",
        cascade="all, delete-orphan",
        order_by="SystemDesignComponent.sort_order",
    )


class SystemDesignComponent(db.Model):
    __tablename__ = "system_design_components"

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    category_id = db.Column(
        db.String(36),
        db.ForeignKey("system_design_categories.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    slug = db.Column(db.String(128), unique=True, nullable=False)
    name = db.Column(db.String(128), nullable=False)
    tagline = db.Column(db.String(512), nullable=False)
    summary = db.Column(db.Text, nullable=False)
    video_url = db.Column(db.String(512), nullable=True)
    video_title = db.Column(db.String(256), nullable=True)
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    is_published = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=_now)
    updated_at = db.Column(db.DateTime, default=_now, onupdate=_now)

    category = db.relationship("SystemDesignCategory", back_populates="components")
    sections = db.relationship(
        "SystemDesignSection",
        back_populates="component",
        cascade="all, delete-orphan",
        order_by="SystemDesignSection.position",
    )
    diagrams = db.relationship(
        "SystemDesignDiagram",
        back_populates="component",
        cascade="all, delete-orphan",
        order_by="SystemDesignDiagram.position",
    )
    attributes = db.relationship(
        "SystemDesignAttribute",
        back_populates="component",
        cascade="all, delete-orphan",
        order_by="SystemDesignAttribute.position",
    )


class SystemDesignSection(db.Model):
    __tablename__ = "system_design_sections"
    __table_args__ = (
        db.UniqueConstraint("component_id", "position", name="uix_system_design_sections_position"),
    )

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    component_id = db.Column(
        db.String(36),
        db.ForeignKey("system_design_components.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    position = db.Column(db.Integer, nullable=False)
    title = db.Column(db.String(200), nullable=False)
    body = db.Column(db.Text, nullable=False)
    variant = db.Column(db.String(16), nullable=False, default="default")  # default | callout
    created_at = db.Column(db.DateTime, default=_now)

    component = db.relationship("SystemDesignComponent", back_populates="sections")


class SystemDesignDiagram(db.Model):
    __tablename__ = "system_design_diagrams"
    __table_args__ = (
        db.UniqueConstraint("component_id", "position", name="uix_system_design_diagrams_position"),
    )

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    component_id = db.Column(
        db.String(36),
        db.ForeignKey("system_design_components.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    position = db.Column(db.Integer, nullable=False)
    title = db.Column(db.String(200), nullable=False)
    caption = db.Column(db.Text, nullable=True)
    html = db.Column(db.Text, nullable=False)
    format = db.Column(db.String(16), nullable=False, default="html")  # html | mermaid
    source = db.Column(db.Text, nullable=True)  # mermaid definition when format = mermaid
    created_at = db.Column(db.DateTime, default=_now)

    component = db.relationship("SystemDesignComponent", back_populates="diagrams")


class SystemDesignAttribute(db.Model):
    __tablename__ = "system_design_attributes"
    __table_args__ = (
        db.UniqueConstraint("component_id", "position", name="uix_system_design_attributes_position"),
    )

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    component_id = db.Column(
        db.String(36),
        db.ForeignKey("system_design_components.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    position = db.Column(db.Integer, nullable=False)
    label = db.Column(db.String(64), nullable=False)
    value = db.Column(db.String(128), nullable=False)
    created_at = db.Column(db.DateTime, default=_now)

    component = db.relationship("SystemDesignComponent", back_populates="attributes")
