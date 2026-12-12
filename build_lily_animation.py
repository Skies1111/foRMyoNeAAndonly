#!/usr/bin/env python3
"""Draw and assemble a bunch of pink Stargazer lilies with Python/Pillow."""

from __future__ import annotations

import argparse
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter


ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
DEFAULT_OUTPUT = ASSETS / "lily-opening.webp"
SIZE = (512, 768)

# Each lily grows from a loose position into this clustered final arrangement.
START_ROOTS = [(82, 720), (170, 714), (256, 721), (342, 714), (430, 720)]
FINAL_ROOTS = [(218, 704), (238, 699), (256, 706), (276, 699), (296, 704)]
START_HEADS = [(122, 278), (198, 223), (256, 193), (322, 245), (390, 300)]
FINAL_HEADS = [(164, 276), (235, 207), (304, 240), (220, 341), (354, 319)]
STEM_LENGTHS = [1.00, 0.94, 1.08, 0.98, 0.92]
PETAL_ROTATIONS = [-10, 9, 2, 15, -14]


def clamp(value: float) -> float:
    return max(0.0, min(1.0, value))


def smoothstep(value: float) -> float:
    value = clamp(value)
    return value * value * (3 - 2 * value)


def mix(a: float, b: float, amount: float) -> float:
    return a + (b - a) * amount


def cubic(p0, p1, p2, p3, t: float) -> tuple[float, float]:
    u = 1 - t
    return (
        u**3 * p0[0] + 3 * u**2 * t * p1[0] + 3 * u * t**2 * p2[0] + t**3 * p3[0],
        u**3 * p0[1] + 3 * u**2 * t * p1[1] + 3 * u * t**2 * p2[1] + t**3 * p3[1],
    )


def cubic_path(p0, p1, p2, p3, progress: float, steps: int = 54):
    count = max(1, round(steps * clamp(progress)))
    return [cubic(p0, p1, p2, p3, n / steps) for n in range(count + 1)]


def path_point(points, progress: float):
    position = clamp(progress) * (len(points) - 1)
    index = min(len(points) - 2, int(position))
    local = position - index
    a, b = points[index], points[index + 1]
    return (mix(a[0], b[0], local), mix(a[1], b[1], local)), math.atan2(b[1] - a[1], b[0] - a[0])


def draw_stem(frame: Image.Image, path, progress: float, flower_index: int) -> None:
    if progress <= 0:
        return
    draw = ImageDraw.Draw(frame, "RGBA")
    points = [(round(x), round(y)) for x, y in path]
    draw.line(points, fill=(28, 75, 43, 255), width=6, joint="curve")
    draw.line([(x - 1, y) for x, y in points], fill=(94, 143, 67, 245), width=3, joint="curve")
    draw.line([(x - 2, y) for x, y in points], fill=(174, 190, 105, 150), width=1, joint="curve")
    for knot in (0.18, 0.38, 0.58, 0.78):
        if knot < progress:
            (x, y), _ = path_point(path, knot)
            draw.ellipse((x - 2, y - 1, x + 2, y + 2), fill=(174, 178, 90, 185))


def draw_leaf(frame: Image.Image, base, angle: float, length: float, width: float, progress: float) -> None:
    progress = clamp(progress)
    if progress < 0.06:
        return
    length *= progress
    width *= progress
    direction = (math.cos(angle), math.sin(angle))
    normal = (-direction[1], direction[0])

    def point(along: float, across: float):
        return (base[0] + direction[0] * length * along + normal[0] * width * across,
                base[1] + direction[1] * length * along + normal[1] * width * across)

    upper = [cubic(point(0, 0), point(0.28, -0.58), point(0.78, -0.43), point(1, 0), t / 22) for t in range(23)]
    lower = [cubic(point(1, 0), point(0.76, 0.46), point(0.25, 0.58), point(0, 0), t / 22) for t in range(23)]
    outline = [(round(x), round(y)) for x, y in upper + lower]
    draw = ImageDraw.Draw(frame, "RGBA")
    draw.polygon(outline, fill=(21, 74, 43, 245))
    inner = [point(t, 0) for t in (0.05, 0.24, 0.52, 0.79, 0.97)]
    draw.line([(round(x), round(y)) for x, y in inner], fill=(100, 151, 77, 235), width=2)
    draw.line([(round(x - normal[0] * 2), round(y - normal[1] * 2)) for x, y in inner], fill=(173, 190, 111, 100), width=1)
    for t in (0.30, 0.46, 0.62, 0.76):
        center = point(t, 0)
        for side in (-1, 1):
            end = point(t + 0.13, side * 0.30)
            draw.line((center, end), fill=(123, 164, 91, 150), width=1)
    draw.line(outline[:22], fill=(44, 105, 59, 210), width=1)


