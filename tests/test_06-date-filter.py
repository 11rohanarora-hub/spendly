"""Tests for spec 06: date filter on the profile page.

Fixed-date rows are inserted directly into a temp DB.

User 1 (viewer):
  2026-11-30 Food       10.00  Nov30 Lunch
  2026-12-01 Food       20.00  Dec01 Dinner
  2026-12-10 Transport  30.00  Dec10 Bus
  2026-12-15 Food       40.00  Dec15 Pizza
  2026-12-31 Bills     100.00  Dec31 Rent
  total 200.00, 5 rows, top category Bills
User 2 (other): 2026-12-10 Shopping 999.00 "OtherUser Secret"
"""
import re
import sqlite3
from pathlib import Path

import pytest

import app as app_module
from database import db

ALL_DESCS = ["Nov30 Lunch", "Dec01 Dinner", "Dec10 Bus", "Dec15 Pizza", "Dec31 Rent"]

USER1_ROWS = [
    ("2026-11-30", "Food", 10.00, "Nov30 Lunch"),
    ("2026-12-01", "Food", 20.00, "Dec01 Dinner"),
    ("2026-12-10", "Transport", 30.00, "Dec10 Bus"),
    ("2026-12-15", "Food", 40.00, "Dec15 Pizza"),
    ("2026-12-31", "Bills", 100.00, "Dec31 Rent"),
]


def _insert(path, user_id, rows):
    conn = sqlite3.connect(path)
    conn.executemany(
        "INSERT INTO expenses (user_id, amount, category, date, description) VALUES (?,?,?,?,?)",
        [(user_id, amt, cat, d, desc) for d, cat, amt, desc in rows],
    )
    conn.commit()
    conn.close()


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    path = str(tmp_path / "test.db")
    monkeypatch.setattr(db, "DB_PATH", path)
    db.init_db()
    conn = sqlite3.connect(path)
    conn.execute("INSERT INTO users (id, name, email, password_hash) VALUES (1,'Demo User','demo@spendly.com','x')")
    conn.execute("INSERT INTO users (id, name, email, password_hash) VALUES (2,'Other Person','other@spendly.com','x')")
    conn.commit()
    conn.close()
    _insert(path, 1, USER1_ROWS)
    _insert(path, 2, [("2026-12-10", "Shopping", 999.00, "OtherUser Secret")])
    return path


@pytest.fixture
def client(db_path):
    app_module.app.config.update(TESTING=True)
    return app_module.app.test_client()


@pytest.fixture
def logged_in(client):
    with client.session_transaction() as sess:
        sess["user_id"] = 1
    return client


def _html(client, query=""):
    resp = client.get("/profile" + query)
    assert resp.status_code == 200
    return resp.get_data(as_text=True)


def _stats(html):
    vals = re.findall(r'<span class="stat-value">(.*?)</span>', html, re.S)
    assert len(vals) == 3
    total, count, top = (v.strip() for v in vals)
    return total, count, top


def _present(html):
    return [d for d in ALL_DESCS if d in html]


def _breakdown(html):
    """Return {category: (total_text, percent_text)} from breakdown rows."""
    out = {}
    for row in re.findall(r'<div class="breakdown-row">(.*?)</progress>', html, re.S):
        name = re.search(r'<span class="badge badge--[^"]*">(.*?)</span>', row, re.S).group(1).strip()
        total = re.search(r"₹([\d.,]+)", row).group(1)
        pct = re.search(r"([\d.]+)%", row).group(1)
        out[name] = (total, float(pct))
    return out


# --- Auth ------------------------------------------------------------------

@pytest.mark.parametrize("query", [
    "?start=2026-12-01",
    "?end=2026-12-31",
    "?start=2026-12-01&end=2026-12-31",
    "?start=garbage",
])
def test_filtered_profile_requires_login(client, query):
    resp = client.get("/profile" + query)
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/login")


# --- Unfiltered behaviour ---------------------------------------------------

def test_no_params_shows_all_expenses_and_stats(logged_in):
    html = _html(logged_in)
    assert _stats(html) == ("₹200.00", "5", "Bills")
    assert _present(html) == ALL_DESCS
    assert "Showing" not in html
    assert 'class="filter-error"' not in html


def test_blank_params_mean_no_bounds(logged_in):
    html = _html(logged_in, "?start=&end=")
    assert _stats(html) == ("₹200.00", "5", "Bills")
    assert _present(html) == ALL_DESCS
    assert 'class="filter-error"' not in html


# --- Filter bar --------------------------------------------------------------

def test_filter_bar_has_inputs_apply_and_clear(logged_in):
    html = _html(logged_in)
    assert re.search(r'<form[^>]*method="get"[^>]*action="/profile"', html)
    assert re.search(r'<input[^>]*type="date"[^>]*name="start"', html)
    assert re.search(r'<input[^>]*type="date"[^>]*name="end"', html)
    assert "From" in html and "To" in html
    assert "Apply" in html
    assert re.search(r'<a href="/profile"[^>]*>\s*Clear\s*</a>', html)


