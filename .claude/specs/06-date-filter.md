# Spec: Date Filter For Profile Page

## Overview
This feature adds a date-range filter to the profile page. A logged-in user picks a "From" and/or "To" date and the page re-renders with the summary stats, transaction history and category breakdown all restricted to expenses inside that range. The filter is state carried in the URL query string (`/profile?start=YYYY-MM-DD&end=YYYY-MM-DD`), so filtered views are bookmarkable and the feature needs no new routes or tables. It builds on Step 5, which connected the profile page to real data, by letting users answer "how much did I spend in this period?".

## Depends on
- Step 1: Database setup (`expenses.date` stored as ISO `YYYY-MM-DD` text)
- Step 3: Login + Logout (`session["user_id"]`, `/profile` is protected)
- Step 4: Profile page design (`templates/profile.html`, existing CSS classes)
- Step 5: Profile backend routes (`get_user_expenses`, `get_user_stats`, `get_category_breakdown`)

## Routes
No new routes.

`GET /profile` is extended with two optional query parameters — logged-in only (unchanged):
- `start` — inclusive lower bound, `YYYY-MM-DD`
- `end` — inclusive upper bound, `YYYY-MM-DD`

Either, both or neither may be supplied. With neither, behaviour is identical to Step 5.

## Database changes
No database changes. `expenses.date` is ISO text, so `date >= ?` and `date <= ?` compare correctly as strings.

## Templates
- **Create:** none
- **Modify:** `templates/profile.html`
  - Add a filter bar (a `<form method="get" action="{{ url_for('profile') }}">`) above the stat grid with a "From" date input, a "To" date input, an "Apply" submit button, and a "Clear" link to `url_for('profile')`. Inputs are pre-filled from the active filter
  - Show a short label of the active range (e.g. "Showing 01 Dec 2026 – 16 Dec 2026") when a filter is applied
  - Show an inline error message when the submitted dates are invalid or `start` is after `end`
  - Show an empty-state row/message when a filter matches no expenses

## Files to change
- `database/db.py` — add optional `start` / `end` parameters to `get_user_expenses`, `get_user_stats` and `get_category_breakdown`
- `app.py` — read and validate `start` / `end` in `profile()`, pass them to the helpers, pass `filter` context to the template
- `templates/profile.html` — filter bar, active-range label, error and empty states
- `static/css/style.css` — styles for the filter bar, error text and empty state, using CSS variables only
- `tests/test_profile.py` — add filter cases (or put them in `tests/test_date_filter.py`)

## Files to create
None required. (New tests may go in `tests/test_date_filter.py`.)

## New dependencies
No new dependencies.

## Rules for implementation
- No SQLAlchemy or ORMs — raw `sqlite3` via `get_db()`
- Parameterised queries only — build the `WHERE` clause from fixed fragments (`AND date >= ?`, `AND date <= ?`) and pass values as parameters; never format user input into SQL
- Passwords hashed with werkzeug (no auth changes in this step)
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- No inline styles
- Every query stays scoped by `user_id = ?`; the date bounds are additional `AND` conditions, never a replacement
- Close connections in `finally`, matching the existing pattern
- The new helper parameters are keyword-style and default to `None`, so existing callers and tests keep working unchanged: `get_user_expenses(user_id, limit=None, start=None, end=None)`, `get_user_stats(user_id, start=None, end=None)`, `get_category_breakdown(user_id, start=None, end=None)`
- Validate `start` / `end` in the route with `datetime.strptime(value, "%Y-%m-%d")`. A blank value means "no bound". An unparseable value, or `start > end`, must not crash: render the page with HTTP 200, show the error message, and fall back to the unfiltered data
- The filter applies to all three sections (stats, transaction list, category breakdown) so the page is consistent. `percent` in the breakdown is computed against the filtered total, with no division by zero when the range is empty
- The transaction list keeps its existing cap of the 10 most recent matching rows; `stats.transaction_count` reflects all matching rows, not just the 10 shown
- A filter that matches nothing returns HTTP 200 with `0.00`, `0`, `—` and empty lists
- Do not rename or restructure the existing template context keys; add a single new `filter` dict (`start`, `end`, `active`, `error`) alongside them
- Do not add new routes or change auth behaviour (logged-out users are still redirected to `/login`)

## Definition of done
- [ ] Logged out, `/profile?start=2026-12-01` redirects to `/login`
- [ ] Logged in as `demo@spendly.com` / `demo123`, `/profile` with no parameters looks and behaves exactly as before (total `354.89`, `8` transactions)
- [ ] The filter bar shows "From" and "To" date inputs, an "Apply" button and a "Clear" link
- [ ] Setting only "From" to a date mid-month hides expenses before that date, and stats and breakdown update to match
- [ ] Setting only "To" hides expenses after that date
- [ ] Setting both bounds shows only expenses inside the range, and both boundary dates are included
- [ ] Total spent, transaction count and top category reflect only the filtered expenses
- [ ] Category breakdown totals and percentages are computed from the filtered expenses only
- [ ] The date inputs stay pre-filled with the applied range after submitting, and the active-range label is shown
- [ ] Clicking "Clear" returns to the unfiltered page
- [ ] A range with no expenses returns HTTP 200 with `0.00`, `0`, an empty-state message and no errors
- [ ] `/profile?start=not-a-date` and `/profile?start=2026-12-31&end=2026-12-01` return HTTP 200, show an error message and display unfiltered data
- [ ] A SQL-injection attempt such as `/profile?start=' OR 1=1 --` does not error or leak data (rejected by validation)
- [ ] Another user's expenses never appear in the filtered results
- [ ] No hardcoded hex colour values or inline styles are added to `profile.html` or `app.py`
- [ ] `pytest` passes, including the existing profile tests