def petal_outline(center, angle: float, length: float, width: float):
    direction = (math.cos(angle), math.sin(angle))
    normal = (-direction[1], direction[0])

    def pt(along: float, across: float):
        return (center[0] + direction[0] * length * along + normal[0] * width * across,
                center[1] + direction[1] * length * along + normal[1] * width * across)

    left = [cubic(pt(0, -0.12), pt(0.18, -0.96), pt(0.78, -0.78), pt(1, 0), t / 28) for t in range(29)]
    right = [cubic(pt(1, 0), pt(0.78, 0.78), pt(0.18, 0.96), pt(0, 0.12), t / 28) for t in range(29)]
    return left + right


def draw_petal(frame: Image.Image, center, angle: float, length: float, width: float, flower: int, petal: int) -> None:
    outline = petal_outline(center, angle, length, width)
    polygon = [(round(x), round(y)) for x, y in outline]
    draw = ImageDraw.Draw(frame, "RGBA")
    draw.polygon(polygon, fill=(255, 195, 211, 255))

    direction = (math.cos(angle), math.sin(angle))
    normal = (-direction[1], direction[0])

    def pt(along: float, across: float):
        return (center[0] + direction[0] * length * along + normal[0] * width * across,
                center[1] + direction[1] * length * along + normal[1] * width * across)

    inner = [pt(t, across) for t, across in ((0.08, -0.24), (0.25, -0.84), (0.68, -0.66), (0.93, -0.08))]
    inner += [pt(t, across) for t, across in ((0.68, 0.66), (0.25, 0.84), (0.08, 0.24))]
    draw.polygon([(round(x), round(y)) for x, y in inner], fill=(237, 66, 126, 245))

    glow = [pt(t, across) for t, across in ((0.08, -0.12), (0.20, -0.40), (0.53, -0.31), (0.78, -0.06))]
    glow += [pt(t, across) for t, across in ((0.53, 0.31), (0.20, 0.40), (0.08, 0.12))]
    draw.polygon([(round(x), round(y)) for x, y in glow], fill=(255, 152, 181, 220))

    throat = [pt(t, across) for t, across in ((0.02, -0.16), (0.16, -0.25), (0.30, -0.12), (0.36, 0))]
    throat += [pt(t, across) for t, across in ((0.30, 0.12), (0.16, 0.25), (0.02, 0.16))]
    draw.polygon([(round(x), round(y)) for x, y in throat], fill=(255, 225, 173, 245))

    vein = [pt(t, 0) for t in (0.03, 0.22, 0.51, 0.79, 0.99)]
    draw.line([(round(x), round(y)) for x, y in vein], fill=(255, 225, 230, 240), width=2)
    for t, side in ((0.24, -1), (0.39, 1), (0.54, -1), (0.68, 1), (0.79, -1)):
        a = pt(t, 0)
        b = pt(t + 0.11, side * 0.28)
        draw.line((a, b), fill=(255, 205, 219, 185), width=1)

    # Fine Stargazer freckles, densest near the throat of each petal.
    rng = random.Random(810 + flower * 31 + petal * 17)
    for _ in range(26):
        t = rng.uniform(0.20, 0.73)
        across = rng.uniform(-0.45, 0.45) * (0.25 + 0.75 * math.sin(math.pi * t))
        x, y = pt(t, across)
        radius = rng.choice((0.7, 1.0, 1.25, 1.5))
        color = rng.choice(((114, 20, 57, 215), (145, 31, 68, 205), (89, 24, 49, 180)))
        draw.ellipse((x - radius, y - radius * 1.25, x + radius, y + radius * 1.25), fill=color)

    edge = [pt(t, side) for t, side in ((0.86, -0.18), (0.96, -0.05), (1, 0), (0.96, 0.05), (0.86, 0.18))]
    draw.line([(round(x), round(y)) for x, y in edge], fill=(255, 236, 240, 235), width=2)


