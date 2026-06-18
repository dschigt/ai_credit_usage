"""Small security helpers used by forms and sessions."""

from __future__ import annotations

import hmac
import secrets
from functools import wraps
from typing import Callable, TypeVar

from flask import redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash


F = TypeVar("F", bound=Callable[..., object])

class CSRFError(Exception):
    """Raised when a submitted form token does not match the session."""


def csrf_token() -> str:
    """Return the current CSRF token, creating one if needed."""
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


def validate_csrf() -> None:
    """Abort when the submitted CSRF token does not match the session."""
    expected = session.get("_csrf_token", "")
    submitted = request.form.get("_csrf_token", "")
    if not expected or not hmac.compare_digest(expected, submitted):
        raise CSRFError("Invalid CSRF token")


def login_required(view: F) -> F:
    """Require an authenticated session for a view."""

    @wraps(view)
    def wrapped(*args: object, **kwargs: object) -> object:
        if not session.get("user_email"):
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)

    return wrapped  # type: ignore[return-value]


def hash_password(password: str) -> str:
    return generate_password_hash(password)


def password_matches(password_hash: str, password: str) -> bool:
    if not password_hash:
        return False
    return check_password_hash(password_hash, password)

