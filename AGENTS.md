# Travel Map — AI Agent Instructions

## Project Overview

Static GitHub Pages web application built with Vite `8.4.6` (Node `26`, ESM vanilla JavaScript + `jsvectormap` `1.7.1`) in `website/`, paired with a Python Playwright E2E suite in `tests/` (`pytest` + `pytest-playwright`, `uv` `~=0.14.0`, Python `~=3.15.3`).

## Repository Map

- `website/src/travel-map.js`: main entry defining ISO 3166-2 alpha-2 visited country codes (`places`) and initializing `jsVectorMap` on `#map` (green selected fill, gray selected hover).
- `website/index.html`: page shell (`<title>Travel Map</title>`, `<h1>Places I have travelled to</h1>`, `<div id="map">`), duplicated security `<meta http-equiv>` headers, cache-control meta tags, and module scripts loading `/src/security.js` and `/src/travel-map.js`.
- `website/src/security.js`: IIFE client-side frame-busting (`window.top !== window.self`) to prevent clickjacking.
- `website/src/style.css`: base styling including light (`rgb(255, 255, 255)`) and dark (`rgb(36, 36, 36)`) `prefers-color-scheme` root backgrounds (asserted by E2E tests).
- `website/vite.config.js`: GitHub Pages `base: "/travel-map/"`, Rollup asset naming (`assets/[name]-[hash]`), and dev-server security HTTP headers.
- `website/public/`: static assets (`earth-globe.ico`, `robots.txt`, `sitemap.xml`) verified by E2E tests.
- `tests/test_website.py`: Playwright E2E suite covering page title, heading, console/page/network errors, SVG and zoom controls, visited/unvisited countries, hover fill and tooltip, zoom scale animation, security `<meta>` tags, clickjacking protection, static assets, responsive viewports (`1280x720`, `375x667`), light/dark color schemes, and basic accessibility.
- `.github/actions/`: local composite actions `setup-website-dependencies` and `setup-test-dependencies`.
- `.github/tool-configurations/`: centralized linter and scanner configs (`.markdownlint-cli2.jsonc`, `.linkspector.yml`, `.yaml-lint.yml`, `trivy.yml`, `labeller.yml`, `labels.yml`).

## Commands & Workflows

Prefer `just` from the repository root (`Justfile` wires `mod website 'website/website.just'` and `mod tests 'tests/tests.just'`).

### Website (`website/website.just`)

```bash
just website::install           # npm install
just website::install-ci        # npm ci
just website::dev               # Vite dev server
just website::build             # Production build into website/dist/
just website::preview           # Serve production build
just website::lint              # ESLint check
just website::eslint-with-sarif # ESLint with SARIF output
just website::prettier-check    # Check JS/CSS/HTML formatting
just website::prettier-format   # Auto-format website files
```

### Tests (`tests/tests.just`)

```bash
just tests::install                        # uv sync --all-extras
just tests::playwright-install             # Install browser binaries and OS deps
just tests::run [PROJECT_URL] [browser]    # Defaults to live Pages URL; browsers: chromium, firefox, webkit
just tests::run-ci <browser>               # Run against DEFAULT_PROJECT_URL
just tests::ruff-checks                    # Ruff format + lint check
just tests::ruff-fix                       # Ruff format + lint fix (--unsafe-fixes)
just tests::ty-check                       # Python type checking with ty
just tests::uv-lock-check                  # Verify uv.lock is up to date
just tests::clean                          # Remove Python caches and artifacts
```

### Local E2E Testing Against a Local Build

Match the `run-integration-tests` job in `.github/workflows/code-checks.yml`:

```bash
just website::build
npm --prefix website run preview -- --port 4173 --strictPort &
just tests::run http://localhost:4173/travel-map/ chromium
```

### Repo-Wide Checks (Root `Justfile`)

```bash
just prettier-check       # Check formatting across the repo
just prettier-format      # Format files with Prettier
just format               # Format all Justfiles
just format-check         # Check Justfile formatting
just editorconfig-check   # Validate .editorconfig compliance
just gitleaks-detect      # Secret scanning
just actionlint-check     # GitHub Actions syntax/lint checks
just zizmor-check         # GitHub Actions security audit (--persona=auditor)
just prek-check           # Validate .pre-commit-config.yaml
just actions-lock-check   # Verify .github/workflows/actions.lock
just install-git-hooks    # Install git hooks via prek
just update               # Relock actions and update prek hooks
```

## Project Conventions & Gotchas

- **Visited countries & `jsvectormap` quirk:** Keep `places` in `website/src/travel-map.js` using ISO 3166-2 alpha-2 codes grouped by continent with comments. When adding or removing countries, update `VISITED_COUNTRY_CODES` in `tests/test_website.py`. Note that `MT` (Malta) and `SG` (Singapore) are listed in `places` but absent from `jsvectormap`'s built-in `world` map paths, so they are intentionally excluded from `VISITED_COUNTRY_CODES`.
- **Duplicated security headers:** Keep `<meta http-equiv>` headers in `website/index.html` synchronized with the HTTP headers in `website/vite.config.js`. Update CSP directives whenever adding external resources (scripts, styles, fonts, images, connections). `tests/test_website.py` asserts exact security `<meta>` values and intentionally ignores expected browser console notices for `x-frame-options` and `frame-ancestors` inside `<meta>` tags.
- **DOM IDs & theme styling:** Keep `#map` consistent across `website/index.html`, `website/src/travel-map.js`, and `tests/test_website.py`. Preserve the light (`rgb(255, 255, 255)`) and dark (`rgb(36, 36, 36)`) root background colors expected by `test_color_schemes`.
- **Formatting & linting:**
  - Website JS is ESM with ESLint flat config (`website/eslint.config.js`) and Prettier (`website/prettier.config.js`: `semi: false`, `trailingComma: "es5"`, `prettier-plugin-organize-imports`).
  - Python tests target `py315` (`requires-python = "~=3.15.3"`), Ruff `select = ["ALL"]` with Google-style docstrings, and `ty` type checking.
- **CI & repository hygiene:**
  - All GitHub Actions are SHA-pinned and tracked in `.github/workflows/actions.lock` (`just actions-lock-check`).
  - `deploy.yml` builds `./website/dist`, deploys to GitHub Pages, then runs link checking and cross-browser integration tests.
  - `code-checks.yml` also runs a ZAP baseline scan against the live site.
  - Use LF (`\n`) line endings with a single trailing newline, signed commits, and squash-merge PRs.
