# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

"Spendly" — a Flask expense tracker built as a step-by-step teaching project. Currently only the landing/auth/legal pages are static templates; most backend functionality is still a stub to be implemented in numbered "Steps".

## Commands

```bash
source venv/bin/activate            # project venv (gitignored)
pip install -r requirements.txt     # flask, werkzeug, pytest, pytest-flask
python app.py                       # dev server on http://localhost:5001 (debug=True)
pytest                              # run tests (none exist yet)
pytest path/to/test.py::test_name   # run a single test
```

No linter or build step is configured.

## Architecture

- `app.py` — single Flask app with all routes. Implemented routes (`/`, `/register`, `/login`, `/terms`, `/privacy`) just render templates; GET only, no form handling yet. Placeholder routes (`/logout`, `/profile`, `/expenses/add`, `/expenses/<id>/edit`, `/expenses/<id>/delete`) return stub strings that name the Step in which they are to be built — replace these in place rather than adding new routes.
- `database/db.py` — intentionally empty except for a comment spec: should provide `get_db()` (SQLite connection with `row_factory` and foreign keys enabled), `init_db()` (`CREATE TABLE IF NOT EXISTS`), and `seed_db()`. The SQLite file `expense_tracker.db` is gitignored.
- `templates/` — all pages extend `base.html` (navbar, footer, `title`/`head`/`content` blocks). Use `url_for(...)` for links and static assets.
- `static/css/style.css` — single stylesheet (fonts: DM Serif Display / DM Sans via Google Fonts). `static/js/main.js` is essentially empty; page-specific JS (e.g. the landing page's YouTube modal) lives inline in the templates.
