<h1 align="center">🎨 artworker</h1>
<p align="center">A CLI tool to generate beautiful and compact posters for your favorite albums. Free, open-source and configurable print-it-yourself alternative to commercially available services offered by e.g. <a href="https://www.zeitgeistgalerie.de/collections/album-cover-poster">ZeitGeistGalerie</a>, <a href="https://www.redbubble.com/de/shop/album+cover+posters">
RedBubble</a> or <a href="https://www.amazon.com/s?k=album+cover+posters&crid=1NML8INJHOXOS&sprefix=album+cover+poster%2Caps%2C182&ref=nb_sb_noss_1">Amazon</a>.</p>
<div align="center">
    <a href="https://github.com/maxschroen/artworker"><img src="https://img.shields.io/github/stars/maxschroen/artworker" alt="Stars Badge"/></a>
    <a href="https://github.com/maxschroen/artworker/network/members"><img src="https://img.shields.io/github/forks/maxschroen/artworker" alt="Forks Badge"/></a>
    <a href="https://github.com/maxschroen/artworker/pulls"><img src="https://img.shields.io/github/issues-pr/maxschroen/artworker" alt="Pull Requests Badge"/></a>
    <a href="https://github.com/maxschroen/artworker/issues"><img src="https://img.shields.io/github/issues/maxschroen/artworker" alt="Issues Badge"/></a>
    <a href="https://github.com/maxschroen/artworker/graphs/contributors"><img alt="GitHub contributors" src="https://img.shields.io/github/contributors/maxschroen/artworker?color=2b9348"></a>
    <a href="https://github.com/maxschroen/artworker/blob/main/LICENSE"><img src="https://img.shields.io/github/license/maxschroen/artworker?color=2b9348" alt="License Badge"/></a>
</div>
<h4 align="center">Attributions</h4>
<p align="center"><a href="https://github.com/kazhala/InquirerPy">InquirerPy</a> - <a href="https://github.com/rsms/inter">Inter</a> - <a href="https://developer.apple.com/library/archive/documentation/AudioVideo/Conceptual/iTuneSearchAPI/index.html#//apple_ref/doc/uid/TP40017632-CH3-SW1">iTunes Search API</a> - <a href="https://github.com/scikit-learn/scikit-learn">scikit-learn</a> - <a href="https://github.com/python-pillow/Pillow">Pillow</a> - <a href="https://github.com/psf/requests">requests</a> - <a href="https://github.com/numpy/numpy">NumPy</a> - <a href="https://github.com/fonttools/fonttools">fontTools</a></p>


## Contents
- [Examples](#examples)
- [Changelog](#changelog)
- [Requirements](#requirements)
- [Installation](#installation)
- [How To Use](#how-to-use)
- [Development](#development)
- [Project Structure](#project-structure)
- [Templates](#templates)
- [Roadmap](#roadmap)
- [Known Issues & Limitations](#known-issues--limitations)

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
From a clone of the repository, run:
```bash
# uv syncs the environment automatically if needed
uv run artworker
```
(or just `artworker` if installed via `uv tool install`). The script will give you prompts to walk you through the process (see below).

<img src="https://github.com/maxschroen/artworker/blob/main/.docs/demo.gif?raw=true" width="600" />

Output is generated as a self-contained ```.svg``` file (artwork and fonts embedded), which will be placed in the ```out``` directory of the folder you run the command from.

To generate a print-friendly file, open the generated ```.svg``` file in an SVG renderer and export it as ```.png```. The most reliable way is a Chromium-based browser, which supports the embedded fonts. From the console (Chrome on macOS shown):
```bash
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless --hide-scrollbars \
  --window-size=2100,2970 --screenshot=poster.png "file://$PWD/out/YOUR_FILE_NAME.svg"
```
Some renderers (e.g. [Inkscape](https://inkscape.org/release/) or librsvg) ignore fonts embedded in the SVG. If you use one of those, install [Inter](https://github.com/rsms/inter) (including the *Inter Display* cuts) as a system font first, e.g. `inkscape --export-type="png" YOUR_FILE_NAME.svg`.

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
├── cli.py          # interactive prompts, spinner and main workflow (entry point: artworker)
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

