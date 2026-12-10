from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
from flask import current_app, request, jsonify, g

from .extensions import db
from .models import User


def issue_token(user):
    now = datetime.now(timezone.utc)

    return jwt.encode(
        {
            "sub": str(user.id),
            "role": user.role,
            "iat": now,
            "exp": now + timedelta(hours=1)
        },
        current_app.config["JWT_SECRET_KEY"],
        algorithm="HS256"
    )


def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        parts = header.split()

        if len(parts) != 2 or parts[0].lower() != "bearer":
            return jsonify(
                code="unauthorized",
                message="Bearer token required"
            ), 401

        try:
            payload = jwt.decode(
                parts[1],
                current_app.config["JWT_SECRET_KEY"],
                algorithms=["HS256"],
                options={"require": ["sub", "exp", "iat"]}
            )

            user = db.session.get(User, int(payload["sub"]))

        except (jwt.InvalidTokenError, ValueError, TypeError):
            return jsonify(
                code="invalid_token",
                message="Invalid or expired token"
            ), 401

        if user is None:
            return jsonify(
                code="unauthorized",
                message="User not found"
            ), 401

        g.current_user = user
        return function(*args, **kwargs)

    return wrapper
