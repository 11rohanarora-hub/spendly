import os
import sqlite3
from datetime import datetime

from flask import Flask, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from database.db import (
    CATEGORIES,
    get_category_breakdown,
    get_db,
    get_user_by_id,
    get_user_expenses,
    get_user_stats,
    init_db,
    seed_db,
)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-secret-change-me")

with app.app_context():
    init_db()
    seed_db()


# ------------------------------------------------------------------ #
# Routes                                                              #
# ------------------------------------------------------------------ #

@app.context_processor
def inject_current_user():
    user_id = session.get("user_id")
    if not user_id:
        return {"current_user": None}
    conn = get_db()
    try:
        user = conn.execute("SELECT id, name FROM users WHERE id = ?", (user_id,)).fetchone()
    finally:
        conn.close()
    if user is None:
        session.clear()
    return {"current_user": user}


@app.route("/")
def landing():
    return render_template("landing.html")


def _valid_email(email):
    local, sep, domain = email.partition("@")
    return bool(sep and local and "@" not in domain and "." in domain
                and not domain.startswith(".") and not domain.endswith("."))


def _initials(name):
    return "".join(w[0] for w in name.split()[:2]).upper() or "?"


def _slug(category):
    return category.lower() if category in CATEGORIES else "other"


def _format_date(value, fmt):
    """Format an ISO date or datetime string from SQLite; fall back to the raw value."""
    for parse in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, parse).strftime(fmt)
        except (TypeError, ValueError):
            continue
    return value or ""


def _parse_date(value):
    """Return an ISO date string for `value`, None if blank; raise ValueError if invalid."""
    value = (value or "").strip()
    if not value:
        return None
    return datetime.strptime(value, "%Y-%m-%d").date().isoformat()


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("register.html")

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    error = None
    if not name:
        error = "Please enter your name."
    elif not _valid_email(email):
        error = "Please enter a valid email address."
    elif len(password) < 8:
        error = "Password must be at least 8 characters."

    if error is None:
        conn = get_db()
        try:
            if conn.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone():
                error = "An account with this email already exists."
            else:
                conn.execute(
                    "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                    (name, email, generate_password_hash(password)),
                )
                conn.commit()
        except sqlite3.IntegrityError:
            error = "An account with this email already exists."
        finally:
            conn.close()

    if error:
        return render_template("register.html", error=error, name=name, email=email), 400
    return redirect(url_for("login", registered=1))


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("profile"))

    if request.method == "GET":
        return render_template("login.html", registered=request.args.get("registered") == "1")

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    if not email or not password:
        return render_template("login.html", error="Please enter your email and password.", email=email), 401

    conn = get_db()
    try:
        user = conn.execute(
            "SELECT id, password_hash FROM users WHERE email = ?", (email,)
        ).fetchone()
    finally:
        conn.close()

    if user is None or not check_password_hash(user["password_hash"], password):
        return render_template("login.html", error="Invalid email or password.", email=email), 401

    session.clear()
    session["user_id"] = user["id"]
    return redirect(url_for("profile"))


@app.route("/terms")
def terms():
    return render_template("terms.html")


@app.route("/privacy")
def privacy():
    return render_template("privacy.html")


# ------------------------------------------------------------------ #
# Placeholder routes — students will implement these                  #
# ------------------------------------------------------------------ #

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("landing"))


@app.route("/profile")
def profile():
    user_id = session.get("user_id")
    if not user_id:
        return redirect(url_for("login"))

    db_user = get_user_by_id(user_id)
    if db_user is None:
        session.clear()
        return redirect(url_for("login"))

    start = end = error = None
    try:
        start = _parse_date(request.args.get("start"))
        end = _parse_date(request.args.get("end"))
        if start and end and start > end:
            raise ValueError("start after end")
    except ValueError:
        start = end = None
        error = "Please enter valid dates, with the start date on or before the end date."

    if start and end:
        label = f"{_format_date(start, '%d %b %Y')} \u2013 {_format_date(end, '%d %b %Y')}"
    elif start:
        label = f"from {_format_date(start, '%d %b %Y')}"
    elif end:
        label = f"up to {_format_date(end, '%d %b %Y')}"
    else:
        label = ""
    date_filter = {
        "start": start or "",
        "end": end or "",
        "active": bool(start or end),
        "error": error,
        "label": label,
    }

    db_stats = get_user_stats(user_id, start=start, end=end)
    total_spent = db_stats["total_spent"]

    user = {
        "name": db_user["name"],
        "email": db_user["email"],
        "initials": _initials(db_user["name"]),
        "member_since": _format_date(db_user["created_at"], "%B %Y"),
    }
    stats = {
        "total_spent": total_spent,
        "transaction_count": db_stats["transaction_count"],
        "top_category": db_stats["top_category"] or "\u2014",
    }
    expenses = [
        {
            "date": _format_date(e["date"], "%d %b %Y"),
            "description": e["description"] or "",
            "category": e["category"],
            "slug": _slug(e["category"]),
            "amount": e["amount"],
        }
        for e in get_user_expenses(user_id, limit=10, start=start, end=end)
    ]
    categories = [
        {
            "name": c["category"],
            "slug": _slug(c["category"]),
            "total": c["total"],
            "percent": round(c["total"] / total_spent * 100) if total_spent else 0,
        }
        for c in get_category_breakdown(user_id, start=start, end=end)
    ]
    return render_template(
        "profile.html",
        user=user,
        stats=stats,
        expenses=expenses,
        categories=categories,
        filter=date_filter,
    )


@app.route("/expenses/add")
def add_expense():
    return "Add expense — coming in Step 7"


@app.route("/expenses/<int:id>/edit")
def edit_expense(id):
    return "Edit expense — coming in Step 8"


@app.route("/expenses/<int:id>/delete")
def delete_expense(id):
    return "Delete expense — coming in Step 9"


if __name__ == "__main__":
    app.run(debug=True, port=5001)
