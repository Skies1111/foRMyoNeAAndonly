#!/usr/bin/env python3
"""Assemble five realistic Stargazer lily sprigs into a bouquet animation."""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps


ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
DEFAULT_OUTPUT = ASSETS / "lily-opening.webp"
CANVAS = (512, 768)

# Each sprig is a complete, transparent botanical cutout. The upper region
# holds its flower and buds; the lower region supplies the growing stem/leaves.
SPRIG_LAYOUT = [
    {"file": "lily-sprig.png", "height": 520, "center": (0.58, 0.20), "head_cut": 0.47, "flip": False, "start_x": 96, "end_x": 208},
    {"file": "lily-sprig-side.png", "height": 555, "center": (0.62, 0.34), "head_cut": 0.57, "flip": False, "start_x": 178, "end_x": 232},
    {"file": "lily-sprig-angled.png", "height": 540, "center": (0.63, 0.39), "head_cut": 0.63, "flip": False, "start_x": 256, "end_x": 256},
    {"file": "lily-sprig.png", "height": 485, "center": (0.58, 0.20), "head_cut": 0.47, "flip": True, "start_x": 336, "end_x": 281},
    {"file": "lily-sprig-side.png", "height": 505, "center": (0.62, 0.34), "head_cut": 0.57, "flip": True, "start_x": 416, "end_x": 304},
]


def smoothstep(value: float) -> float:
    value = max(0.0, min(1.0, value))
    return value * value * (3.0 - 2.0 * value)


def reveal_band(size: tuple[int, int], upper: float, lower: float, progress: float) -> Image.Image:
    """Reveal a vertical strip upward from the bottom of a sprig."""
    width, height = size
    mask = Image.new("L", size, 0)
    cutoff = lower - (lower - upper) * progress
    ImageDraw.Draw(mask).rectangle((0, round(cutoff), width, round(lower)), fill=255)
    return mask.filter(ImageFilter.GaussianBlur(1.4))


def expanding_bloom(size: tuple[int, int], center: tuple[float, float], progress: float) -> Image.Image:
    """A soft petal reveal that expands from one flower's center."""
    width, height = size
    mask = Image.new("L", size, 0)
    cx, cy = round(center[0] * width), round(center[1] * height)
    rx, ry = width * 0.48 * progress, height * 0.43 * progress
    if rx <= 0 or ry <= 0:
        return mask
    ImageDraw.Draw(mask).ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=255)
    if progress >= 0.98:
        ImageDraw.Draw(mask).rectangle((0, 0, width, round(height * 0.66)), fill=255)
    return mask.filter(ImageFilter.GaussianBlur(max(1, round(min(rx, ry) * 0.035))))


def bloom_and_stem_reveal(sprig: dict, progress: float) -> Image.Image:
    """Reveal the upper stem into the flower as its petals open."""
    width, height = sprig["size"]
    center = sprig["center"]
    mask = expanding_bloom(sprig["size"], center, progress)
    cx, cy = round(center[0] * width), round(center[1] * height)
    stem_end = round(cy + (height * sprig["head_cut"] - cy) * progress)
    connector = Image.new("L", sprig["size"], 0)
    ImageDraw.Draw(connector).line(
        (cx, cy, cx, stem_end), fill=255, width=max(3, round(width * 0.055))
    )
    connector = connector.filter(ImageFilter.GaussianBlur(1.4))
    return ImageChops.lighter(mask, connector)


def prepare_sprig(spec: dict) -> dict:
    image = Image.open(ASSETS / spec["file"]).convert("RGBA")
    alpha = image.getchannel("A")
    bounds = alpha.point(lambda value: 255 if value > 36 else 0).getbbox()
    if bounds is None:
        raise ValueError(f"No visible flower in {spec['file']}")
    image = image.crop(bounds)
    alpha = image.getchannel("A").point(lambda value: 0 if value < 10 else round((value - 10) * 255 / 245))
    image.putalpha(alpha)
    target_height = spec["height"]
    target_width = round(image.width * target_height / image.height)
    image = image.resize((target_width, target_height), Image.Resampling.LANCZOS)
    if spec["flip"]:
        image = ImageOps.mirror(image)
        center = (1 - spec["center"][0], spec["center"][1])
    else:
        center = spec["center"]

    width, height = image.size
    head_cut = spec["head_cut"]
    alpha = image.getchannel("A")
    stem_region = Image.new("L", image.size, 0)
    ImageDraw.Draw(stem_region).rectangle((0, round(height * 0.70), width, height), fill=255)
    leaf_region = Image.new("L", image.size, 0)
    ImageDraw.Draw(leaf_region).rectangle((0, round(height * head_cut), width, round(height * 0.70)), fill=255)
    head_region = Image.new("L", image.size, 0)
    ImageDraw.Draw(head_region).rectangle((0, 0, width, round(height * head_cut)), fill=255)
    return {
        **spec,
        "image": image,
        "alpha": alpha,
        "stem_alpha": ImageChops.multiply(alpha, stem_region),
        "leaf_alpha": ImageChops.multiply(alpha, leaf_region),
        "head_alpha": ImageChops.multiply(alpha, head_region),
        "center": center,
        "root": (round(width * 0.50), height - 2),
        "size": image.size,
    }


