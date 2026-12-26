"""Prepare public sharing JPEGs and optimized copies of hero images."""
from pathlib import Path
import os
import re

from PIL import Image, ImageDraw, ImageFont, ImageOps

CARD_SIZE = (1200, 630)
FONT_OPTIONS = (
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansTC-Regular.ttf",
)


def source_image(path):
    with Image.open(path) as image:
        return ImageOps.exif_transpose(image).convert("RGB")


def font(size):
    for name in (os.getenv("GRAD_SEO_FONT"), *FONT_OPTIONS):
        if name and Path(name).is_file():
            return ImageFont.truetype(name, size)
    raise SystemExit("Set GRAD_SEO_FONT to a font with Traditional Chinese glyphs.")


def wrap(draw, text, face, width):
    lines, line = [], ""
    for char in text:
        if line and draw.textlength(line + char, font=face) > width:
            lines.append(line)
            line = ""
        line += char
    return lines + [line]


def share_image(root, site, page):
    target = root / page["ogImage"].lstrip("/")
    target.parent.mkdir(parents=True, exist_ok=True)
    if page.get("generateOg", True) is False:
        with Image.open(target) as custom:
            if custom.format not in ("JPEG", "PNG"):
                raise ValueError(f"Use JPEG or PNG for the custom sharing image: {target}")
            return (*custom.size, Image.MIME[custom.format])
    source = page.get("ogSource") or page.get("heroImage")
    photo = source_image(root / source.lstrip("/")) if source else None
    if photo and photo.width >= 1200 and photo.height >= 630 and photo.width / photo.height >= 1.4:
        image = ImageOps.fit(
            photo, CARD_SIZE, Image.Resampling.LANCZOS,
            centering=tuple(page.get("ogFocus", (0.5, 0.42))),
        )
    else:
        image = Image.new("RGB", CARD_SIZE, "#f5f0e5")
        draw = ImageDraw.Draw(image)
        draw.rectangle((0, 0, 18, 630), fill="#b08b57")
        draw.rounded_rectangle((60, 65, 123, 69), radius=2, fill="#a07a4b")
        draw.text((60, 95), site["brand"], font=font(29), fill="#514938")
        label = page.get("ogLabel") or page["title"].removesuffix("｜" + site["brand"])
        max_width = 470 if photo else 1050
        face = font(48 if photo else 63)
        lines = wrap(draw, label, face, max_width)
        for number, line in enumerate(lines):
            draw.text((60, 213 + number * (face.size + 16)), line, font=face, fill="#324038")
        draw.text((60, 549), "grad.8-ways.com", font=font(27), fill="#514938")
        if photo:
            photo.thumbnail((580, 516), Image.Resampling.LANCZOS)
            image.paste(photo, (554 + (580 - photo.width) // 2, (630 - photo.height) // 2))
    image.save(target, quality=85, optimize=True, progressive=False)
    return (*CARD_SIZE, "image/jpeg")


def optimize_hero(root, source, label):
    original = root / source.lstrip("/")
    image = source_image(original)
    width, height = image.size
    if original.stat().st_size < 170_000 and max(image.size) <= 1600:
        return source, width, height
    image.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
    label = re.sub(r"[^a-z0-9-]", "-", label.lower())
    path = f"/assets/images/optimized/{label}-hero.webp"
    target = root / path.lstrip("/")
    target.parent.mkdir(parents=True, exist_ok=True)
    image.save(target, quality=81, method=6)
    if target.stat().st_size >= original.stat().st_size:
        target.unlink()
        return source, width, height
    return path, *image.size


def app_icons(root, site):
    original = root / site["logo"].lstrip("/")
    with Image.open(original) as source:
        rgba = ImageOps.exif_transpose(source).convert("RGBA")
    for size, name in ((180, "apple-touch-icon"), (192, "icon-192"), (512, "icon-512")):
        variant = rgba.copy()
        variant.thumbnail((size, size), Image.Resampling.LANCZOS)
        square = Image.new("RGBA", (size, size))
        square.alpha_composite(variant, ((size - variant.width) // 2, (size - variant.height) // 2))
        square.save(root / (name + ".png"), optimize=True)
