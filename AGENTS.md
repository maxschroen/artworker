# AGENTS.md

Guidance for coding agents working on artworker, a CLI that generates printable album posters (SVG/PNG) from the iTunes Search API. The README covers usage, architecture ("How It Works") and the project structure; this file covers what is *not* obvious from the code.

## Commands
```bash
uv sync                     # install runtime + dev dependencies
uv run pytest               # tests (no network access needed)
uv run ruff check .         # lint
uv run ruff format .        # format (CI runs `ruff format --check`)
uv run artworker            # interactive mode
uv run artworker "query" -c us --first --png   # one-shot mode
```
- Run `uv lock` after changing dependencies and commit `uv.lock`. CI uses `uv run --locked` and fails on a stale lockfile.
- Run tests, lint and the format check before every commit.

## Constraints that are easy to break
- **Python 3.10 is the minimum** (`requires-python = ">=3.10"`), even though `.python-version` pins 3.13 for local development. Do not use newer features (`tomllib`, `except*`, `typing.Self`, `datetime.UTC`, …). CI tests 3.10 – 3.13.
- **Tests must never hit the network.** Mock `requests` (see `tests/test_itunes.py`, `tests/test_cli.py`). The autouse fixture in `tests/conftest.py` points `ARTWORKER_CONFIG_DIR` to a temp directory so tests never touch the real user settings; keep it.
- **Text is measured with the exact font files that are embedded into the SVG** (`src/artworker/fonts/InterDisplay-*.ttf`, mapped per `font-weight` in the template). Do not measure with system fonts or reintroduce "kerning factor" fudges: mismatched measurement and rendering fonts caused the original overflow bugs. If you change or add a font, update the template's `fonts.files` mapping and keep the OFL license file.
- **Errors are exceptions, not exits.** Modules raise their own error types (`ItunesError`, `ArtworkError`, `TemplateError`, `FontError`, `ExportError`); only `cli.py` prints them and turns them into exit codes (0 ok, 1 error, 2 usage, 130 Ctrl+C). New error types must be added to `cli.ERRORS`.

## Templates (`src/artworker/templates/*.json`)
- SVG snippets are filled with Python `str.format`: literal `{` / `}` must be doubled.
- Single-line elements (`album_title`, `album_artist`, `album_copyright`) must carry static `font-size="…"` and `font-weight="…"` attributes: they are parsed from the snippet to measure the text.
- Fit text on the **raw** string, HTML-escape only afterwards (`render.fit_text` does this; measuring escaped text overestimates `&` as `&amp;`).
- Layout values (tracklist columns, baselines, min font size, max compression, `beside` rules) live in the template, not in code. New templates must be registered in `config.TEMPLATE_OPTIONS`.

## iTunes Search API quirks
- Rate limit is roughly 20 requests per minute; throttle any script that loops over the API (~3 s between requests).
- Fields are frequently missing (`copyright`, `trackTimeMillis`, `collectionType`, …): always use `.get()` with defaults.
- The first search result is often not the album you expect (cover albums, deluxe editions). Never assume `albums[0]` is correct in manual checks; pick by name or collection ID.
- Countries without a store return HTTP 400; some others return HTTP 200 with no music results. `src/artworker/countries.py` keeps only countries that return album results, verified on 2026-12-08 by querying `term=love&entity=album&limit=1` for every ISO 3166-1 country. Re-run that probe (throttled) before changing the list.
- Artwork URLs are rewritten from `100x100bb` to `2000x2000bb`; the CDN serves the original size if it is smaller.

## Verifying visual changes
Tests check structure (valid XML, escaping, fitting, layout math), not looks. For any change to rendering, templates or fonts, generate a real poster and look at it:
```bash
uv run artworker "misery signals malice" -c us --first --png   # PNG lands in out/
```
PNG export and visual checks need a Chromium-based browser (Chrome, Chromium, Edge, Brave or `ARTWORKER_BROWSER`). Do not use Inkscape or librsvg for verification: they ignore the fonts embedded in the SVG.

## Conventions
- Work on a branch and open a pull request; do not commit directly to `main`. Keep commits small and self-contained (tests pass at each commit).
- User-facing changes: add a changelog entry in `README.md` and bump `version` in `pyproject.toml`.
- Docstrings follow the existing style (summary, `Args:`, `Returns:` sections).
- CI deliberately runs on Linux and Windows only (macOS runners queue too long). Markdown/docs-only changes skip CI.
- `out/` is gitignored and contains the user's own posters. Never delete it.
- artworker is positioned as a personal-use tool (see the README disclaimer). Do not add features aimed at selling or mass-distributing posters.