def composite_at(canvas: Image.Image, layer: Image.Image, position: tuple[int, int]) -> None:
    """Alpha composite a sprite while safely clipping it to the canvas."""
    x, y = position
    cw, ch = canvas.size
    left, top = max(0, x), max(0, y)
    right, bottom = min(cw, x + layer.width), min(ch, y + layer.height)
    if left >= right or top >= bottom:
        return
    crop = layer.crop((left - x, top - y, right - x, bottom - y))
    canvas.alpha_composite(crop, (left, top))


def apply_mask(image: Image.Image, mask: Image.Image) -> Image.Image:
    layer = image.copy()
    layer.putalpha(ImageChops.multiply(layer.getchannel("A"), mask))
    return layer


def build_animation(output: Path, fps: int = 12, quality: int = 88) -> None:
    missing = [spec["file"] for spec in SPRIG_LAYOUT if not (ASSETS / spec["file"]).exists()]
    if missing:
        raise FileNotFoundError(f"Missing lily sprig art: {', '.join(missing)}")

    sprigs = [prepare_sprig(spec) for spec in SPRIG_LAYOUT]
    total_seconds = 12.0
    frame_count = round(total_seconds * fps)
    frame_duration = round(1000 / fps)
    frames: list[Image.Image] = []

    for frame_index in range(frame_count):
        seconds = frame_index / fps
        frame = Image.new("RGBA", CANVAS, (0, 0, 0, 0))

        # Five individual stems rise first, spaced across the black screen.
        # Leaves follow, then each realistic bloom opens as its sprig joins the bunch.
        for index, sprig in enumerate(sprigs):
            width, height = sprig["size"]
            stem_progress = smoothstep((seconds - index * 0.34) / 2.25)
            leaf_progress = smoothstep((seconds - (2.35 + index * 0.18)) / 1.8)
            bloom_progress = smoothstep((seconds - (4.7 + index * 0.58)) / 1.6)
            gather_progress = smoothstep((seconds - (4.0 + index * 0.16)) / 2.6)

            root_x = round(sprig["start_x"] + (sprig["end_x"] - sprig["start_x"]) * gather_progress)
            root_y = round(716 + (index % 2) * 9 - gather_progress * 14)
            left = root_x - sprig["root"][0]
            top = root_y - sprig["root"][1]

            if stem_progress:
                stem_mask = reveal_band(sprig["size"], height * 0.70, height, stem_progress)
                composite_at(frame, apply_mask(sprig["image"], ImageChops.multiply(sprig["stem_alpha"], stem_mask)), (left, top))

            if leaf_progress:
                leaf_mask = reveal_band(sprig["size"], height * sprig["head_cut"], height * 0.70, leaf_progress)
                composite_at(frame, apply_mask(sprig["image"], ImageChops.multiply(sprig["leaf_alpha"], leaf_mask)), (left, top))

            if bloom_progress:
                bloom_mask = bloom_and_stem_reveal(sprig, bloom_progress)
                bloom_mask = ImageChops.multiply(sprig["head_alpha"], bloom_mask)
                composite_at(frame, apply_mask(sprig["image"], bloom_mask), (left, top))

        frames.append(frame)

    output.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(
        output,
        format="WEBP",
        save_all=True,
        append_images=frames[1:],
        duration=frame_duration,
        loop=1,
        quality=quality,
        method=5,
        lossless=False,
        minimize_size=True,
    )
    print(f"Built {output.relative_to(ROOT)} ({len(frames)} frames, {total_seconds:.1f}s, {CANVAS[0]}×{CANVAS[1]}).")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--fps", type=int, default=12)
    parser.add_argument("--quality", type=int, default=88)
    args = parser.parse_args()
    build_animation(args.output, args.fps, args.quality)


if __name__ == "__main__":
    main()
