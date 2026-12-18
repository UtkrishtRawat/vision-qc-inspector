"""Grayscale image type and ASCII PGM (P2) loading/saving.

I kept this separate from the inspection code so a camera/OpenCV adapter can
be added later without changing the rules.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Sequence


@dataclass
class GrayImage:
    """A grayscale image stored as rows of integers in the range 0-255."""

    width: int
    height: int
    pixels: List[List[int]]

    def __post_init__(self) -> None:
        if self.width <= 0 or self.height <= 0:
            raise ValueError("image dimensions must be positive")
        if len(self.pixels) != self.height:
            raise ValueError("pixel rows do not match image height")
        for row in self.pixels:
            if len(row) != self.width:
                raise ValueError("pixel columns do not match image width")
            for value in row:
                if not 0 <= value <= 255:
                    raise ValueError("pixel values must be between 0 and 255")

    @classmethod
    def filled(cls, width: int, height: int, value: int) -> "GrayImage":
        return cls(width, height, [[value for _ in range(width)] for _ in range(height)])

    def copy(self) -> "GrayImage":
        return GrayImage(self.width, self.height, [row[:] for row in self.pixels])

    def get(self, x: int, y: int) -> int:
        return self.pixels[y][x]

    def set(self, x: int, y: int, value: int) -> None:
        if 0 <= x < self.width and 0 <= y < self.height:
            self.pixels[y][x] = max(0, min(255, int(value)))

    def rows(self) -> Iterable[Sequence[int]]:
        return self.pixels


def _tokens(text: str) -> List[str]:
    """Split PGM text into tokens, removing ``#`` comments."""

    result: List[str] = []
    for line in text.splitlines():
        if "#" in line:
            line = line[: line.index("#")]
        result.extend(line.split())
    return result


def load_pgm(path: str | Path) -> GrayImage:
    """Load an ASCII PGM (P2) image. Binary P5 is not supported."""

    text = Path(path).read_text(encoding="utf-8")
    tokens = _tokens(text)
    if len(tokens) < 4 or tokens[0] != "P2":
        raise ValueError(f"{path} is not an ASCII PGM (P2) image")

    width = int(tokens[1])
    height = int(tokens[2])
    max_value = int(tokens[3])
    values = [int(token) for token in tokens[4:]]

    if max_value <= 0:
        raise ValueError("PGM max value must be positive")
    if len(values) != width * height:
        raise ValueError(
            f"expected {width * height} pixels in {path}, found {len(values)}"
        )

    # Keep everything in the usual 0-255 range.
    if max_value != 255:
        values = [round(value * 255 / max_value) for value in values]

    pixels = [values[row * width : (row + 1) * width] for row in range(height)]
    return GrayImage(width, height, pixels)


def save_pgm(image: GrayImage, path: str | Path) -> None:
    """Save an image as ASCII PGM (P2), one image row per text line."""

    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    lines = ["P2", f"{image.width} {image.height}", "255"]
    lines.extend(" ".join(str(value) for value in row) for row in image.pixels)
    destination.write_text("\n".join(lines) + "\n", encoding="utf-8")
