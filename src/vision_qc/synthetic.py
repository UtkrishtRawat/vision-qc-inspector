"""Generate synthetic sheet-metal parts.

The part is just a bright plate with four holes on a dark background. Keeping
it simple makes it easier to check whether the inspector is behaving.
"""

from __future__ import annotations

import csv
import math
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

from .image import GrayImage, save_pgm

IMAGE_WIDTH = 160
IMAGE_HEIGHT = 120
PART_X = 20
PART_Y = 25
PART_WIDTH = 120
PART_HEIGHT = 70
HOLE_CENTERS = ((40, 45), (120, 45), (40, 75), (120, 75))
HOLE_RADIUS = 7

BACKGROUND = 35
METAL = 185
DARK_FEATURE = 30

DEFECT_TYPES = (
    "clean",
    "scratch",
    "dent_blob",
    "missing_hole",
    "extra_hole",
    "edge_damage",
)


@dataclass(frozen=True)
class GeneratedSample:
    filename: str
    defect_type: str
    seed: int


def _draw_circle(image: GrayImage, center_x: int, center_y: int, radius: int, value: int) -> None:
    for y in range(center_y - radius, center_y + radius + 1):
        for x in range(center_x - radius, center_x + radius + 1):
            if (x - center_x) ** 2 + (y - center_y) ** 2 <= radius**2:
                image.set(x, y, value)


def _draw_ellipse(
    image: GrayImage,
    center_x: int,
    center_y: int,
    radius_x: int,
    radius_y: int,
    value: int,
) -> None:
    for y in range(center_y - radius_y, center_y + radius_y + 1):
        for x in range(center_x - radius_x, center_x + radius_x + 1):
            if ((x - center_x) / radius_x) ** 2 + ((y - center_y) / radius_y) ** 2 <= 1:
                image.set(x, y, value)


def _draw_thick_line(
    image: GrayImage,
    x1: int,
    y1: int,
    x2: int,
    y2: int,
    thickness: int,
    value: int,
) -> None:
    steps = max(abs(x2 - x1), abs(y2 - y1), 1)
    radius = max(0, thickness // 2)
    for step in range(steps + 1):
        x = round(x1 + (x2 - x1) * step / steps)
        y = round(y1 + (y2 - y1) * step / steps)
        _draw_circle(image, x, y, radius, value)


def generate_part(defect_type: str, seed: int = 42) -> GrayImage:
    """Generate one synthetic part image with the requested defect."""

    if defect_type not in DEFECT_TYPES:
        raise ValueError(f"unknown defect type: {defect_type}")

    rng = random.Random(seed)
    image = GrayImage.filled(IMAGE_WIDTH, IMAGE_HEIGHT, BACKGROUND)

    # Small brightness gradient so the plate is not perfectly flat.
    for y in range(PART_Y, PART_Y + PART_HEIGHT):
        for x in range(PART_X, PART_X + PART_WIDTH):
            gradient = round((x - PART_X) / PART_WIDTH * 10)
            image.set(x, y, METAL + gradient)

    missing_index = rng.randrange(len(HOLE_CENTERS)) if defect_type == "missing_hole" else -1
    for index, (center_x, center_y) in enumerate(HOLE_CENTERS):
        if index != missing_index:
            _draw_circle(image, center_x, center_y, HOLE_RADIUS, DARK_FEATURE)

    if defect_type == "scratch":
        # Keep it away from the holes, otherwise it merges with a hole.
        y_offset = rng.choice((-4, 0, 4))
        _draw_thick_line(image, 58, 82 + y_offset, 104, 40 + y_offset, 3, DARK_FEATURE)
    elif defect_type == "dent_blob":
        _draw_ellipse(image, 80, 60, 13, 9, 55)
    elif defect_type == "extra_hole":
        _draw_circle(image, 80, 60, 6, DARK_FEATURE)
    elif defect_type == "edge_damage":
        # Notch in the top edge. This joins the background, so the inspector
        # has to spot it from missing plate area.
        notch_x = rng.choice((66, 76, 86))
        for y in range(PART_Y, PART_Y + 13):
            inset = round((y - PART_Y) * 0.45)
            for x in range(notch_x + inset, notch_x + 20 - inset):
                image.set(x, y, BACKGROUND)

    # A little noise, but not enough to break the threshold.
    for y in range(image.height):
        for x in range(image.width):
            image.set(x, y, image.get(x, y) + rng.randint(-4, 4))

    return image


def generate_dataset(
    output_dir: str | Path,
    count_per_type: int = 2,
    seed: int = 42,
) -> List[GeneratedSample]:
    """Generate a balanced sample set and a CSV manifest with ground truth."""

    if count_per_type <= 0:
        raise ValueError("count_per_type must be positive")

    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    samples: List[GeneratedSample] = []

    for defect_type in DEFECT_TYPES:
        for index in range(1, count_per_type + 1):
            sample_seed = seed + len(samples) * 17
            filename = f"{defect_type}_{index:02d}.pgm"
            save_pgm(generate_part(defect_type, sample_seed), destination / filename)
            samples.append(GeneratedSample(filename, defect_type, sample_seed))

    manifest_path = destination / "manifest.csv"
    with manifest_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["filename", "ground_truth", "seed"])
        writer.writeheader()
        for sample in samples:
            writer.writerow(
                {
                    "filename": sample.filename,
                    "ground_truth": sample.defect_type,
                    "seed": sample.seed,
                }
            )

    return samples


def expected_hole_offsets() -> List[Dict[str, int]]:
    """Hole positions relative to the part bounding box, for documentation."""

    return [
        {"x": center_x - PART_X, "y": center_y - PART_Y}
        for center_x, center_y in HOLE_CENTERS
    ]


def hole_area_estimate() -> float:
    return math.pi * HOLE_RADIUS**2
