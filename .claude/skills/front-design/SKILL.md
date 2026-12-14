---
name: front-design
description: Build or restyle front-end pages (Jinja templates + CSS) for the Spendly Flask expense tracker so they match the existing design system and the project's template rules. Use this skill whenever the user asks to design, build, lay out or style a Spendly page or UI section — profile page, dashboard, expense list, add/edit expense form, stats cards, tables, category badges, progress bars, navbar states — or mentions templates/, style.css, "page design", or a UI step from .claude/specs, even if they don't say "design" explicitly.
---

# Spendly front-end design

Spendly is a Flask teaching project. UI steps are built with **hardcoded data first**, and the backend is wired up in a later step. Pages must look consistent with the existing landing/login/register pages and obey the rules below, because later steps swap the hardcoded data for real queries without touching the markup.

## Before you start

1. Read the spec in `.claude/specs/` for the step (e.g. `04-profile-page-design.md`). It lists the sections, routes and a definition of done — treat it as the checklist.
2. Read `templates/base.html` (blocks: `title`, `head`, `content`; navbar, footer) and skim `static/css/style.css`. Reuse existing variables, classes and patterns before inventing new ones.
3. Look at `app.py` for the stub or route you are replacing. Replace stubs in place; do not add parallel routes.

## Hard rules (and why)

- **Extend `base.html`** — gives navbar/footer/fonts for free and keeps pages uniform.
- **CSS variables only, no hex values in templates** — the palette lives in `:root` of `style.css` (`--ink`, `--ink-muted`, `--paper`, `--paper-card`, `--accent`, `--accent-light`, `--accent-2`, `--accent-2-light`, `--danger`, `--border`, `--font-display`, `--font-body`, `--radius-*`, `--max-width`). Theming stays a one-file change. If you need a new colour, add a variable to `:root` rather than hardcoding it.
- **No inline styles** (`style="..."`)  — put rules in `static/css/style.css` under a commented section header matching the file's existing style. This includes badge colours and progress-bar widths: use modifier classes (e.g. `.badge--food`, `.bar--60`) or, for dynamic widths once data is real, a CSS custom property set via a class — never inline colour.
- **Category badges use a CSS class** per category, not colour attributes.
- **Use `url_for(...)`** for every link and static asset.
- **Fonts**: headings/figures in `var(--font-display)` (DM Serif Display), body in `var(--font-body)` (DM Sans).
- **Data comes from Python**: in design steps, pass hardcoded dicts/lists from the view in `app.py`, and render with Jinja loops (`{% for e in expenses %}`) so the template doesn't change when real data arrives. No DB calls in a design-only step.
- **Auth guard**: protected pages check `session.get("user_id")` and `redirect(url_for("login"))` if absent.
- **DB rules when DB is involved**: raw sqlite3 via `get_db()`, parameterised queries only, no ORMs.

## Design approach

Match the existing look: warm off-white paper background, white cards with a thin `--border` and `--radius-md`, deep green `--accent` for primary emphasis, amber `--accent-2` for secondary highlights, generous whitespace, serif display headings. Prefer restraint over decoration.

Typical building blocks for a data page (build as reusable classes):
- **Page container** — `max-width: var(--max-width)`, centred, consistent vertical padding.
- **Info card** — avatar circle with initials (`--accent-light` bg, `--accent` text), name in display font, muted email and "member since".
- **Stat row** — responsive grid of cards: small muted label, large display-font value.
- **Table** — full-width, muted uppercase header, `--border-soft` row dividers, amount column right-aligned and tabular-nums, badge in the category column. Wrap in a card; allow horizontal scroll on narrow screens.
- **Breakdown rows** — category name, amount, and a progress bar track (`--paper-warm`) with a fill (`--accent`).
- **Badges** — pill shape, `--accent-light`/`--accent-2-light`/`--danger-light` backgrounds with matching text colour; one modifier class per category.

Make layouts responsive (grid with `auto-fit`/`minmax`, and a media query for small screens). Use semantic HTML (`<section>`, `<table>` with `<thead>`/`<tbody>`, headings in order) so it is accessible and easy to test.

## Workflow

1. Read the spec + base template + stylesheet.
2. Add the view in `app.py` (guard + hardcoded context) replacing the stub.
3. Write the template extending `base.html`, one `<section>` per spec section.
4. Append the new CSS to `style.css` in its own labelled block.
5. Verify (see below), then report what you changed.

## Verification

Run these before declaring done — they map directly to typical "definition of done" items:

```bash
grep -nE '#[0-9a-fA-F]{3,8}\b' templates/<page>.html   # expect no output
grep -n 'style=' templates/<page>.html                  # expect no output
```

Then use Flask's test client (or `pytest`) to check: unauthenticated GET returns a 302 to `/login`; authenticated GET (set `session["user_id"]`) returns 200 and the page contains each required section's content (name, email, ≥3 stats, ≥3 table rows, ≥3 categories); the navbar shows the logged-in state (username + logout link). If a dev server is practical, also open the page and eyeball it at desktop and narrow widths.

Finish by tick-marking each item of the spec's definition of done, and say plainly which you verified and which you could not.
