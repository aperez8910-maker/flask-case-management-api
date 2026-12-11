from flask import Blueprint, jsonify, request, g
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import select, text, func
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from ..extensions import db
from ..models import User, Case
from ..auth import issue_token, login_required


cases_bp = Blueprint("cases", __name__)


def error(code, message, status):
    return jsonify(code=code, message=message), status


def json_body():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


@cases_bp.get("/health")
def health():
    try:
        db.session.execute(text("SELECT 1"))
        return jsonify(status="ok", database="connected"), 200
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify(status="unavailable"), 503


@cases_bp.post("/register")
def register():
    data = json_body()

    username = data.get("username")
    email = data.get("email")
    password = data.get("password")

    if not all(isinstance(v, str) for v in (
        username, email, password
    )):
        return error("validation_error", "Invalid registration", 400)

    username = username.strip()
    email = email.strip().lower()

    if not (
        3 <= len(username) <= 80
        and 3 <= len(email) <= 255
        and "@" in email
        and 12 <= len(password) <= 128
    ):
        return error("validation_error", "Invalid registration", 400)

    user = User(
        username=username,
        email=email,
        password_hash=generate_password_hash(password),
        role="user"
    )

    db.session.add(user)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error("conflict", "Username or email already exists", 409)

    return jsonify(id=user.id, username=user.username), 201


@cases_bp.post("/login")
def login():
    data = json_body()

    username = data.get("username")
    password = data.get("password")

    if not isinstance(username, str) or not isinstance(password, str):
        return error("validation_error", "Invalid credentials", 400)

    user = db.session.execute(
        select(User).where(User.username == username)
    ).scalar_one_or_none()

    if user is None or not check_password_hash(
        user.password_hash, password
    ):
        return error("unauthorized", "Invalid credentials", 401)

    return jsonify(access_token=issue_token(user)), 200


@cases_bp.get("/users/me")
@login_required
def current_user():
    user = g.current_user

    return jsonify(
        id=user.id,
        username=user.username,
        email=user.email,
        role=user.role
    ), 200


@cases_bp.get("/cases", strict_slashes=False)
@login_required
def list_cases():
    try:
        page = int(request.args.get("page", 1))
        per_page = int(request.args.get("per_page", 20))
    except (ValueError, TypeError):
        return error("validation_error", "Invalid pagination", 400)

    if page < 1 or not 1 <= per_page <= 50:
        return error(
            "validation_error",
            "page must be positive and per_page must be 1-50",
            400
        )

    query = select(Case).where(
        Case.owner_id == g.current_user.id
    ).order_by(Case.id)

    result = db.paginate(
        query,
        page=page,
        per_page=per_page,
        error_out=False
    )

    return jsonify(
        data=[record.to_dict() for record in result.items],
        page=result.page,
        per_page=result.per_page,
        total=result.total,
        pages=result.pages
    ), 200


@cases_bp.post("/cases", strict_slashes=False)
@login_required
def create_case():
    data = json_body()
    title = data.get("title")
    description = data.get("description", "")
    status = data.get("status", "open")

    if not isinstance(title, str) or not 1 <= len(title.strip()) <= 200:
        return error("validation_error", "Valid title required", 400)

    if not isinstance(description, str) or len(description) > 10000:
        return error("validation_error", "Invalid description", 400)

    if status not in ("open", "in_progress", "closed"):
        return error("validation_error", "Invalid status", 400)

    record = Case(
        owner_id=g.current_user.id,
        title=title.strip(),
        description=description,
        status=status
    )

    db.session.add(record)
    db.session.commit()

    return jsonify(record.to_dict()), 201


@cases_bp.get("/cases/<int:case_id>")
@login_required
def get_case(case_id):
    record = db.session.get(Case, case_id)

    if record is None or record.owner_id != g.current_user.id:
        return error("not_found", "Case not found", 404)

    return jsonify(record.to_dict()), 200


@cases_bp.delete("/cases/<int:case_id>")
@login_required
def delete_case(case_id):
    record = db.session.get(Case, case_id)

    if record is None or record.owner_id != g.current_user.id:
        return error("not_found", "Case not found", 404)

    db.session.delete(record)
    db.session.commit()

    return "", 204


@cases_bp.patch("/cases/<int:case_id>")
@login_required
def update_case(case_id):
    record = db.session.get(Case, case_id)

    if record is None or record.owner_id != g.current_user.id:
        return error("not_found", "Case not found", 404)

    data = json_body()
    allowed = {"title", "description", "status"}

    if not data or set(data) - allowed:
        return error("validation_error", "Invalid update fields", 400)

    if "title" in data:
        title = data["title"]
        if not isinstance(title, str) or not 1 <= len(title.strip()) <= 200:
            return error("validation_error", "Valid title required", 400)

    if "description" in data:
        description = data["description"]
        if not isinstance(description, str) or len(description) > 10000:
            return error("validation_error", "Invalid description", 400)

    if "status" in data:
        if data["status"] not in ("open", "in_progress", "closed"):
            return error("validation_error", "Invalid status", 400)

    for field, value in data.items():
        setattr(record, field, value.strip() if field == "title" else value)

    db.session.commit()
    return jsonify(record.to_dict()), 200


@cases_bp.patch("/users/me")
@login_required
def update_profile():
    user = g.current_user
    data = json_body()

    if not data or set(data) - {"username", "email"}:
        return error("validation_error", "Invalid profile fields", 400)

    if "username" in data:
        username = data["username"]
        if not isinstance(username, str) or not 3 <= len(username.strip()) <= 80:
            return error("validation_error", "Invalid username", 400)
        user.username = username.strip()

    if "email" in data:
        email = data["email"]
        if not isinstance(email, str) or not 3 <= len(email.strip()) <= 255 or "@" not in email:
            return error("validation_error", "Invalid email", 400)
        user.email = email.strip().lower()

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error("conflict", "Username or email already exists", 409)

    return jsonify(
        id=user.id,
        username=user.username,
        email=user.email,
        role=user.role
    ), 200


@cases_bp.get("/admin/stats")
@login_required
def admin_stats():
    if g.current_user.role != "admin":
        return error("forbidden", "Administrator access required", 403)

    return jsonify(
        users=db.session.scalar(
            select(func.count()).select_from(User)
        ),
        cases=db.session.scalar(
            select(func.count()).select_from(Case)
        )
    ), 200
