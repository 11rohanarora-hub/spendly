import re

import pytest

import app as app_module
from database import db


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "test.db"))
    db.init_db()
    conn = db.get_db()
    conn.execute("INSERT INTO users (name, email, password_hash) VALUES ('A', 'a@x.com', 'h')")
    conn.execute("INSERT INTO users (name, email, password_hash) VALUES ('B', 'b@x.com', 'h')")
    rows = [
        (1, 10.0, "Food", "2026-01-05", "jan-early"),
        (1, 20.0, "Food", "2026-01-15", "jan-mid"),
        (1, 40.0, "Bills", "2026-02-10", "feb-row"),
        (1, 80.0, "Health", "2026-03-01", "mar-row"),
        (2, 999.0, "Shopping", "2026-01-15", "other-user"),
    ]
    conn.executemany(
        "INSERT INTO expenses (user_id, amount, category, date, description) VALUES (?,?,?,?,?)",
        rows,
    )
    conn.commit()
    conn.close()
    app_module.app.config.update(TESTING=True)
    c = app_module.app.test_client()
    with c.session_transaction() as sess:
        sess["user_id"] = 1
    return c


def _get(client, qs=""):
    resp = client.get("/profile" + qs)
    return resp, resp.get_data(as_text=True)


def _total(html):
    return re.search(r"Total spent</span>\s*<span class=\"stat-value\">₹([\d.]+)", html).group(1)


def test_requires_login():
    c = app_module.app.test_client()
    resp = c.get("/profile?start=2026-01-01")
    assert resp.status_code == 302 and resp.headers["Location"].endswith("/login")


def test_no_filter_shows_everything(client):
    resp, html = _get(client)
    assert resp.status_code == 200
    assert _total(html) == "150.00"
    assert "Showing" not in html


def test_filter_bar_present(client):
    _, html = _get(client)
    assert 'name="start"' in html and 'name="end"' in html
    assert ">Apply<" in html and ">Clear<" in html


def test_start_only(client):
    _, html = _get(client, "?start=2026-02-01")
    assert _total(html) == "120.00"
    assert "jan-mid" not in html and "feb-row" in html


def test_end_only(client):
    _, html = _get(client, "?end=2026-01-31")
    assert _total(html) == "30.00"
    assert "mar-row" not in html


def test_both_bounds_inclusive(client):
    _, html = _get(client, "?start=2026-01-15&end=2026-02-10")
    assert _total(html) == "60.00"
    assert "jan-mid" in html and "feb-row" in html and "jan-early" not in html


def test_stats_and_breakdown_follow_filter(client):
    _, html = _get(client, "?start=2026-02-01&end=2026-03-31")
    assert "Bills" in html and "Health" in html
    assert "badge--food" not in html
    assert "· 33%" in html and "· 67%" in html


def test_inputs_prefilled_and_label_shown(client):
    _, html = _get(client, "?start=2026-01-15&end=2026-02-10")
    assert 'value="2026-01-15"' in html and 'value="2026-02-10"' in html
    assert "Showing 15 Jan 2026" in html


def test_empty_range(client):
    resp, html = _get(client, "?start=2030-01-01&end=2030-12-31")
    assert resp.status_code == 200
    assert _total(html) == "0.00"
    assert "No expenses found in this date range" in html


@pytest.mark.parametrize("qs", [
    "?start=not-a-date",
    "?start=2026-03-01&end=2026-01-01",
    "?start=' OR 1=1 --",
    "?end=2026-13-45",
])
def test_invalid_input_falls_back_unfiltered(client, qs):
    resp, html = _get(client, qs)
    assert resp.status_code == 200
    assert 'class="filter-error"' in html
    assert _total(html) == "150.00"


def test_other_users_rows_never_leak(client):
    _, html = _get(client, "?start=2026-01-01&end=2026-01-31")
    assert "other-user" not in html and "999" not in html


def test_helpers_accept_bounds():
    # defaults unchanged, bounds optional
    assert db.get_user_expenses.__defaults__ == (None, None, None)
    assert db.get_user_stats.__defaults__ == (None, None)
    assert db.get_category_breakdown.__defaults__ == (None, None)
