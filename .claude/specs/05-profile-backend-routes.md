# Spec: Profile Backend Routes

## Overview
This feature replaces the hardcoded data in the `/profile` view with real queries against the SQLite database. The Step 4 design already defines the template contract (`user`, `stats`, `expenses`, `categories`); this step swaps the static dicts for data computed from the logged-in user's rows in `users` and `expenses`, without changing the template's expected shapes. Query logic lives in new helper functions in `database/db.py` so the route stays thin and the helpers are testable on their own.

## Depends on
- Step 1: Database setup (`users` and `expenses` tables, `get_db()`, `seed_db()`)
- Step 2: Registration (real user accounts exist)
- Step 3: Login + Logout (`session["user_id"]` is set; `/profile` is protected)
- Step 4: Profile page design (`templates/profile.html` and its context contract)

## Routes
- `GET /profile` — render the profile page with real data for the logged-in user — logged-in only (redirect to `/login` if not authenticated, or if the session user no longer exists in the DB)

No other new routes.

## Database changes
No database changes. The existing `users` and `expenses` tables are sufficient. Dates are stored as ISO `YYYY-MM-DD` text, so sorting and grouping work on the raw column.

## Templates
- **Create:** none
- **Modify:** none expected. `templates/profile.html` must keep working unchanged. If an empty state is added (no expenses yet), it is the only permitted template change: a short message inside the existing sections, using existing CSS classes or new ones in `static/css/style.css` that use CSS variables.

## Files to change
- `database/db.py` — add query helper functions (below)
- `app.py` — rewrite the `/profile` view to call the helpers; remove the hardcoded dicts and the "Step 5" comment
- `static/css/style.css` — only if an empty-state style is added

## Files to create
None. (Tests, if added, go in `tests/test_profile.py`.)

## New dependencies
No new dependencies.

## Rules for implementation
- No SQLAlchemy or ORMs — raw `sqlite3` via `get_db()`
- Parameterised queries only — never string-format SQL
- Passwords hashed with werkzeug (no auth changes in this step)
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- No inline styles
- Every query must be scoped by `user_id = ?` using `session["user_id"]`. A user must never see another user's expenses
- Close connections in `finally`, matching the existing pattern in `app.py`
- Add these helpers to `database/db.py`, each opening and closing its own connection:
  - `get_user_by_id(user_id)` — returns `id, name, email, created_at` or `None`
  - `get_user_expenses(user_id, limit=None)` — expenses ordered by `date DESC, id DESC`
  - `get_user_stats(user_id)` — total spent, transaction count, top category by total (all-time)
  - `get_category_breakdown(user_id)` — per-category totals ordered by total descending
- The route must pass the same context keys and shapes the template already uses:
  - `user`: `name`, `email`, `initials` (first letters of up to two name words, uppercased), `member_since` (formatted `"Month YYYY"` from `created_at`)
  - `stats`: `total_spent` (float, 0.0 if none), `transaction_count` (int), `top_category` (string, `"—"` if none)
  - `expenses`: list of dicts with `date` (formatted `"DD Mon YYYY"`), `description`, `category`, `slug`, `amount`. Show the most recent 10 on the page
  - `categories`: list of dicts with `name`, `slug`, `total`, `percent`. `percent` is an integer rounded from `total / total_spent * 100`, and percents are not required to sum to exactly 100
- `slug` is the lowercase category name (matches the existing `badge--<slug>` CSS classes). Categories outside the known list fall back to the `other` slug
- A user with zero expenses must get HTTP 200 with zeros and empty lists, with no division by zero
- If `session["user_id"]` points to a missing user, clear the session and redirect to `/login`
- Do not rename or restructure the template context. Do not add new routes

## Definition of done
- [ ] Visiting `/profile` while logged out redirects to `/login`
- [ ] Logging in as the seeded user (`demo@spendly.com` / `demo123`) and visiting `/profile` returns HTTP 200
- [ ] The user card shows the real name, email and "Member since" month and year from the database, not "Demo User" hardcoded
- [ ] Total spent equals the sum of the seeded expenses (`354.89`) and the transaction count equals `8`
- [ ] Top category matches the category with the highest total (`Bills` for the seed data)
- [ ] The transaction table lists the user's real expenses, newest first, with formatted dates and category badges
- [ ] The category breakdown lists real per-category totals, highest first, with percentages that match the totals
- [ ] A newly registered user with no expenses sees `/profile` with HTTP 200, `0.00` total, `0` transactions, and no errors or empty-table crash
- [ ] Adding an expense row directly to the DB for one user does not change another user's `/profile`
- [ ] Deleting the logged-in user's row and reloading `/profile` redirects to `/login`
- [ ] No hardcoded expense data or hex colour values remain in `app.py` or `profile.html`
