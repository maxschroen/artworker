"""Artwork processing: image loading, embedding and color palette extraction."""

import base64
import io
import warnings

import numpy as np
from PIL import Image
from sklearn.cluster import KMeans
from sklearn.exceptions import ConvergenceWarning

from artworker import config
from artworker.utils import compute_luminance, rgb_to_hex


class ArtworkError(Exception):
    """Raised when artwork data cannot be decoded."""


def load_image(data: bytes) -> Image.Image:
    """
    Decodes raw image bytes. The image keeps its original mode (RGB, L, CMYK, ...).

    Raises:
    ArtworkError: If the data is not a decodable image.
    """
    try:
        image = Image.open(io.BytesIO(data))
        image.load()
    except Exception as e:
        raise ArtworkError(f"Could not decode album artwork: {e}") from e
    return image


def to_data_uri(data: bytes, image: Image.Image) -> str:
    """
    Builds a base64 data URI for embedding the original image bytes, with the correct MIME type.

    Args:
    data (bytes): Raw image bytes.
    image (Image.Image): Decoded image, used to determine the format.

    Returns:
    data_uri (str): e.g. "data:image/jpeg;base64,...".
    """
    mime_type = Image.MIME.get(image.format or "", "image/jpeg")
    return f"data:{mime_type};base64,{base64.b64encode(data).decode('ascii')}"


def extract_palette(image: Image.Image, num_colors: int = config.PALETTE_SIZE) -> list[str]:
    """
    Extracts a deterministic color palette via KMeans clustering, sorted from light to dark.

    Args:
    image (Image.Image): Source image in any mode.
    num_colors (int): Maximum number of colors to extract.

    Returns:
    palette (list[str]): Hex colors. Fewer than num_colors if the image has fewer distinct colors.
    """
    # Downscale for speed (never upscale: interpolation would invent colors that are not in the artwork)
    sample = image.convert("RGB")
    sample.thumbnail((config.PALETTE_SAMPLE_SIZE_PX, config.PALETTE_SAMPLE_SIZE_PX))
    pixels = np.asarray(sample, dtype=np.float64).reshape(-1, 3)
    distinct_colors = len(np.unique(pixels, axis=0))
    n_clusters = max(1, min(num_colors, distinct_colors))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", ConvergenceWarning)
        # Some NumPy/BLAS builds (e.g. Accelerate on macOS) emit spurious matmul RuntimeWarnings inside KMeans
        warnings.simplefilter("ignore", RuntimeWarning)
        kmeans = KMeans(n_clusters=n_clusters, n_init="auto", random_state=config.PALETTE_RANDOM_STATE)
        kmeans.fit(pixels)
    colors = np.clip(np.rint(kmeans.cluster_centers_), 0, 255).astype(np.uint8).tolist()
    colors.sort(key=compute_luminance, reverse=True)
    # Different centers can round to the same 8-bit color; keep order, drop duplicates
    return list(dict.fromkeys(rgb_to_hex(color) for color in colors))
