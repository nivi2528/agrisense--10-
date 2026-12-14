"""
Procedurally generates a class-structured SYNTHETIC leaf-disease image
dataset so the CNN pipeline works fully offline with zero external
downloads. This is disclosed clearly: swap in real photos (e.g. the public
PlantVillage dataset) under the same data/leaf_images/<class>/*.jpg
structure and re-run train_disease_model.py for field-accurate results —
no code changes needed.

v2: images are no longer flat colored squares — each one is drawn as an
actual leaf silhouette (elliptical body + tapered tip, on a neutral
background) with a central vein, branching side veins, and per-pixel
color texture (mottling), then disease-specific blotches/spots are
composited ONLY inside the leaf silhouette, in the locations real
symptoms actually appear (edges for blight, scattered across the blade
for rust/mildew/bacterial spot). This gives the CNN real shape + texture
structure to learn from, not just a color/blotch cue.
"""

import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

RNG = np.random.default_rng(7)
IMG_SIZE = 128  # upscaled from v1's 64 for actual visible leaf structure

BACKGROUND_COLOR = (222, 218, 204)  # neutral tabletop/soil-ish backdrop

CLASSES = {
    "healthy": {
        "base_color": (58, 128, 52),
        "vein_color": (90, 150, 80),
        "blotch_color": None,
        "n_blotches": (0, 0),
        "blotch_region": "any",
    },
    "leaf_blight": {
        "base_color": (66, 118, 50),
        "vein_color": (95, 140, 70),
        "blotch_color": (114, 84, 42),      # brown irregular blotches
        "n_blotches": (3, 7),
        "blotch_region": "edge",             # blight starts at tips/edges
    },
    "leaf_rust": {
        "base_color": (70, 128, 55),
        "vein_color": (100, 150, 75),
        "blotch_color": (188, 108, 28),      # orange/rust pustules
        "n_blotches": (10, 20),
        "blotch_region": "any",
    },
    "powdery_mildew": {
        "base_color": (76, 138, 66),
        "vein_color": (105, 155, 85),
        "blotch_color": (232, 231, 218),     # whitish powder patches
        "n_blotches": (6, 14),
        "blotch_region": "any",
    },
    "bacterial_spot": {
        "base_color": (62, 114, 48),
        "vein_color": (90, 138, 68),
        "blotch_color": (35, 32, 24),        # small dark water-soaked spots
        "n_blotches": (14, 26),
        "blotch_region": "any",
    },
}

CLASS_NAMES = list(CLASSES.keys())


def _leaf_mask(rng, size=IMG_SIZE):
    """Draws a leaf silhouette: an ellipse body stretched toward a tapered
    tip at the top, with a small stem notch at the bottom, then a random
    slight rotation so leaves aren't all identically oriented."""
    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)

    cx, cy = size / 2, size / 2 + 6
    width = size * rng.uniform(0.46, 0.56)
    height = size * rng.uniform(0.72, 0.82)

    draw.ellipse(
        [cx - width / 2, cy - height / 2, cx + width / 2, cy + height / 2],
        fill=255,
    )
    tip_h = height * 0.22
    draw.polygon(
        [
            (cx - width * 0.28, cy - height / 2 + tip_h * 0.6),
            (cx + width * 0.28, cy - height / 2 + tip_h * 0.6),
            (cx, cy - height / 2 - tip_h),
        ],
        fill=255,
    )
    draw.rectangle(
        [cx - width * 0.04, cy + height / 2 - 4, cx + width * 0.04, cy + height / 2 + 10],
        fill=255,
    )

    angle = rng.uniform(-12, 12)
    mask = mask.rotate(angle, resample=Image.BICUBIC, fillcolor=0)
    return mask


