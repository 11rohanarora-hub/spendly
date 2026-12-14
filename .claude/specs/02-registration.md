# Spec: Registration

## Overview
Turn the static `/register` page into a working sign-up flow. A visitor submits name, email and password; the server validates the input, hashes the password with werkzeug, creates a row in `users`, and redirects to the login page. This is the first feature that writes user-supplied data to the database, and it is the prerequisite for login/logout (Step 3) and everything behind authentication.

## Depends on
- Step 1 — Database setup (`users` table, `get_db()`, `init_db()`)

## Routes
- `GET /register` — render the registration form — public (already exists; unchanged behaviour)
- `POST /register` — validate form, create user, redirect to `/login` on success or re-render the form with an error — public

The existing `register()` view in `app.py` is extended to accept both methods. No new route functions are added.

## Database changes
No database changes. The existing `users` table (`id`, `name`, `email` UNIQUE, `password_hash`, `created_at`) already covers this feature. Duplicate emails are rejected by checking first and by catching `sqlite3.IntegrityError` on insert as a race-condition backstop.

## Templates
- **Create:** none
- **Modify:**
  - `templates/register.html` — use `url_for('register')` for the form action instead of the hardcoded `/register`; repopulate `name` and `email` inputs after a failed submit (never the password); keep the existing `{% if error %}` block; update the placeholder to match the 8-character minimum already shown.
  - `templates/login.html` — optionally display a success message (e.g. "Account created, please sign in") when redirected from registration, using the same alert styling as `.auth-error` or a new CSS-variable-based class.

## Files to change
- `app.py` — import `request`, `redirect`, `url_for`; accept `GET` and `POST` on `/register`; add validation and insert logic
- `templates/register.html` — as described above
- `templates/login.html` — success message (only if the flash/query-param approach is used)
- `static/css/style.css` — only if a success-message style is added; must use existing CSS variables

## Files to create
None.

## New dependencies
No new dependencies.

## Rules for implementation
- No SQLAlchemy or ORMs
- Parameterised queries only — no string formatting in SQL
- Passwords hashed with werkzeug (`generate_password_hash`); never store or log plaintext
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- Use `url_for(...)` for links, form actions and redirects
- Use `get_db()` from `database/db.py`; close the connection in a `finally` block
- Validation (server-side, in this order):
  - `name`: required, trimmed, non-empty
  - `email`: required, trimmed, lowercased, must contain `@` with a non-empty local and domain part
  - `password`: required, at least 8 characters
  - email must not already exist in `users`
- On any validation error, return HTTP 400 and re-render `register.html` with a clear `error` message; do not create a user
- Do not reveal whether an email exists beyond the generic "already registered" message needed for sign-up
- If flash messages are used, set `app.secret_key` (read from an environment variable with a dev fallback); otherwise pass the success state via query string
- Do not log the user in on registration — that belongs to Step 3
- Do not implement `/login` POST handling in this step

## Definition of done
- [ ] `GET /register` renders the form with name, email and password fields
- [ ] Submitting valid details creates exactly one new row in `users` with a hashed password (`password_hash` is not the plaintext and starts with a werkzeug hash prefix such as `scrypt:` or `pbkdf2:`)
- [ ] After a successful submit the browser is redirected to `/login`
- [ ] Submitting an email that already exists (e.g. `demo@spendly.com`) shows an error and does not add a row
- [ ] Email comparison is case-insensitive: `Demo@Spendly.com` is rejected as a duplicate
- [ ] Submitting an empty name, an invalid email, or a password shorter than 8 characters shows a specific error and does not add a row
- [ ] After a failed submit, name and email are pre-filled and the password field is empty
- [ ] `created_at` is populated for the new user
- [ ] App starts without errors and the existing `/`, `/login`, `/terms`, `/privacy` pages still render
- [ ] No hardcoded hex colours were added, and all SQL uses `?` placeholders