def test_inputs_prefilled_and_range_label_shown(logged_in):
    html = _html(logged_in, "?start=2026-12-01&end=2026-12-16")
    assert re.search(r'name="start"[^>]*value="2026-12-01"', html)
    assert re.search(r'name="end"[^>]*value="2026-12-16"', html)
    assert "Showing" in html
    assert "01 Dec 2026" in html
    assert "16 Dec 2026" in html


def test_unfiltered_inputs_are_empty(logged_in):
    html = _html(logged_in)
    assert not re.search(r'name="start"[^>]*value="2', html)
    assert not re.search(r'name="end"[^>]*value="2', html)


def test_clear_link_target_returns_unfiltered_page(logged_in):
    _html(logged_in, "?start=2026-12-10")
    html = _html(logged_in)  # the Clear link points at plain /profile
    assert _present(html) == ALL_DESCS
    assert _stats(html)[1] == "5"


# --- Filtering semantics -----------------------------------------------------

def test_start_only_hides_earlier_expenses(logged_in):
    html = _html(logged_in, "?start=2026-12-10")
    assert _present(html) == ["Dec10 Bus", "Dec15 Pizza", "Dec31 Rent"]
    assert _stats(html) == ("₹170.00", "3", "Bills")


def test_end_only_hides_later_expenses(logged_in):
    html = _html(logged_in, "?end=2026-12-10")
    assert _present(html) == ["Nov30 Lunch", "Dec01 Dinner", "Dec10 Bus"]
    # Food and Transport tie at 30.00, so top category is not asserted
    assert _stats(html)[:2] == ("₹60.00", "3")


def test_both_bounds_are_inclusive(logged_in):
    html = _html(logged_in, "?start=2026-12-01&end=2026-12-15")
    assert _present(html) == ["Dec01 Dinner", "Dec10 Bus", "Dec15 Pizza"]


def test_single_day_range_returns_only_that_day(logged_in):
    html = _html(logged_in, "?start=2026-12-10&end=2026-12-10")
    assert _present(html) == ["Dec10 Bus"]
    assert _stats(html) == ("₹30.00", "1", "Transport")


def test_stats_reflect_only_filtered_expenses(logged_in):
    html = _html(logged_in, "?start=2026-12-01&end=2026-12-15")
    # Food 60, Transport 30 -> total 90, top Food (unfiltered top would be Bills)
    assert _stats(html) == ("₹90.00", "3", "Food")


def test_breakdown_uses_filtered_totals_and_percentages(logged_in):
    html = _html(logged_in, "?start=2026-12-01&end=2026-12-15")
    bd = _breakdown(html)
    assert set(bd) == {"Food", "Transport"}
    assert bd["Food"][0] == "60.00"
    assert bd["Transport"][0] == "30.00"
    assert bd["Food"][1] == pytest.approx(66.7, abs=0.5)
    assert bd["Transport"][1] == pytest.approx(33.3, abs=0.5)


def test_breakdown_unfiltered_percentages_use_full_total(logged_in):
    bd = _breakdown(_html(logged_in))
    assert bd["Bills"][1] == pytest.approx(50, abs=0.5)
    assert bd["Food"][1] == pytest.approx(35, abs=0.5)


def test_transaction_list_capped_at_ten_but_count_reflects_all(logged_in, db_path):
    rows = [(f"2026-12-{d:02d}", "Other", 1.00, f"Bulk{d:02d}") for d in range(1, 13)]
    _insert(db_path, 1, rows)
    html = _html(logged_in, "?start=2026-12-01&end=2026-12-12")
    shown = re.findall(r"Bulk\d\d", html)
    # 12 bulk rows + 3 others (Dec01 Dinner, Dec10 Bus) in range; only 10 rows shown
    assert len(re.findall(r'<td class="tx-amount">', html)) == 10
    assert len(shown) <= 10
    _, count, _ = _stats(html)
    assert count == "14"


def test_transaction_list_most_recent_first_within_filter(logged_in):
    html = _html(logged_in, "?start=2026-12-01&end=2026-12-15")
    assert html.index("Dec15 Pizza") < html.index("Dec10 Bus") < html.index("Dec01 Dinner")


# --- Empty range -------------------------------------------------------------

def test_range_with_no_expenses_shows_empty_state(logged_in):
    html = _html(logged_in, "?start=2025-01-01&end=2025-01-31")
    assert _stats(html) == ("₹0.00", "0", "—")
    assert _present(html) == []
    assert 'class="empty-state"' in html
    assert "No expenses found" in html
    assert 'class="breakdown-row"' not in html
    assert 'class="filter-error"' not in html


def test_user_with_no_expenses_at_all_does_not_crash(client, db_path):
    conn = sqlite3.connect(db_path)
    conn.execute("INSERT INTO users (id, name, email, password_hash) VALUES (3,'Empty','e@x.com','x')")
    conn.commit()
    conn.close()
    with client.session_transaction() as sess:
        sess["user_id"] = 3
    html = _html(client, "?start=2026-12-01")
    assert _stats(html) == ("₹0.00", "0", "—")


