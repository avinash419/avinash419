from __future__ import annotations

import io
import os
from typing import Tuple

from PIL import Image, ImageDraw, ImageFont
try:
    import numpy as np  # type: ignore
except Exception:  # pragma: no cover - optional
    np = None  # type: ignore
try:
    import cv2  # type: ignore
except Exception:  # pragma: no cover - optional
    cv2 = None  # type: ignore

try:
    from rembg import remove as rembg_remove
except Exception:  # pragma: no cover - optional dependency
    rembg_remove = None


def load_image_from_path(path: str) -> Image.Image:
    return Image.open(path).convert("RGBA")


def save_image_to_path(img: Image.Image, path: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    ext = os.path.splitext(path)[1].lower()
    if ext in {".jpg", ".jpeg"}:
        img_rgb = img.convert("RGB")
        img_rgb.save(path, quality=92)
    elif ext == ".webp":
        img.save(path, format="WEBP", quality=95)
    else:
        img.save(path)


def remove_background_rgba(img: Image.Image) -> Image.Image:
    if rembg_remove is None:
        # Fallbacks without rembg
        if cv2 is not None and np is not None:
            img_np = np.array(img.convert("RGBA"))
            b, g, r, a = cv2.split(img_np)
            gray = cv2.cvtColor(img_np, cv2.COLOR_RGBA2GRAY)
            _, mask = cv2.threshold(gray, 245, 255, cv2.THRESH_BINARY)
            alpha = 255 - mask
            out = cv2.merge((b, g, r, alpha))
            return Image.fromarray(out, mode="RGBA")
        # Pure-PIL approximation: make near-white pixels transparent
        rgba = img.convert("RGBA")
        pixels = rgba.getdata()
        new_pixels = []
        for (r, g, b, a) in pixels:
            if r > 245 and g > 245 and b > 245:
                new_pixels.append((r, g, b, 0))
            else:
                new_pixels.append((r, g, b, a))
        rgba.putdata(new_pixels)
        return rgba
    # Use rembg for better background removal
    out_bytes = rembg_remove(img)
    if isinstance(out_bytes, bytes):
        return Image.open(io.BytesIO(out_bytes)).convert("RGBA")
    return out_bytes.convert("RGBA")


def rotate_image_degrees(img: Image.Image, degrees: float) -> Image.Image:
    return img.rotate(degrees, expand=True, resample=Image.BICUBIC)


def add_text_watermark(img: Image.Image, text: str, opacity: float = 0.35) -> Image.Image:
    watermark = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(watermark)
    width, height = img.size
    size = max(16, min(width, height) // 10)
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", size)
    except Exception:
        font = ImageFont.load_default()
    text_width = draw.textlength(text, font=font)
    x = (width - text_width) / 2
    y = height - size * 1.5
    draw.text((x, y), text, font=font, fill=(255, 255, 255, int(255 * opacity)))
    return Image.alpha_composite(img.convert("RGBA"), watermark)


def upscale_image_basic(img: Image.Image, scale_factor: float = 2.0) -> Image.Image:
    width, height = img.size
    new_size = (int(width * scale_factor), int(height * scale_factor))
    return img.resize(new_size, Image.LANCZOS)


def crop_center_fraction(img: Image.Image, fraction: float = 0.9) -> Image.Image:
    fraction = max(0.1, min(1.0, fraction))
    width, height = img.size
    new_w = int(width * fraction)
    new_h = int(height * fraction)
    left = (width - new_w) // 2
    top = (height - new_h) // 2
    right = left + new_w
    bottom = top + new_h
    return img.crop((left, top, right, bottom))


def convert_image_format(img: Image.Image, output_path: str, fmt: str) -> None:
    if fmt.upper() in {"JPG", "JPEG"}:
        img.convert("RGB").save(output_path, format="JPEG", quality=92)
    elif fmt.upper() == "WEBP":
        img.save(output_path, format="WEBP", quality=95)
    else:
        img.save(output_path, format=fmt.upper())


def export_pdf_from_image(img: Image.Image, output_path: str) -> None:
    # Use PIL to save single-page PDF
    rgb = img.convert("RGB")
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    rgb.save(output_path, format="PDF")