def _draw_veins(size, vein_color, rng):
    """Central midrib + several branching side veins, drawn on a
    transparent layer so they composite naturally over the leaf texture."""
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)

    cx = size / 2
    top_y = size * 0.16
    bottom_y = size * 0.86

    midpoints = [(cx + rng.uniform(-3, 3), top_y + t * (bottom_y - top_y))
                 for t in np.linspace(0, 1, 6)]
    draw.line(midpoints, fill=vein_color + (170,), width=2)

    n_side = rng.integers(5, 8)
    for i in range(n_side):
        t = (i + 1) / (n_side + 1)
        start = (cx, top_y + t * (bottom_y - top_y))
        direction = 1 if i % 2 == 0 else -1
        length = size * rng.uniform(0.16, 0.26)
        angle = rng.uniform(35, 55)
        end = (
            start[0] + direction * length * np.cos(np.radians(angle)),
            start[1] + length * np.sin(np.radians(angle)),
        )
        draw.line([start, end], fill=vein_color + (120,), width=1)

    return layer


def _base_texture(size, base_color, rng):
    """Per-pixel mottled texture instead of a flat fill, so the leaf body
    has organic-looking color variation before veins/blotches go on."""
    base = np.array(base_color, dtype=np.float32)
    small = rng.normal(0, 1, size=(8, 8, 1)) * 10
    mottle = np.array(Image.fromarray(
        np.clip(small.repeat(3, axis=2) + 128, 0, 255).astype(np.uint8)
    ).resize((size, size), Image.BICUBIC), dtype=np.float32) - 128
    fine_noise = rng.normal(0, 6, size=(size, size, 3))

    arr = np.clip(base[None, None, :] + mottle + fine_noise, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, mode="RGB")


def _add_blotches(img, mask_arr, spec, rng, size):
    if spec["blotch_color"] is None:
        return img
    draw = ImageDraw.Draw(img)
    n = rng.integers(spec["n_blotches"][0], spec["n_blotches"][1] + 1)

    ys, xs = np.where(mask_arr > 0)
    if len(xs) == 0:
        return img

    if spec["blotch_region"] == "edge":
        cx, cy = xs.mean(), ys.mean()
        dist = np.sqrt((xs - cx) ** 2 + (ys - cy) ** 2)
        thresh = np.percentile(dist, 60)
        edge_idx = np.where(dist >= thresh)[0]
        pool = edge_idx if len(edge_idx) > 0 else np.arange(len(xs))
    else:
        pool = np.arange(len(xs))

    for _ in range(n):
        idx = pool[rng.integers(0, len(pool))]
        px, py = int(xs[idx]), int(ys[idx])
        r = rng.integers(2, 6) if spec["blotch_region"] != "edge" else rng.integers(3, 8)
        jitter = rng.integers(-15, 15, size=3)
        color = tuple(int(np.clip(c + j, 0, 255)) for c, j in zip(spec["blotch_color"], jitter))
        draw.ellipse([px - r, py - r, px + r, py + r], fill=color)

    return img


def _make_image(spec, rng, size=IMG_SIZE):
    mask = _leaf_mask(rng, size)
    mask_arr = np.array(mask)

    leaf = _base_texture(size, spec["base_color"], rng)
    veins = _draw_veins(size, spec["vein_color"], rng)
    leaf = Image.alpha_composite(leaf.convert("RGBA"), veins)

    leaf = _add_blotches(leaf.convert("RGB"), mask_arr, spec, rng, size)
    leaf = leaf.filter(ImageFilter.GaussianBlur(radius=0.4))

    background = Image.new("RGB", (size, size), BACKGROUND_COLOR)
    bg_noise = np.clip(
        np.array(background, dtype=np.float32) + rng.normal(0, 5, size=(size, size, 3)), 0, 255
    ).astype(np.uint8)
    background = Image.fromarray(bg_noise)

    final = Image.composite(leaf, background, mask)
    return final


def generate(output_dir: str, images_per_class: int = 150):
    os.makedirs(output_dir, exist_ok=True)
    for class_name, spec in CLASSES.items():
        class_dir = os.path.join(output_dir, class_name)
        os.makedirs(class_dir, exist_ok=True)
        for f in os.listdir(class_dir):
            os.remove(os.path.join(class_dir, f))
        for i in range(images_per_class):
            img = _make_image(spec, RNG)
            img.save(os.path.join(class_dir, f"{class_name}_{i:04d}.jpg"), quality=92)
    print(f"Generated {images_per_class} synthetic images x {len(CLASSES)} classes in {output_dir}")


if __name__ == "__main__":
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    generate(os.path.join(here, "data", "leaf_images"), images_per_class=150)