# --- Validation --------------------------------------------------------------

@pytest.mark.parametrize("query", [
    "?start=not-a-date",
    "?end=not-a-date",
    "?start=2026-13-01",
    "?start=2026-02-30",
    "?start=12/01/2026",
    "?start=2026-12-31&end=2026-12-01",
])
def test_invalid_input_shows_error_and_unfiltered_data(logged_in, query):
    html = _html(logged_in, query)
    assert 'class="filter-error"' in html
    err = re.search(r'<p class="filter-error"[^>]*>(.*?)</p>', html, re.S).group(1).strip()
    assert err
    assert _stats(html) == ("₹200.00", "5", "Bills")
    assert _present(html) == ALL_DESCS


@pytest.mark.parametrize("query", [
    "?start=%27%20OR%201%3D1%20--",
    "?end=%27%3B%20DROP%20TABLE%20expenses%3B%20--",
    "?start=2026-12-01%27%20OR%20%271%27%3D%271",
])
def test_sql_injection_attempt_is_rejected_without_leak(logged_in, db_path, query):
    html = _html(logged_in, query)
    assert 'class="filter-error"' in html
    assert "OtherUser Secret" not in html
    assert "999.00" not in html
    assert _stats(html) == ("₹200.00", "5", "Bills")
    conn = sqlite3.connect(db_path)
    assert conn.execute("SELECT COUNT(*) FROM expenses").fetchone()[0] == 6
    conn.close()


# --- Isolation / no side effects ---------------------------------------------

@pytest.mark.parametrize("query", [
    "",
    "?start=2026-12-10",
    "?end=2026-12-31",
    "?start=2026-12-10&end=2026-12-10",
    "?start=2026-01-01&end=2026-12-31",
])
def test_other_users_expenses_never_appear(logged_in, query):
    html = _html(logged_in, query)
    assert "OtherUser Secret" not in html
    assert "Shopping" not in html
    assert "999.00" not in html


def test_other_user_sees_only_own_data_with_filter(client):
    with client.session_transaction() as sess:
        sess["user_id"] = 2
    html = _html(client, "?start=2026-12-10&end=2026-12-10")
    assert "OtherUser Secret" in html
    assert _stats(html) == ("₹999.00", "1", "Shopping")
    assert _present(html) == []


def test_filtering_does_not_modify_database(logged_in, db_path):
    def snapshot():
        conn = sqlite3.connect(db_path)
        rows = conn.execute("SELECT * FROM expenses ORDER BY id").fetchall()
        conn.close()
        return rows

    before = snapshot()
    for q in ["?start=2026-12-10", "?end=2026-12-01", "?start=bad", "?start=2026-12-31&end=2026-12-01"]:
        _html(logged_in, q)
    assert snapshot() == before


# --- DB helper signatures (spec "Rules for implementation") -------------------

def test_helpers_accept_optional_start_end_and_default_to_unfiltered(db_path):
    assert len(db.get_user_expenses(1)) == 5
    assert len(db.get_user_expenses(1, limit=2)) == 2
    assert len(db.get_user_expenses(1, start="2026-12-10", end="2026-12-15")) == 2
    assert len(db.get_user_expenses(1, limit=None, start="2026-12-10")) == 3
    assert len(db.get_user_expenses(1, end="2026-12-01")) == 2

    all_stats = db.get_user_stats(1)
    assert all_stats["transaction_count"] == 5
    assert all_stats["total_spent"] == pytest.approx(200.0)
    f = db.get_user_stats(1, start="2026-12-01", end="2026-12-15")
    assert f["transaction_count"] == 3
    assert f["total_spent"] == pytest.approx(90.0)
    assert f["top_category"] == "Food"

    empty = db.get_user_stats(1, start="2030-01-01")
    assert empty["transaction_count"] == 0
    assert empty["total_spent"] == 0

    assert db.get_category_breakdown(1, start="2030-01-01") == []
    assert len(db.get_category_breakdown(1)) == 3
    assert len(db.get_category_breakdown(1, start="2026-12-01", end="2026-12-15")) == 2


def test_helpers_are_user_scoped_with_date_bounds(db_path):
    exp = db.get_user_expenses(1, start="2026-12-10", end="2026-12-10")
    assert [e["description"] for e in exp] == ["Dec10 Bus"]
    assert db.get_user_stats(1, start="2026-12-10", end="2026-12-10")["total_spent"] == pytest.approx(30.0)


# --- Static template checks ---------------------------------------------------

def test_profile_template_has_no_hex_or_inline_styles():
    src = (Path(app_module.app.root_path) / "templates" / "profile.html").read_text()
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", src)
    assert "style=" not in src


def test_app_py_has_no_hex_colours_or_inline_styles():
    src = (Path(app_module.app.root_path) / "app.py").read_text()
    assert not re.search(r"#[0-9a-fA-F]{6}\b", src)
    assert "style=" not in src
