<h1 align="center">🎨 artworker</h1>
<p align="center">A CLI tool to generate beautiful and compact posters for your favorite albums. Free, open-source and configurable print-it-yourself alternative to commercially available services offered by e.g. <a href="https://www.zeitgeistgalerie.de/collections/album-cover-poster">ZeitGeistGalerie</a>, <a href="https://www.redbubble.com/de/shop/album+cover+posters">
RedBubble</a> or <a href="https://www.amazon.com/s?k=album+cover+posters&crid=1NML8INJHOXOS&sprefix=album+cover+poster%2Caps%2C182&ref=nb_sb_noss_1">Amazon</a>.</p>
<p align="center"><sub>For personal, non-commercial use only. Album artwork and metadata belong to their respective rights holders, see <a href="#disclaimer">Disclaimer</a>.</sub></p>
<div align="center">
    <a href="https://github.com/maxschroen/artworker"><img src="https://img.shields.io/github/stars/maxschroen/artworker" alt="Stars Badge"/></a>
    <a href="https://github.com/maxschroen/artworker/network/members"><img src="https://img.shields.io/github/forks/maxschroen/artworker" alt="Forks Badge"/></a>
    <a href="https://github.com/maxschroen/artworker/pulls"><img src="https://img.shields.io/github/issues-pr/maxschroen/artworker" alt="Pull Requests Badge"/></a>
    <a href="https://github.com/maxschroen/artworker/issues"><img src="https://img.shields.io/github/issues/maxschroen/artworker" alt="Issues Badge"/></a>
    <a href="https://github.com/maxschroen/artworker/graphs/contributors"><img alt="GitHub contributors" src="https://img.shields.io/github/contributors/maxschroen/artworker?color=2b9348"></a>
    <a href="https://github.com/maxschroen/artworker/blob/main/LICENSE"><img src="https://img.shields.io/github/license/maxschroen/artworker?color=2b9348" alt="License Badge"/></a>
</div>
<h4 align="center">Attributions</h4>
<p align="center"><a href="https://github.com/kazhala/InquirerPy">InquirerPy</a> - <a href="https://github.com/rsms/inter">Inter</a> - <a href="https://developer.apple.com/library/archive/documentation/AudioVideo/Conceptual/iTuneSearchAPI/index.html#//apple_ref/doc/uid/TP40017632-CH3-SW1">iTunes Search API</a> - <a href="https://github.com/scikit-learn/scikit-learn">scikit-learn</a> - <a href="https://github.com/python-pillow/Pillow">Pillow</a> - <a href="https://github.com/psf/requests">requests</a> - <a href="https://github.com/numpy/numpy">NumPy</a> - <a href="https://github.com/fonttools/fonttools">fontTools</a> - <a href="https://github.com/Textualize/rich">Rich</a></p>


