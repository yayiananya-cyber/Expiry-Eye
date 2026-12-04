"""Render realistic label images with Pillow so OCR can be tested end to end.

These are synthetic test images (clean printed text). Real photos with glare or curved
packaging will be harder - see docs/TESTING_REPORT.md.
"""
import io
import os
from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def label(lines, size=(900, 600), font_sizes=None, noise=False, rotate=0):
    img = Image.new("RGB", size, "white")
    d = ImageDraw.Draw(img)
    y = 40
    for i, text in enumerate(lines):
        fs = (font_sizes or [64] + [42] * 10)[i]
        d.text((50, y), text, fill="black", font=ImageFont.truetype(FONT, fs))
        y += fs + 28
    if noise:
        import random
        random.seed(1)
        for _ in range(4000):
            d.point((random.randrange(size[0]), random.randrange(size[1])), fill=(150, 150, 150))
    if rotate:
        img = img.rotate(rotate, expand=True, fillcolor="white")
    return img


def to_bytes(img, fmt="PNG"):
    buf = io.BytesIO()
    img.save(buf, fmt)
    return buf.getvalue()


def write_samples(folder):
    os.makedirs(folder, exist_ok=True)
    samples = {
        "milk_best_before.png": label(["FARM FRESH MILK", "BEST BEFORE: 12 DEC 2026", "MFG: 01 NOV 2026", "Net Vol 1 litre"]),
        "yoghurt_use_by.png": label(["GREEK YOGHURT", "USE BY 08/12/2026", "Keep refrigerated"]),
        "rice_month_only.png": label(["BASMATI RICE", "EXP 10/2027", "Net Wt 5 kg"]),
        "bread_no_date.png": label(["WHOLE WHEAT BREAD", "Baked fresh daily", "Sliced loaf 400 g"]),
    }
    for name, img in samples.items():
        img.save(os.path.join(folder, name))
    return list(samples)


if __name__ == "__main__":
    print(write_samples(os.path.join(os.path.dirname(__file__), "sample_labels")))
