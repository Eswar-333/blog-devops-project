from flask import (
    Blueprint, abort, flash, g, jsonify, redirect, render_template, request, url_for,
)
from sqlalchemy import or_, text

from . import db
from .auth import login_required
from .models import Comment, Post

main_bp = Blueprint("main", __name__)

CATEGORIES = ["General", "Technology", "DevOps", "Cloud", "Career", "Tutorial"]


def _validate_post_form():
    title = request.form.get("title", "").strip()
    content = request.form.get("content", "").strip()
    category = request.form.get("category", "General")
    errors = []
    if not 3 <= len(title) <= 200:
        errors.append("Title must be 3-200 characters.")
    if len(content) < 10:
        errors.append("Content must be at least 10 characters.")
    if category not in CATEGORIES:
        errors.append("Choose a valid category.")
    return title, content, category, errors


def _get_owned_post_or_403(post_id):
    post = db.get_or_404(Post, post_id)
    if post.author_id != g.user.id:
        abort(403, "You can only change your own posts.")
    return post


@main_bp.route("/health")
def health():
    """Used by Docker health checks and the CI/CD deploy verification."""
    try:
        db.session.execute(text("SELECT 1"))
    except Exception:
        return jsonify(status="error", database="down"), 503
    return jsonify(status="ok", database="up")


@main_bp.route("/")
def index():
    q = request.args.get("q", "").strip()
    page = request.args.get("page", 1, type=int)

    query = db.select(Post).order_by(Post.created_at.desc())
    if q:
        like = f"%{q}%"
        query = query.where(or_(Post.title.ilike(like), Post.content.ilike(like), Post.category.ilike(like)))

    pagination = db.paginate(query, page=page, per_page=6, error_out=False)
    return render_template("index.html", pagination=pagination, posts=pagination.items, q=q)


@main_bp.route("/post/<int:post_id>")
def post_detail(post_id):
    post = db.get_or_404(Post, post_id)
    return render_template("post.html", post=post)


@main_bp.route("/post/new", methods=["GET", "POST"])
@login_required
def create_post():
    if request.method == "POST":
        title, content, category, errors = _validate_post_form()
        if errors:
            for message in errors:
                flash(message, "error")
            return render_template("create_post.html", categories=CATEGORIES,
                                   title=title, content=content, category=category), 400
        post = Post(title=title, content=content, category=category, author_id=g.user.id)
        db.session.add(post)
        db.session.commit()
        flash("Post published.", "success")
        return redirect(url_for("main.post_detail", post_id=post.id))
    return render_template("create_post.html", categories=CATEGORIES, category="General")


@main_bp.route("/post/<int:post_id>/edit", methods=["GET", "POST"])
@login_required
def edit_post(post_id):
    post = _get_owned_post_or_403(post_id)
    if request.method == "POST":
        title, content, category, errors = _validate_post_form()
        if errors:
            for message in errors:
                flash(message, "error")
            return render_template("edit_post.html", post=post, categories=CATEGORIES,
                                   title=title, content=content, category=category), 400
        post.title, post.content, post.category = title, content, category
        db.session.commit()
        flash("Changes saved.", "success")
        return redirect(url_for("main.post_detail", post_id=post.id))
    return render_template("edit_post.html", post=post, categories=CATEGORIES,
                           title=post.title, content=post.content, category=post.category)


@main_bp.route("/post/<int:post_id>/delete", methods=["POST"])
@login_required
def delete_post(post_id):
    post = _get_owned_post_or_403(post_id)
    db.session.delete(post)
    db.session.commit()
    flash("Post deleted.", "success")
    return redirect(url_for("main.my_posts"))


@main_bp.route("/post/<int:post_id>/comment", methods=["POST"])
@login_required
def add_comment(post_id):
    post = db.get_or_404(Post, post_id)
    content = request.form.get("content", "").strip()
    if not 1 <= len(content) <= 1000:
        flash("Comment must be 1-1000 characters.", "error")
    else:
        db.session.add(Comment(content=content, post_id=post.id, author_id=g.user.id))
        db.session.commit()
        flash("Comment added.", "success")
    return redirect(url_for("main.post_detail", post_id=post.id) + "#comments")


@main_bp.route("/comment/<int:comment_id>/delete", methods=["POST"])
@login_required
def delete_comment(comment_id):
    comment = db.get_or_404(Comment, comment_id)
    if comment.author_id != g.user.id:
        abort(403, "You can only delete your own comments.")
    post_id = comment.post_id
    db.session.delete(comment)
    db.session.commit()
    flash("Comment deleted.", "success")
    return redirect(url_for("main.post_detail", post_id=post_id) + "#comments")


@main_bp.route("/my-posts")
@login_required
def my_posts():
    posts = Post.query.filter_by(author_id=g.user.id).order_by(Post.created_at.desc()).all()
    return render_template("my_posts.html", posts=posts)


@main_bp.route("/profile")
@login_required
def profile():
    posts = Post.query.filter_by(author_id=g.user.id).order_by(Post.created_at.desc()).all()
    return render_template("profile.html", posts=posts)
