import re

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from sqlalchemy import func

from app import db
from app.models import Problem, Submission, UserProblemTag

collections_bp = Blueprint("collections", __name__)

TAG_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
MAX_TAG_LENGTH = 64


def _normalize_tag(raw):
    """Lowercase, spaces to dashes, then validate."""
    if not isinstance(raw, str):
        return None
    tag = raw.strip().lower().replace(" ", "-")
    if not tag or len(tag) > MAX_TAG_LENGTH or not TAG_PATTERN.match(tag):
        return None
    return tag


@collections_bp.get("/")
@jwt_required()
def list_collections():
    user_id = get_jwt_identity()
    rows = (
        db.session.query(UserProblemTag.tag, func.count(UserProblemTag.id))
        .filter(UserProblemTag.user_id == user_id)
        .group_by(UserProblemTag.tag)
        .order_by(UserProblemTag.tag)
        .all()
    )
    return jsonify([{"tag": tag, "count": count} for tag, count in rows])


@collections_bp.get("/for-problem/<slug>")
@jwt_required()
def tags_for_problem(slug):
    user_id = get_jwt_identity()
    problem = Problem.query.filter_by(slug=slug).first_or_404()
    tags = (
        UserProblemTag.query.filter_by(user_id=user_id, problem_id=problem.id)
        .order_by(UserProblemTag.tag)
        .all()
    )
    return jsonify([item.tag for item in tags])


@collections_bp.get("/<tag>")
@jwt_required()
def collection_detail(tag):
    user_id = get_jwt_identity()
    normalized = _normalize_tag(tag)
    if not normalized:
        return jsonify(error="Invalid tag"), 400

    links = UserProblemTag.query.filter_by(user_id=user_id, tag=normalized).all()
    problem_ids = [link.problem_id for link in links]
    if not problem_ids:
        return jsonify({"tag": normalized, "problems": []})

    problems = (
        Problem.query.filter(Problem.id.in_(problem_ids))
        .order_by(Problem.difficulty, Problem.title)
        .all()
    )

    latest = {}
    submissions = (
        Submission.query.filter(
            Submission.user_id == user_id,
            Submission.problem_id.in_(problem_ids),
        )
        .order_by(Submission.created_at.desc())
        .all()
    )
    for submission in submissions:
        latest.setdefault(submission.problem_id, submission)

    return jsonify(
        {
            "tag": normalized,
            "problems": [
                {
                    "id": problem.id,
                    "slug": problem.slug,
                    "title": problem.title,
                    "difficulty": problem.difficulty,
                    "tags": problem.tags or [],
                    "latestSubmission": (
                        None
                        if problem.id not in latest
                        else {
                            "id": latest[problem.id].id,
                            "status": latest[problem.id].status,
                            "createdAt": latest[problem.id].created_at.isoformat(),
                        }
                    ),
                }
                for problem in problems
            ],
        }
    )


@collections_bp.post("/")
@jwt_required()
def add_tag():
    user_id = get_jwt_identity()
    data = request.get_json() or {}

    problem = Problem.query.filter_by(slug=data.get("problemSlug")).first()
    if not problem:
        return jsonify(error="Problem not found"), 404

    tag = _normalize_tag(data.get("tag"))
    if not tag:
        return jsonify(error="Tag must be 1-64 characters using letters, digits, dashes or underscores"), 400

    existing = UserProblemTag.query.filter_by(
        user_id=user_id, problem_id=problem.id, tag=tag
    ).first()
    if existing:
        return jsonify({"tag": tag, "created": False})

    db.session.add(UserProblemTag(user_id=user_id, problem_id=problem.id, tag=tag))
    db.session.commit()
    return jsonify({"tag": tag, "created": True}), 201


@collections_bp.delete("/<tag>/<slug>")
@jwt_required()
def remove_tag(tag, slug):
    user_id = get_jwt_identity()
    normalized = _normalize_tag(tag)
    if not normalized:
        return jsonify(error="Invalid tag"), 400

    problem = Problem.query.filter_by(slug=slug).first_or_404()
    link = UserProblemTag.query.filter_by(
        user_id=user_id, problem_id=problem.id, tag=normalized
    ).first()
    if not link:
        return jsonify(error="Tag not found"), 404

    db.session.delete(link)
    db.session.commit()
    return jsonify({"removed": True})
