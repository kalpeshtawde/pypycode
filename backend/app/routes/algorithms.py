from flask import Blueprint, jsonify, request

from app.models import Algorithm, AlgorithmCategory

algorithms_bp = Blueprint("algorithms", __name__)


def _summary(algorithm: Algorithm) -> dict:
    return {
        "id": algorithm.id,
        "slug": algorithm.slug,
        "name": algorithm.name,
        "tagline": algorithm.tagline,
        "categorySlug": algorithm.category.slug,
        "categoryTitle": algorithm.category.title,
        "complexities": [
            {"label": item.label, "value": item.value, "tone": item.tone, "note": item.note}
            for item in algorithm.complexities
        ],
    }


def _detail(algorithm: Algorithm) -> dict:
    data = _summary(algorithm)
    data.update(
        {
            "definition": algorithm.definition,
            "pythonExample": algorithm.python_example,
            "notes": algorithm.notes,
            "videoUrl": algorithm.video_url,
            "videoTitle": algorithm.video_title,
            "whenToUse": algorithm.when_to_use or [],
            "whenNotToUse": algorithm.when_not_to_use or [],
            "interviewNote": algorithm.interview_note,
            "steps": [
                {"position": step.position, "title": step.title, "detail": step.detail}
                for step in algorithm.steps
            ],
            "diagrams": [
                {
                    "position": diagram.position,
                    "title": diagram.title,
                    "caption": diagram.caption,
                    "html": diagram.html,
                }
                for diagram in algorithm.diagrams
            ],
            "attributes": [
                {"label": item.label, "value": item.value} for item in algorithm.attributes
            ],
        }
    )
    return data


@algorithms_bp.get("/categories")
def list_categories():
    categories = AlgorithmCategory.query.order_by(AlgorithmCategory.sort_order).all()
    return jsonify(
        [
            {
                "slug": category.slug,
                "title": category.title,
                "description": category.description,
                "count": len([a for a in category.algorithms if a.is_published]),
            }
            for category in categories
        ]
    )


@algorithms_bp.get("/")
def list_algorithms():
    """Published entries, optionally filtered by ?category=<slug>."""
    query = (
        Algorithm.query.join(AlgorithmCategory)
        .filter(Algorithm.is_published.is_(True))
    )
    category_slug = (request.args.get("category") or "").strip()
    if category_slug:
        query = query.filter(AlgorithmCategory.slug == category_slug)

    entries = query.order_by(
        AlgorithmCategory.sort_order, Algorithm.sort_order
    ).all()
    return jsonify([_summary(entry) for entry in entries])


@algorithms_bp.get("/<slug>")
def get_algorithm(slug):
    algorithm = Algorithm.query.filter_by(slug=slug, is_published=True).first()
    if algorithm is None:
        return jsonify(error="Algorithm not found"), 404
    return jsonify(_detail(algorithm))
