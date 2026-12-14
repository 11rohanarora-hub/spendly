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
