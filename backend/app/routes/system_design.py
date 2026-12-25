from flask import Blueprint, jsonify, request

from app.models import SystemDesignCategory, SystemDesignComponent

system_design_bp = Blueprint("system_design", __name__)


def _summary(component: SystemDesignComponent) -> dict:
    return {
        "id": component.id,
        "slug": component.slug,
        "name": component.name,
        "tagline": component.tagline,
        "summary": component.summary,
        "categorySlug": component.category.slug,
        "categoryTitle": component.category.title,
        "attributes": [
            {"label": item.label, "value": item.value} for item in component.attributes
        ],
    }


def _detail(component: SystemDesignComponent) -> dict:
    data = _summary(component)
    data.update(
        {
            "videoUrl": component.video_url,
            "videoTitle": component.video_title,
            "sections": [
                {
                    "position": section.position,
                    "title": section.title,
                    "body": section.body,
                    "variant": section.variant,
                }
                for section in component.sections
            ],
            "diagrams": [
                {
                    "position": diagram.position,
                    "title": diagram.title,
                    "caption": diagram.caption,
                    "html": diagram.html,
                    "format": diagram.format,
                    "source": diagram.source,
                }
                for diagram in component.diagrams
            ],
        }
    )
    return data


@system_design_bp.get("/categories")
def list_categories():
    categories = SystemDesignCategory.query.order_by(SystemDesignCategory.sort_order).all()
    return jsonify(
        [
            {
                "slug": category.slug,
                "title": category.title,
                "description": category.description,
                "count": len([c for c in category.components if c.is_published]),
            }
            for category in categories
        ]
    )


@system_design_bp.get("/")
def list_components():
    query = (
        SystemDesignComponent.query.join(SystemDesignCategory)
        .filter(SystemDesignComponent.is_published.is_(True))
    )
    category_slug = (request.args.get("category") or "").strip()
    if category_slug:
        query = query.filter(SystemDesignCategory.slug == category_slug)

    components = query.order_by(
        SystemDesignCategory.sort_order, SystemDesignComponent.sort_order
    ).all()
    return jsonify([_summary(component) for component in components])


@system_design_bp.get("/<slug>")
def get_component(slug):
    component = SystemDesignComponent.query.filter_by(slug=slug, is_published=True).first()
    if component is None:
        return jsonify(error="System design component not found"), 404
    return jsonify(_detail(component))