## Contents
- [Examples](#examples)
- [Changelog](#changelog)
- [Requirements](#requirements)
- [Installation](#installation)
- [How To Use](#how-to-use)
- [How It Works](#how-it-works)
- [Development](#development)
- [Project Structure](#project-structure)
- [Templates](#templates)
- [Roadmap](#roadmap)
- [Known Issues & Limitations](#known-issues--limitations)
- [Disclaimer](#disclaimer)

## Examples
<p align="center">
  <img src="https://github.com/maxschroen/artworker/blob/main/.docs/knocked-loose-a-tear-in-the-fabric-of-life-ep.jpg?raw=true" width="300" />
  <img src="https://github.com/maxschroen/artworker/blob/main/.docs/lorde-melodrama.jpg?raw=true" width="300" /> 
  <img src="https://github.com/maxschroen/artworker/blob/main/.docs/misery-signals-of-malice-and-the-magnum-heart.jpg?raw=true" width="300">
  <img src="https://github.com/maxschroen/artworker/blob/main/.docs/counterparts-a-eulogy-for-those-still-here.jpg?raw=true" width="300" />
</p>

## Changelog

#### v0.3
- Migrated project management to [uv](https://docs.astral.sh/uv/) (`pyproject.toml` + `uv.lock` replace `requirements.txt`)
  - Fixes installation on Python 3.12+, where the previously pinned Pillow / NumPy versions had no prebuilt wheels
  - Minimum supported Python version is now explicitly 3.10
  - Installable as an `artworker` command (`uv tool install`)
- Restructured into a `src/artworker` package with tests and CI
- Snazzier terminal UI
  - Gradient banner, spinners and colored status lines
  - Album summary card with an in-terminal artwork preview, color palette and tracklist
  - Album selection shows year, track count, genre and explicit flag in aligned columns
  - *What next?* menu: open the poster, export as PNG, create another poster
  - Clickable output paths (in terminals supporting hyperlinks)
- Command line options for one-shot / scripted use (`artworker "query" --country de --first --png --open`)
- Built-in PNG export (`--png`, `--scale`) via a headless Chromium-based browser
- The last used store country is remembered
- Tracklists of any length: font size and line spacing scale down automatically, extremely long tracklists end with a "+ N MORE" line
- Long track titles are slightly compressed or truncated with "…" instead of overflowing / colliding
- The copyright line no longer runs underneath the artist name
- Inter Display is bundled and embedded (subset) into every generated SVG, a system-wide font installation is no longer required
- Fixes
  - Search terms containing special characters (e.g. `&`) are now URL-encoded correctly
  - Failed steps are now reported as failed (previously always shown as successful)
  - Grayscale / CMYK artwork no longer crashes color extraction
  - Color palettes are deterministic (identical output for repeated runs)
  - Missing metadata (e.g. no copyright notice or track length) no longer crashes the script
  - Tracks of multi-disc albums are ordered by disc and track number
  - Albums with identical names can be told apart in the selection
  - Embedded artwork uses the correct MIME type
  - Store country list reduced to countries with an iTunes music store
  - Network requests time out instead of hanging, errors exit with a non-zero exit code
  - More search results are shown (non-album results no longer eat into the result limit)

#### v0.2
- Added overflow checking and mitigation
  - Works for all single per-line elements (album title, artist and copyright notice)

<details>
  <summary>Older Versions</summary>
  <h4>v0.1</h4>
  <ul>
    <li>Removed Pylette dependency
      <ul>
        <li>Image color extraction implemented via K-Means-Clustering (initially seemd counterintuitive but results are of higher visual quality than those from median cut)</li>
      </ul>
    </li>
  </ul>
  <h4>v0.0</h4>
  <ul>
    <li>Initial release</li>
  </ul>
</details>

## Requirements
- [uv](https://docs.astral.sh/uv/getting-started/installation/) – manages Python, the virtual environment and all dependencies

Python itself does not need to be installed separately: uv will download a matching interpreter automatically (Python 3.10 or newer is supported, 3.13 is the pinned default). The [Inter](https://github.com/rsms/inter) typeface is bundled with the package.

## Installation
**Option A: install as a command line tool**
```bash
uv tool install git+https://github.com/maxschroen/artworker
artworker
```
Or run it once without installing: `uvx --from git+https://github.com/maxschroen/artworker artworker`

**Option B: run from a clone of the repository**
```bash
# Clone using web url
git clone https://github.com/maxschroen/artworker.git
# OR clone using GitHub CLI
gh repo clone maxschroen/artworker

cd artworker
# Create .venv and install the locked dependencies
uv sync
```

<details>
  <summary>Without uv (plain pip)</summary>

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install .
artworker
```
</details>

## How To Use
### Interactive mode
From a clone of the repository, run:
```bash
# uv syncs the environment automatically if needed
uv run artworker
```
(or just `artworker` if installed via `uv tool install`). The prompts walk you through search, store country and album selection. Before rendering, a summary card shows the artwork, metadata, extracted color palette and tracklist right in your terminal:

<img src="https://github.com/maxschroen/artworker/blob/main/.docs/tui.png?raw=true" width="700" />

After the poster has been generated, a *What next?* menu lets you open the poster, export it as PNG or create another poster. The store country you used last is remembered for the next run.

### One-shot mode
Pass a search query to skip the prompts, e.g. for scripting:
```bash
uv run artworker "lorde melodrama" --country de --first --png --open
```
| Option | Description |
| --- | --- |
| `QUERY` | Artist and/or album to search for |
| `-c, --country` | Store country code or name, e.g. `de` or `germany` (default: last used, initially `us`) |
| `-f, --first` | Use the first search result without asking (implied when not running in a terminal) |
| `-t, --template` | Poster template (default: `Classic`) |
| `-o, --output` | Output directory (default: `out`) |
| `--png` | Also export a PNG |
| `--scale` | PNG resolution multiplier, e.g. `2` for 4200×5940 px (default: `1`, i.e. 2100×2970 px) |
| `--open` | Open the result when done |
| `--no-preview` | Do not show the album summary card |

### Output
Output is generated as a self-contained ```.svg``` file (artwork and fonts embedded), placed in the ```out``` directory of the folder you run the command from (or the directory given via `--output`).

PNG export (`--png` or the *What next?* menu) uses a headless Chromium-based browser, since browsers render the embedded fonts reliably. Google Chrome, Chromium, Microsoft Edge and Brave are detected automatically; set `ARTWORKER_BROWSER` to the executable of another one if needed.

Some other renderers (e.g. [Inkscape](https://inkscape.org/release/) or librsvg) ignore fonts embedded in the SVG. If you want to use one of those, install [Inter](https://github.com/rsms/inter) (including the *Inter Display* cuts) as a system font first, e.g. `inkscape --export-type="png" YOUR_FILE_NAME.svg`.

## How It Works
```
search ─► select album ─► tracks + artwork ─► color palette ─► layout & text fitting ─► SVG ─► (PNG)
 iTunes Search API           iTunes CDN         k-means          bundled font metrics    self-contained
```

**Data.** Albums and tracks come from the public [iTunes Search API](https://developer.apple.com/library/archive/documentation/AudioVideo/Conceptual/iTuneSearchAPI/index.html). Results are filtered to real albums, tracks are ordered by disc and track number, and fields that the API sometimes omits (copyright, track length, …) fall back to safe defaults instead of crashing. The artwork thumbnail URL is rewritten to request a 2000 px version, which covers the artwork area of an A4 print at 300 dpi.

**Color palette.** The artwork is downscaled and its pixels are clustered with k-means (scikit-learn) into five colors, sorted from light to dark. K-means was chosen over the more common median cut because it produced visually better palettes for album covers: it finds the dominant color *regions* rather than splitting the color space evenly. A fixed random seed makes the palette deterministic, so the same album always yields the same poster.

**Typography and text fitting.** SVG has no automatic line fitting, so the text has to be measured before it is placed. artworker bundles the Inter Display font and measures every string with Pillow using exactly the font that will later render it. Text that is slightly too wide is compressed horizontally via SVG `textLength` (down to a template-defined limit, so it stays legible); text that would need more compression is shortened with "…" first. The copyright line is fitted into the space that the artist name leaves free, so the two never run into each other.

**Tracklist layout.** Track titles fill the columns of the tracklist area top to bottom. If an album has more tracks than fit at the default size, font size and line spacing shrink proportionally until everything fits or a minimum size is reached; beyond that, the last line becomes "+ N MORE". The whole layout (columns, baselines, sizes, limits) lives in the template JSON, so new designs need no code changes.

**Self-contained output.** The generated SVG embeds the artwork as a data URI and a *subset* of the font (only the glyphs actually used, created with fontTools). The file looks the same on any machine without installing fonts, while staying small. PNG export uses a headless Chromium-based browser because, unlike most SVG converters, browsers support embedded web fonts.

**Testing.** The test suite runs without network access: API responses are mocked, and generated posters are parsed as XML to check escaping, embedded fonts, text fitting and layout. CI runs linting and tests on Python 3.10 – 3.13 across Linux, macOS and Windows.

## Development
```bash
uv sync                    # install runtime + dev dependencies
uv run pytest              # run the test suite
uv run ruff check .        # lint
uv run ruff format .       # format
```
CI runs linting and the test suite on Python 3.10 – 3.13 for every push and pull request.

## Project Structure
```
src/artworker/
├── cli.py          # argument parsing, poster workflow, interactive session (entry point: artworker)
├── tui.py          # terminal output: banner, spinners, artwork / palette preview, panels
├── prompts.py      # interactive prompts
├── export.py       # opening files, PNG export via headless browser
├── settings.py     # remembered settings (last store country)
├── itunes.py       # iTunes Search API client
├── artwork.py      # artwork decoding, embedding and color palette extraction
├── render.py       # template loading, text fitting, tracklist layout, SVG generation
├── fonts.py        # text measurement and font subsetting / embedding
├── config.py       # constants
├── countries.py    # selectable iTunes store countries
├── utils.py        # small helpers
├── fonts/          # bundled Inter Display (SIL Open Font License)
└── templates/      # poster templates (JSON)
tests/              # pytest test suite
```

## Templates
Templates are JSON files in `src/artworker/templates` and are registered in `TEMPLATE_OPTIONS` in `config.py`. A template consists of
- `svg_placeholders`: SVG snippets with `{placeholders}` that are filled in by the renderer,
- `fonts`: the font family name and the bundled font file for every used `font-weight`,
- `single_line_text`: the maximum width / compression for title, artist and copyright,
- `tracklist`: the tracklist area (columns, first / last baseline, default and minimum font size, maximum compression),
- `color_blob_item_coordinates`: positions of the color palette circles.

## Roadmap
- Introduction of configurable iTunes QR codes & Spotify scan codes to integrate with the layouts
- Additional templates

## Known Issues & Limitations
- Tracklists are shown in two columns. With the minimum font size, up to 30 tracks fit; longer tracklists end with a "+ N MORE" line.
- Very long track titles, album titles and copyright notices are shortened with "…" once compressing them would make them unreadable.
- Only renderers that support `@font-face` in SVG (e.g. browsers) use the embedded fonts, see [How To Use](#how-to-use).

## Disclaimer
artworker is a personal, non-commercial hobby project and is not affiliated with or endorsed by Apple or any artist or label.

- Album artwork, titles, track names and other metadata are protected by copyright and belong to their respective rights holders. They are retrieved from the iTunes Search API and remain subject to [Apple's terms](https://www.apple.com/legal/internet-services/itunes/).
- Posters generated with artworker are intended for **personal use only**, e.g. printing one for your own wall. Do not sell them, distribute them or use them commercially without permission from the rights holders.
- If you want to support the artists you love, consider buying official merchandise or posters as well.
- The source code is licensed under the [MIT License](LICENSE); the bundled Inter font under the [SIL Open Font License](src/artworker/fonts/OFL.txt). These licenses cover the software and font only, not any content fetched by it.
