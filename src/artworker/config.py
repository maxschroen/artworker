"""Static configuration values."""

from pathlib import Path

# Package-internal resource directories (independent of the current working directory)
PACKAGE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = PACKAGE_DIR / "templates"
FONTS_DIR = PACKAGE_DIR / "fonts"

# Template options shown to the user: display name -> template file
TEMPLATE_OPTIONS = {
    "Classic": TEMPLATES_DIR / "classic.json",
}

# Output directory, relative to the directory the tool is run from
OUTPUT_DIR = Path("out")

# iTunes API
SEARCH_API_BASE_URL = "https://itunes.apple.com/search"
LOOKUP_API_BASE_URL = "https://itunes.apple.com/lookup"
REQUEST_TIMEOUT_SECONDS = 15
# Number of raw results requested from the search API. Non-album results are filtered out
# afterwards, so this needs to be larger than the number of albums we want to offer.
SEARCH_RESULT_LIMIT = 25
# Artwork resolution requested from the iTunes CDN (served at a lower size if the original is smaller).
# 2000px covers the artwork area of an A4 poster at 300 dpi.
ARTWORK_SIZE_PX = 2000
DEFAULT_COUNTRY_CODE = "us"

# Color extraction
PALETTE_SIZE = 5
PALETTE_SAMPLE_SIZE_PX = 256
PALETTE_RANDOM_STATE = 0
# Weighted RGB to relative luminance conversion weights (ITU-R BT.709)
LUMINANCE_WEIGHTS = (0.2126, 0.7152, 0.0722)

# Terminal color formatting ANSI escape codes
ANSI = {
    "RED": "\033[0;31m",
    "GREEN": "\033[0;32m",
    "LIGHT_GREEN": "\033[1;32m",
    "END": "\033[0m",
}
