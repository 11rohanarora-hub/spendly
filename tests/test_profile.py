import re
from pathlib import Path

import pytest

import app as app_module
from database import db


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "test.db"))
    db.init_db()
    db.seed_db()
    app_module.app.config.update(TESTING=True)
    return app_module.app.test_client()


def _login(client):
    with client.session_transaction() as sess:
        sess["user_id"] = 1


def test_profile_requires_login(client):
    resp = client.get("/profile")
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/login")


def test_profile_renders_all_sections(client):
    _login(client)
    resp = client.get("/profile")
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert "demo@spendly.com" in html
    assert html.count('class="stat-card"') >= 3
    assert html.count('class="badge badge--') >= 3 + 3  # table rows + breakdown rows
    assert len(re.findall(r"<tr>", html)) >= 4  # header + >=3 rows
    assert html.count('class="breakdown-row"') >= 3
    assert "Sign out" in html


def test_profile_template_has_no_hex_or_inline_styles():
    src = (Path(app_module.app.root_path) / "templates" / "profile.html").read_text()
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", src)
    assert "style=" not in src


def test_login_redirects_to_profile(client):
    resp = client.post("/login", data={"email": "demo@spendly.com", "password": "demo123"})
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/profile")


def test_logged_in_user_visiting_login_goes_to_profile(client):
    _login(client)
    resp = client.get("/login")
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/profile")


def test_navbar_links_to_profile_when_logged_in(client):
    _login(client)
    html = client.get("/profile").get_data(as_text=True)
    assert 'href="/profile" class="nav-user"' in html


def test_every_category_badge_has_css_rule(client):
    _login(client)
    html = client.get("/profile").get_data(as_text=True)
    css = (Path(app_module.app.root_path) / "static" / "css" / "style.css").read_text()
    for slug in set(re.findall(r"badge--(\w+)", html)):
        assert f".badge--{slug}" in css


# ------------------------------------------------------------------ #
# Step 5 — real data from the database                                #
# ------------------------------------------------------------------ #

def _add_user(email="other@example.com", name="Other Person"):
    conn = db.get_db()
    try:
        cur = conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            (name, email, "x"),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def _add_expense(user_id, amount, category, date="2026-01-01", description="Test"):
    conn = db.get_db()
    try:
        conn.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, amount, category, date, description),
        )
        conn.commit()
    finally:
        conn.close()


def test_profile_shows_real_seeded_data(client):
    _login(client)
    html = client.get("/profile").get_data(as_text=True)
    assert "Demo User" in html
    assert "demo@spendly.com" in html
    assert "₹354.89" in html
    assert "Bills" in html
    assert "Electricity" in html


def test_profile_expenses_newest_first(client):
    _login(client)
    _add_expense(1, 5.0, "Food", date="2099-01-01", description="Future snack")
    html = client.get("/profile").get_data(as_text=True)
    assert html.index("Future snack") < html.index("Electricity")


def test_profile_empty_user(client):
    uid = _add_user()
    with client.session_transaction() as sess:
        sess["user_id"] = uid
    resp = client.get("/profile")
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert "₹0.00" in html
    assert "—" in html
    assert 'class="breakdown-row"' not in html


def test_profile_isolated_between_users(client):
    uid = _add_user()
    _add_expense(uid, 999.0, "Shopping", description="Secret purchase")
    _login(client)
    html = client.get("/profile").get_data(as_text=True)
    assert "Secret purchase" not in html
    assert "₹354.89" in html


def test_profile_deleted_user_redirects_to_login(client):
    uid = _add_user()
    with client.session_transaction() as sess:
        sess["user_id"] = uid
    conn = db.get_db()
    conn.execute("DELETE FROM users WHERE id = ?", (uid,))
    conn.commit()
    conn.close()
    resp = client.get("/profile")
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/login")
    with client.session_transaction() as sess:
        assert "user_id" not in sess


def test_profile_unknown_category_uses_other_badge(client):
    uid = _add_user()
    _add_expense(uid, 10.0, "Weird")
    with client.session_transaction() as sess:
        sess["user_id"] = uid
    html = client.get("/profile").get_data(as_text=True)
    assert "badge--other" in html
    assert "Weird" in html


def test_db_helpers_seeded_values(client):
    stats = db.get_user_stats(1)
    assert stats["transaction_count"] == 8
    assert stats["total_spent"] == pytest.approx(354.89)
    assert stats["top_category"] == "Bills"
    breakdown = db.get_category_breakdown(1)
    assert breakdown[0]["category"] == "Bills"
    assert sum(c["total"] for c in breakdown) == pytest.approx(354.89)
    assert db.get_user_by_id(999) is None
    assert len(db.get_user_expenses(1, limit=3)) == 3
