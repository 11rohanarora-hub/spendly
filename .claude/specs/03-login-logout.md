# Spec: Login and Logout

## Overview
Make `/login` a working sign-in flow and replace the `/logout` stub. A visitor submits email and password; the server looks up the user, verifies the password against the werkzeug hash, stores the user's id in the Flask session, and redirects to the home page (`/`), where the navbar now shows the signed-in user and a Sign out button. Logout clears the session and returns to the home page. This is the step that gives Spendly a notion of "who is the current user", which every later feature (profile, add/edit/delete expenses) depends on. The navbar also becomes session-aware.

## Depends on
- Step 1 — Database setup (`users` table, `get_db()`)
- Step 2 — Registration (users can be created; `/login?registered=1` success banner already exists)

## Routes
- `GET /login` — render the sign-in form — public (exists; if already logged in, redirect to `/`)
- `POST /login` — validate credentials, start session, redirect to `/` on success or re-render the form with an error (HTTP 401) — public
- `GET /logout` — clear the session and redirect to `/` — public (safe to call when not logged in)

The existing `login()` and `logout()` views in `app.py` are extended/replaced in place. No new route functions are added. `/profile` remains a stub (Step 4) and is not linked from the navbar yet.

## Database changes
No database changes. The existing `users` table (`id`, `name`, `email`, `password_hash`) is sufficient.

## Templates
- **Create:** none
- **Modify:**
  - `templates/login.html` — use `url_for('login')` for the form action instead of hardcoded `/login`; repopulate the `email` input after a failed submit (never the password); keep the existing `error` and `registered` blocks.
  - `templates/base.html` — navbar is session-aware: when logged in show the user's name as plain text (not a link, since `/profile` is still a stub) and a visible "Sign out" button linking to `url_for('logout')`; when logged out keep "Sign in" and "Get started".

## Files to change
- `app.py` — import `session` (and `check_password_hash`); set `app.secret_key`; handle `POST /login`; implement `/logout`; add a `context_processor` (or `before_request`) exposing the current user to templates
- `templates/login.html` — as above
- `templates/base.html` — conditional navbar
- `static/css/style.css` — only if the logged-in navbar needs extra styling; must use existing CSS variables

## Files to create
None.

## New dependencies
No new dependencies.

## Rules for implementation
- No SQLAlchemy or ORMs
- Parameterised queries only — no string formatting in SQL
- Passwords verified with werkzeug `check_password_hash`; never store or log plaintext
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- Use `url_for(...)` for links, form actions and redirects
- Use `get_db()` from `database/db.py`; close the connection in a `finally` block
- Set `app.secret_key` from an environment variable (e.g. `SECRET_KEY`) with a dev-only fallback
- Store only `session["user_id"]` in the session — no password hash or other sensitive data
- Normalise email (trim + lowercase) before lookup, matching registration
- Use one generic error ("Invalid email or password.") for both unknown email and wrong password so account existence is not revealed
- Empty email or password re-renders the form with an error; do not hit the database
- On successful login call `session.clear()` before setting `user_id` to avoid session fixation
- `/logout` must clear the whole session via `session.clear()`
- Do not implement the profile page, expense routes, or a `login_required` decorator beyond what this step needs
- Do not add "remember me", password reset, or rate limiting in this step

## Definition of done
- [ ] `GET /login` renders the form; the "Account created" banner still appears at `/login?registered=1`
- [ ] Logging in as `demo@spendly.com` / `demo123` redirects to the home page `/` (not `/profile`)
- [ ] Email is case-insensitive: `Demo@Spendly.com` with the correct password also logs in
- [ ] A wrong password and an unknown email both show the same "Invalid email or password." message with status 401, and no session is created
- [ ] An empty email or password shows an error and does not log in
- [ ] After a failed attempt the email field is pre-filled and the password field is empty
- [ ] After login, the navbar shows the signed-in state with a "Sign out" link instead of "Sign in" / "Get started"
- [ ] Visiting `/login` while logged in redirects to `/`
- [ ] The home page shows the signed-in user's name and a "Sign out" button after login
- [ ] Clicking "Sign out" (`/logout`) clears the session, redirects to `/`, and the navbar returns to the logged-out state
- [ ] Visiting `/logout` while logged out does not error and redirects to `/`
- [ ] A user created through `/register` can immediately sign in with the same credentials
- [ ] App starts without errors and `/`, `/register`, `/terms`, `/privacy` still render
- [ ] No hardcoded hex colours were added, and all SQL uses `?` placeholders
