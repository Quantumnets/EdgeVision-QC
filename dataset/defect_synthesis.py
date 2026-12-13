"""Procedurally draw synthetic manufactured parts and controlled defects."""
from __future__ import annotations

import random
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

CLASSES = ("normal", "scratch", "stain", "crack", "missing_component")
SIZE = 128

def make_part(label: str, rng: random.Random, size: int = SIZE) -> Image.Image:
    """Create a single RGB part image; no external data is used."""
    if label not in CLASSES:
        raise ValueError(f"Unknown class {label!r}; expected one of {CLASSES}")
    bg = rng.randint(22, 48)
    image = Image.new("RGB", (size, size), (bg, bg + 5, bg + 8))
    draw = ImageDraw.Draw(image)
    scale = size / SIZE
    def q(v: float) -> int: return int(v * scale)
    body = rng.randint(146, 191)
    draw.rounded_rectangle((q(14), q(14), q(114), q(114)), radius=q(12), fill=(body, body + 3, body + 6), outline=(218, 223, 226), width=max(1, q(2)))
    # Fine machining lines and bolts vary between samples, including normal ones.
    for y in range(25, 108, 7):
        delta = rng.randint(-3, 3)
        draw.line((q(23), q(y + delta), q(105), q(y + delta)), fill=(body - 9, body - 6, body - 3), width=1)
    for x in (25, 103):
        for y in (25, 103):
            draw.ellipse((q(x - 3), q(y - 3), q(x + 3), q(y + 3)), fill=(85, 96, 103), outline=(225, 229, 232))
    if label == "scratch":
        for _ in range(rng.randint(1, 4)):
            x, y = rng.randint(q(31), q(92)), rng.randint(q(31), q(93))
            dx, dy = rng.randint(q(10), q(35)), rng.randint(q(-20), q(20))
            color = rng.choice(((46, 52, 56), (247, 248, 248), (78, 83, 87)))
            draw.line((x, y, min(size - 5, x + dx), max(4, min(size - 5, y + dy))), fill=color, width=rng.choice((1, 2, 3)))
    elif label == "stain":
        overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
        od = ImageDraw.Draw(overlay)
        for _ in range(rng.randint(1, 3)):
            x, y = rng.randint(q(38), q(90)), rng.randint(q(38), q(90))
            rx, ry = rng.randint(q(8), q(21)), rng.randint(q(7), q(18))
            od.ellipse((x-rx, y-ry, x+rx, y+ry), fill=(91, 67, 43, rng.randint(80, 145)))
        overlay = overlay.filter(ImageFilter.GaussianBlur(max(2, q(4))))
        image = Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB")
    elif label == "crack":
        draw = ImageDraw.Draw(image)
        x, y = rng.randint(q(42), q(78)), rng.randint(q(40), q(75))
        for _ in range(rng.randint(4, 7)):
            nx = max(q(26), min(q(102), x + rng.randint(q(-18), q(18))))
            ny = max(q(25), min(q(102), y + rng.randint(q(-18), q(18))))
            draw.line((x, y, nx, ny), fill=(50, 54, 57), width=rng.choice((1, 2)))
            if rng.random() < .7:
                bx = max(q(25), min(q(104), nx + rng.randint(q(-12), q(12))))
                by = max(q(25), min(q(104), ny + rng.randint(q(-12), q(12))))
                draw.line((nx, ny, bx, by), fill=(62, 66, 69), width=1)
            x, y = nx, ny
    elif label == "missing_component":
        # A component pocket normally occupies the centre-right of the part.
        x0, y0 = q(61) + rng.randint(-q(8), q(8)), q(48) + rng.randint(-q(8), q(8))
        w, h = rng.randint(q(15), q(24)), rng.randint(q(17), q(27))
        draw.rounded_rectangle((x0-2, y0-2, x0+w+2, y0+h+2), radius=q(3), fill=(93, 103, 108), outline=(236, 238, 239), width=1)
        draw.rectangle((x0, y0, x0+w, y0+h), fill=(bg+1, bg+4, bg+6))
    # Lighting, mild rotation, contrast and sensor noise broaden the synthetic domain.
    image = image.rotate(rng.uniform(-9, 9), resample=Image.Resampling.BILINEAR, fillcolor=(bg, bg+5, bg+8))
    image = ImageEnhance.Brightness(image).enhance(rng.uniform(.82, 1.18))
    image = ImageEnhance.Contrast(image).enhance(rng.uniform(.85, 1.2))
    return image

