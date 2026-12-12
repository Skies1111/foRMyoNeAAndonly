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
STEM_COLOR = (48, 112, 62, 255)
PLAYBACK_SPEED = 1.54
BUNDLE_TIE = (256, 650)

# Each sprig is a complete, transparent botanical cutout. The upper region
# holds its flower and buds; the lower region supplies the growing stem/leaves.
SPRIG_LAYOUT = [
    {"file": "lily-sprig.png", "height": 370, "center": (0.58, 0.30), "bloom_box": (0.14, 0.00, 0.96, 0.60), "head_cut": 0.47, "flip": False, "head": (104, 310)},
    {"file": "lily-sprig-side.png", "height": 370, "center": (0.60, 0.44), "bloom_box": (0.08, 0.07, 1.00, 0.78), "head_cut": 0.57, "flip": False, "head": (202, 225)},
    {"file": "lily-sprig-angled.png", "height": 370, "center": (0.52, 0.60), "bloom_box": (0.08, 0.20, 1.00, 0.92), "head_cut": 0.63, "flip": False, "head": (318, 220)},
    {"file": "lily-sprig.png", "height": 370, "center": (0.58, 0.30), "bloom_box": (0.14, 0.00, 0.96, 0.60), "head_cut": 0.47, "flip": True, "head": (408, 310)},
    {"file": "lily-sprig-side.png", "height": 360, "center": (0.60, 0.44), "bloom_box": (0.08, 0.07, 1.00, 0.78), "head_cut": 0.57, "flip": True, "head": (256, 355)},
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


def bloom_and_stem_reveal(sprig: dict, progress: float) -> tuple[Image.Image, tuple[int, int]]:
    """Unfurl the photographic lily head from a narrow closed-bud shape."""
    width, height = sprig["size"]
    opening = smoothstep(progress)
    box = sprig["bloom_box"]
    crop_box = (round(box[0] * width), round(box[1] * height), round(box[2] * width), round(box[3] * height))
    head = sprig["image"].crop(crop_box)
    edge_alpha = head.getchannel("A").filter(ImageFilter.GaussianBlur(5))
    head.putalpha(ImageChops.multiply(head.getchannel("A"), edge_alpha))
    scale = 0.84 + 0.16 * opening
    resized = head.resize((max(1, round(head.width * scale)), max(1, round(head.height * scale))), Image.Resampling.LANCZOS)
    resized.putalpha(resized.getchannel("A").point(lambda value: round(value * opening)))
    center_x = round(sprig["center"][0] * width) - crop_box[0]
    center_y = round(sprig["center"][1] * height) - crop_box[1]
    anchor = (round(center_x * scale), round(center_y * scale))
    return resized, anchor


def draw_closed_bud(frame: Image.Image, tip: tuple[int, int], progress: float) -> None:
    """Draw a small lily bud at the end of each newly grown stalk."""
    if progress <= 0:
        return
    x, y = tip
    fade = round(255 * progress)
    draw = ImageDraw.Draw(frame, "RGBA")
    draw.line((x, y + 5, x, y + 16), fill=STEM_COLOR, width=3)
    draw.polygon(((x, y - 23), (x + 8, y - 12), (x + 6, y + 1), (x, y + 6), (x - 6, y + 1), (x - 8, y - 12)),
                 fill=(195, 65, 111, fade), outline=(255, 187, 211, fade))
    draw.line((x, y - 17, x, y - 1), fill=(255, 196, 217, fade), width=2)
    draw.polygon(((x - 6, y + 2), (x - 2, y - 5), (x, y + 5), (x + 2, y - 5), (x + 6, y + 2)),
                 fill=STEM_COLOR)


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
        box = (1 - spec["bloom_box"][2], spec["bloom_box"][1], 1 - spec["bloom_box"][0], spec["bloom_box"][3])
    else:
        center = spec["center"]
        box = spec["bloom_box"]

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
        "bloom_box": box,
        "target_head": spec["head"],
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


def draw_bundle_connection(frame: Image.Image, start, end, progress: float) -> None:
    """Extend each photographed stem into the fixed bouquet base."""
    if progress <= 0:
        return
    # Draw outward from the shared bundle tie toward each flower stem.
    p0 = end
    p1 = (end[0] + (start[0] - end[0]) * 0.12, end[1] - 16)
    p2 = (start[0] + (end[0] - start[0]) * 0.18, start[1] + 25)
    p3 = start
    count = max(2, round(36 * progress))
    points = []
    for step in range(count + 1):
        t = step / 36
        u = 1 - t
        points.append((round(u**3 * p0[0] + 3 * u**2 * t * p1[0] + 3 * u * t**2 * p2[0] + t**3 * p3[0]),
                       round(u**3 * p0[1] + 3 * u**2 * t * p1[1] + 3 * u * t**2 * p2[1] + t**3 * p3[1])))
    ImageDraw.Draw(frame, "RGBA").line(points, fill=STEM_COLOR, width=6, joint="curve")


def draw_sprig_spine(frame: Image.Image, root, flower_join, progress: float) -> None:
    """Bridge any cutout gaps with one continuous, gently curved stalk."""
    if progress <= 0:
        return
    p0 = root
    p3 = flower_join
    dx, dy = p3[0] - p0[0], p3[1] - p0[1]
    p1 = (p0[0] + dx * 0.20, p0[1] + dy * 0.34)
    p2 = (p3[0] - dx * 0.12, p3[1] - dy * 0.28)
    count = max(2, round(40 * progress))
    points = []
    for step in range(count + 1):
        t = step / 40
        u = 1 - t
        points.append((round(u**3*p0[0] + 3*u**2*t*p1[0] + 3*u*t**2*p2[0] + t**3*p3[0]),
                       round(u**3*p0[1] + 3*u**2*t*p1[1] + 3*u*t**2*p2[1] + t**3*p3[1])))
    ImageDraw.Draw(frame, "RGBA").line(points, fill=STEM_COLOR, width=5, joint="curve")


def draw_gathered_stems(frame: Image.Image, progress: float) -> None:
    """Make the converged stalks read as one tied bundle below the bow."""
    if progress <= 0:
        return
    draw = ImageDraw.Draw(frame, "RGBA")
    tie_x, tie_y = BUNDLE_TIE
    tail_end = tie_y + round((756 - tie_y) * progress)
    for offset in (-20, -10, 0, 10, 20):
        draw.line((tie_x + offset * 0.05, tie_y + 5, tie_x + offset * 0.90 * progress, tail_end), fill=STEM_COLOR, width=3)


def draw_bow(frame: Image.Image, center: tuple[int, int], progress: float) -> None:
    """Draw a soft pink bouquet bow after the blooms finish opening."""
    if progress <= 0:
        return
    cx, cy = center
    fade = round(255 * progress)
    overlay = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay, "RGBA")

    def cubic_points(p0, p1, p2, p3, steps=16):
        pts = []
        for i in range(steps + 1):
            t = i / steps
            u = 1 - t
            pts.append((round(u**3*p0[0]+3*u**2*t*p1[0]+3*u*t**2*p2[0]+t**3*p3[0]),
                        round(u**3*p0[1]+3*u**2*t*p1[1]+3*u*t**2*p2[1]+t**3*p3[1])))
        return pts

    left_loop = cubic_points((cx-5,cy),(cx-24,cy-28),(cx-42,cy-45),(cx-59,cy-31))
    left_loop += cubic_points((cx-59,cy-31),(cx-77,cy-16),(cx-58,cy+13),(cx-31,cy+10))[1:]
    left_loop += cubic_points((cx-31,cy+10),(cx-17,cy+8),(cx-10,cy+3),(cx-5,cy))[1:]
    right_loop = [(2*cx-x,y) for x,y in left_loop]
    draw.polygon(left_loop, fill=(232,105,153,fade), outline=(255,205,221,fade))
    draw.polygon(right_loop, fill=(232,105,153,fade), outline=(255,205,221,fade))
    draw.line(cubic_points((cx-8,cy-2),(cx-28,cy-17),(cx-46,cy-35),(cx-56,cy-30)), fill=(255,202,219,fade), width=3)
    draw.line([(2*cx-x,y) for x,y in cubic_points((cx-8,cy-2),(cx-28,cy-17),(cx-46,cy-35),(cx-56,cy-30))], fill=(255,202,219,fade), width=3)

    left_tail = [(cx-8,cy+3),(cx-20,cy+12),(cx-39,cy+29),(cx-32,cy+58),(cx-18,cy+43),(cx-7,cy+18)]
    right_tail = [(2*cx-x,y) for x,y in left_tail]
    draw.polygon(left_tail, fill=(209,73,128,fade), outline=(255,196,217,fade))
    draw.polygon(right_tail, fill=(209,73,128,fade), outline=(255,196,217,fade))
    draw.line((cx-14,cy+12,cx-27,cy+45), fill=(255,190,211,fade), width=2)
    draw.line((cx+14,cy+12,cx+27,cy+45), fill=(255,190,211,fade), width=2)
    draw.ellipse((cx-11,cy-8,cx+11,cy+9), fill=(246,148,183,fade), outline=(255,222,232,fade), width=2)
    draw.arc((cx-8,cy-6,cx+4,cy+6), 190, 340, fill=(255,225,235,fade), width=2)
    frame.alpha_composite(overlay)