def draw_stamens(frame: Image.Image, center, flower_index: int, amount: float) -> None:
    if amount < 0.18:
        return
    draw = ImageDraw.Draw(frame, "RGBA")
    cx, cy = center
    amount = smoothstep((amount - 0.18) / 0.82)
    for i in range(6):
        angle = -math.pi / 2 + i * math.tau / 6 + flower_index * 0.15
        reach = (30 + (i % 3) * 5) * amount
        start = (cx, cy + 2)
        end = (cx + math.cos(angle) * reach, cy + math.sin(angle) * reach)
        control = (cx + math.cos(angle + 0.35) * reach * 0.5,
                   cy + math.sin(angle + 0.35) * reach * 0.45 + 4)
        path = [cubic(start, control, control, end, n / 16) for n in range(17)]
        draw.line([(round(x), round(y)) for x, y in path], fill=(241, 215, 138, 245), width=2)
        radius = 4.0
        draw.ellipse((end[0] - radius, end[1] - radius * 0.6, end[0] + radius, end[1] + radius * 0.6), fill=(177, 84, 35, 255))
        draw.ellipse((end[0] - 2, end[1] - 1.3, end[0] + 1, end[1] + 1.3), fill=(242, 166, 67, 255))


def draw_bud(frame: Image.Image, center, progress: float, flower_index: int) -> None:
    if progress <= 0:
        return
    draw = ImageDraw.Draw(frame, "RGBA")
    cx, cy = center
    length = 37 * progress
    width = 12 * progress
    tip = (cx + (flower_index % 3 - 1) * 3, cy - length)
    body = [
        (cx - width * 0.45, cy + 3),
        (cx - width * 0.72, cy - length * 0.35),
        (cx - width * 0.25, cy - length * 0.82),
        tip,
        (cx + width * 0.24, cy - length * 0.80),
        (cx + width * 0.75, cy - length * 0.34),
        (cx + width * 0.45, cy + 3),
    ]
    draw.polygon([(round(x), round(y)) for x, y in body], fill=(231, 91, 140, 255))
    draw.line((cx, cy + 1, tip[0], tip[1] + 3), fill=(255, 189, 208, 230), width=max(1, round(width * 0.14)))
    draw.line((cx - width * 0.48, cy, cx, cy + 9, cx + width * 0.48, cy), fill=(77, 126, 53, 255), width=3)


def draw_lily(frame: Image.Image, center, progress: float, flower_index: int) -> None:
    if progress <= 0:
        return
    cx, cy = center
    rotation = math.radians(PETAL_ROTATIONS[flower_index])
    # Draw the back-facing tepals first so the center sits naturally on top.
    petal_order = (1, 4, 2, 5, 0, 3)
    for rank, petal_index in enumerate(petal_order):
        petal_progress = smoothstep((progress - rank * 0.035) / 0.84)
        if petal_progress < 0.05:
            continue
        angle = -math.pi / 2 + petal_index * math.tau / 6 + rotation
        base_length = 82 + ((flower_index * 7 + petal_index * 9) % 25)
        base_width = 39 + ((flower_index * 5 + petal_index * 6) % 15)
        length = 8 + base_length * petal_progress
        width = 3 + base_width * petal_progress
        draw_petal(frame, center, angle, length, width, flower_index, petal_index)

    draw = ImageDraw.Draw(frame, "RGBA")
    core_radius = 8 + 5 * smoothstep(progress)
    draw.ellipse((cx - core_radius, cy - core_radius * 0.75, cx + core_radius, cy + core_radius * 0.75), fill=(236, 181, 79, 255))
    draw.ellipse((cx - core_radius * 0.55, cy - core_radius * 0.38, cx + core_radius * 0.55, cy + core_radius * 0.38), fill=(115, 83, 35, 255))
    draw_stamens(frame, center, flower_index, progress)


