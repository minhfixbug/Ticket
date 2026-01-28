"""
Categories API routes blueprint.

Endpoints:
- GET /api/categories - List active categories
"""

from flask import Blueprint, jsonify

from app import db
from app.models.category import Category

categories_bp = Blueprint("categories", __name__)


@categories_bp.get("/categories")
def list_categories():
    """
    List all active categories.

    Returns:
        200: List of categories sorted by sort_order
    """
    categories = (
        Category.query
        .filter_by(is_active=True)
        .order_by(Category.sort_order.asc())
        .all()
    )

    return jsonify({
        "data": [cat.to_dict() for cat in categories],
        "total": len(categories),
    }), 200
