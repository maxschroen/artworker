import io

import numpy as np
import pytest
from PIL import Image

from artworker import artwork


def encode(image: Image.Image, image_format: str) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, format=image_format)
    return buffer.getvalue()


def gradient(mode: str) -> Image.Image:
    rng = np.random.default_rng(0)
    pixels = rng.integers(0, 255, size=(64, 64, 3), dtype=np.uint8)
    return Image.fromarray(pixels, "RGB").convert(mode)


@pytest.mark.parametrize("mode", ["RGB", "L", "RGBA", "CMYK", "P"])
def test_palette_supports_all_image_modes(mode):
    palette = artwork.extract_palette(gradient(mode))
    assert 1 <= len(palette) <= 5
    assert all(color.startswith("#") and len(color) == 7 for color in palette)


def test_palette_is_deterministic_and_sorted_light_to_dark():
    image = gradient("RGB")
    assert artwork.extract_palette(image) == artwork.extract_palette(image)
    two_colors = Image.new("RGB", (10, 10), "black")
    two_colors.paste((255, 255, 255), (0, 0, 5, 10))
    assert artwork.extract_palette(two_colors) == ["#ffffff", "#000000"]


def test_data_uri_uses_actual_mime_type():
    for image_format, mime_type in [("JPEG", "image/jpeg"), ("PNG", "image/png")]:
        data = encode(gradient("RGB"), image_format)
        uri = artwork.to_data_uri(data, artwork.load_image(data))
        assert uri.startswith(f"data:{mime_type};base64,")


def test_invalid_image_raises():
    with pytest.raises(artwork.ArtworkError):
        artwork.load_image(b"not an image")