def create_frames(fps: int = 12, duration: float = 12.0) -> list[Image.Image]:
    frames: list[Image.Image] = []
    count = round(fps * duration)
    leaf_specs = [(0.36, -1, 62, 25), (0.48, 1, 76, 30), (0.60, -1, 55, 23), (0.72, 1, 66, 26)]

    for frame_index in range(count):
        seconds = frame_index / fps
        frame = Image.new("RGBA", SIZE, (0, 0, 0, 0))
        stem_states = []

        for i in range(5):
            gather = smoothstep((seconds - (4.0 + i * 0.12)) / 2.65)
            root = (mix(START_ROOTS[i][0], FINAL_ROOTS[i][0], gather),
                    mix(START_ROOTS[i][1], FINAL_ROOTS[i][1], gather))
            head = (mix(START_HEADS[i][0], FINAL_HEADS[i][0], gather),
                    mix(START_HEADS[i][1], FINAL_HEADS[i][1], gather))
            stem_end = (head[0], head[1] + 31)
            p0 = root
            p1 = (mix(root[0], head[0], 0.12) + (i - 2) * 13, root[1] - 138)
            p2 = (mix(root[0], head[0], 0.82) + (2 - i) * 9, head[1] + 152)
            path = [cubic(p0, p1, p2, stem_end, t / 64) for t in range(65)]
            stem_progress = smoothstep((seconds - i * 0.34) / 2.30)
            draw_stem(frame, path, stem_progress, i)
            stem_states.append((path, root, head, stem_progress))

        for i, (path, root, head, stem_progress) in enumerate(stem_states):
            leaf_start = 2.20 + i * 0.16
            for leaf_index, (anchor_t, side, length, width) in enumerate(leaf_specs):
                leaf_progress = smoothstep((seconds - (leaf_start + leaf_index * 0.18)) / 0.48)
                leaf_progress = min(leaf_progress, clamp((stem_progress - anchor_t + 0.22) / 0.22))
                if leaf_progress <= 0.02:
                    continue
                base, tangent = path_point(path, anchor_t)
                angle = tangent + side * (0.90 + 0.10 * ((i + leaf_index) % 2))
                draw_leaf(frame, base, angle, length, width, leaf_progress)

        for i, (_, _, head, stem_progress) in enumerate(stem_states):
            bud_progress = smoothstep((seconds - (3.10 + i * 0.25)) / 0.55)
            bloom_progress = smoothstep((seconds - (4.85 + i * 0.57)) / 1.55)
            if stem_progress > 0.82:
                draw_bud(frame, (head[0], head[1] + 20), bud_progress * (1 - smoothstep(bloom_progress * 1.4)), i)
            draw_lily(frame, head, bloom_progress, i)

        frames.append(frame)
    return frames


def build_animation(output: Path, fps: int = 12, quality: int = 90) -> None:
    duration = 12.0
    frames = create_frames(fps, duration)
    output.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(
        output,
        format="WEBP",
        save_all=True,
        append_images=frames[1:],
        duration=round(1000 / fps),
        loop=1,
        quality=quality,
        method=5,
        lossless=False,
        minimize_size=True,
    )
    print(f"Drew {output.relative_to(ROOT)} in Python ({len(frames)} frames, {duration:.1f}s, {SIZE[0]}×{SIZE[1]}).")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--fps", type=int, default=12)
    parser.add_argument("--quality", type=int, default=90)
    args = parser.parse_args()
    build_animation(args.output, args.fps, args.quality)


if __name__ == "__main__":
    main()