def apply_mask(image: Image.Image, mask: Image.Image) -> Image.Image:
    layer = image.copy()
    layer.putalpha(ImageChops.multiply(layer.getchannel("A"), mask))
    return layer


def build_animation(output: Path, fps: int = 12, quality: int = 88) -> None:
    missing = [spec["file"] for spec in SPRIG_LAYOUT if not (ASSETS / spec["file"]).exists()]
    if missing:
        raise FileNotFoundError(f"Missing lily sprig art: {', '.join(missing)}")

    sprigs = [prepare_sprig(spec) for spec in SPRIG_LAYOUT]
    total_seconds = 12.0 / PLAYBACK_SPEED
    frame_count = round(total_seconds * fps)
    frame_duration = round(1000 / fps)
    frames: list[Image.Image] = []

    for frame_index in range(frame_count):
        seconds = frame_index / fps * PLAYBACK_SPEED
        frame = Image.new("RGBA", CANVAS, (0, 0, 0, 0))
        bundle_roots = []

        # The five flower centers stay in a stationary fan-shaped bunch.
        # Stems and leaves appear first; each bloom opens in place.
        for index, sprig in enumerate(sprigs):
            width, height = sprig["size"]
            stem_progress = smoothstep((seconds - index * 0.34) / 2.25)
            leaf_progress = smoothstep((seconds - (2.25 + index * 0.14)) / 1.75)
            bloom_progress = max(0.0, min(1.0, (seconds - 5.0) / 2.6))
            left = round(sprig["target_head"][0] - sprig["center"][0] * width)
            top = round(sprig["target_head"][1] - sprig["center"][1] * height)
            root = (left + sprig["root"][0], top + sprig["root"][1])
            flower_join = (left + round(width * sprig["center"][0]),
                           top + round(height * sprig["head_cut"]))

            if stem_progress:
                stem_mask = reveal_band(sprig["size"], height * 0.70, height, stem_progress)
                stem_mask = ImageChops.multiply(sprig["stem_alpha"], stem_mask)
                stem_layer = Image.new("RGBA", sprig["size"], STEM_COLOR)
                stem_layer.putalpha(stem_mask)
                composite_at(frame, stem_layer, (left, top))
                draw_sprig_spine(frame, root, flower_join, stem_progress)
                bud_progress = smoothstep((seconds - 2.1) / 0.8) * (1.0 - bloom_progress)
                draw_closed_bud(frame, flower_join, bud_progress)
                bundle_roots.append((root, stem_progress))

            if leaf_progress:
                leaf_mask = reveal_band(sprig["size"], height * sprig["head_cut"], height * 0.70, leaf_progress)
                composite_at(frame, apply_mask(sprig["image"], ImageChops.multiply(sprig["leaf_alpha"], leaf_mask)), (left, top))

            if bloom_progress:
                head_layer, anchor = bloom_and_stem_reveal(sprig, bloom_progress)
                flower_x = left + round(width * sprig["center"][0])
                flower_y = top + round(height * sprig["center"][1])
                bloom_left = flower_x - anchor[0]
                bloom_top = flower_y - anchor[1]
                composite_at(frame, head_layer, (bloom_left, bloom_top))
                context_progress = smoothstep((bloom_progress - 0.88) / 0.12)
                if context_progress:
                    context = apply_mask(sprig["image"], sprig["head_alpha"])
                    context.putalpha(context.getchannel("A").point(lambda value: round(value * context_progress)))
                    composite_at(frame, context, (left, top))

        for root, tie_progress in bundle_roots:
            draw_bundle_connection(frame, root, BUNDLE_TIE, tie_progress)
        draw_gathered_stems(frame, max((progress for _, progress in bundle_roots), default=0.0))
        bow_progress = smoothstep((seconds - 9.0) / 1.2)
        draw_bow(frame, BUNDLE_TIE, bow_progress)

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
    preview_frames = [frame.resize((240, 360), Image.Resampling.LANCZOS) for frame in frames]
    preview = ASSETS / "foRMyoNeAAndonly-assembled.gif"
    preview_frames[0].save(
        preview,
        format="GIF",
        save_all=True,
        append_images=preview_frames[1:],
        duration=frame_duration,
        loop=0,
        optimize=False,
        disposal=2,
    )
    print(f"Built {output.relative_to(ROOT)} and {preview.relative_to(ROOT)} ({len(frames)} frames, {total_seconds:.1f}s, matching the reference pacing).")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--fps", type=int, default=12)
    parser.add_argument("--quality", type=int, default=88)
    args = parser.parse_args()
    build_animation(args.output, args.fps, args.quality)


if __name__ == "__main__":
    main()
