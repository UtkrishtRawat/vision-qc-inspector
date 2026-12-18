"""Thresholding and connected components.

Small implementations, but enough for the synthetic parts used here.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import List, Sequence, Tuple

from .image import GrayImage


@dataclass(frozen=True)
class Component:
    """Measurements for one connected region."""

    area: int
    min_x: int
    min_y: int
    max_x: int
    max_y: int
    centroid_x: float
    centroid_y: float
    touches_border: bool

    @property
    def width(self) -> int:
        return self.max_x - self.min_x + 1

    @property
    def height(self) -> int:
        return self.max_y - self.min_y + 1

    @property
    def bbox_area(self) -> int:
        return self.width * self.height

    @property
    def extent(self) -> float:
        """How much of the bounding box the component fills."""

        return self.area / self.bbox_area if self.bbox_area else 0.0

    @property
    def aspect_ratio(self) -> float:
        return self.width / self.height if self.height else 0.0


def threshold_mask(image: GrayImage, threshold: int, *, above: bool = True) -> List[List[bool]]:
    """Return a boolean mask for pixels above (or below) a threshold."""

    if above:
        return [[value > threshold for value in row] for row in image.pixels]
    return [[value < threshold for value in row] for row in image.pixels]


def connected_components(mask: Sequence[Sequence[bool]]) -> List[Component]:
    """Find 4-connected components with a simple BFS."""

    if not mask or not mask[0]:
        return []

    height = len(mask)
    width = len(mask[0])
    visited = [[False for _ in range(width)] for _ in range(height)]
    components: List[Component] = []

    for start_y in range(height):
        for start_x in range(width):
            if not mask[start_y][start_x] or visited[start_y][start_x]:
                continue

            queue: deque[Tuple[int, int]] = deque([(start_x, start_y)])
            visited[start_y][start_x] = True
            area = 0
            sum_x = 0
            sum_y = 0
            min_x = max_x = start_x
            min_y = max_y = start_y
            touches_border = False

            while queue:
                x, y = queue.popleft()
                area += 1
                sum_x += x
                sum_y += y
                min_x = min(min_x, x)
                max_x = max(max_x, x)
                min_y = min(min_y, y)
                max_y = max(max_y, y)
                if x == 0 or y == 0 or x == width - 1 or y == height - 1:
                    touches_border = True

                for next_x, next_y in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if (
                        0 <= next_x < width
                        and 0 <= next_y < height
                        and mask[next_y][next_x]
                        and not visited[next_y][next_x]
                    ):
                        visited[next_y][next_x] = True
                        queue.append((next_x, next_y))

            components.append(
                Component(
                    area=area,
                    min_x=min_x,
                    min_y=min_y,
                    max_x=max_x,
                    max_y=max_y,
                    centroid_x=sum_x / area,
                    centroid_y=sum_y / area,
                    touches_border=touches_border,
                )
            )

    return sorted(components, key=lambda component: component.area, reverse=True)


def count_mask(mask: Sequence[Sequence[bool]]) -> int:
    return sum(1 for row in mask for value in row if value)
