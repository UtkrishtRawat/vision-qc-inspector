"""Rule-based inspection for the synthetic sheet-metal part.

This is a student project, not a validated factory system. The rules are kept
visible instead of hiding everything behind a model.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

from .image import GrayImage, load_pgm
from .processing import Component, connected_components, threshold_mask


@dataclass(frozen=True)
class InspectionConfig:
    """Expected part geometry and rule thresholds."""

    threshold: int = 100
    expected_width: int = 120
    expected_height: int = 70
    dimension_tolerance: int = 3
    # Hole centres measured from the top-left corner of the part bounding box.
    expected_hole_offsets: Tuple[Tuple[int, int], ...] = (
        (20, 20),
        (100, 20),
        (20, 50),
        (100, 50),
    )
    hole_match_tolerance: float = 6.0
    min_hole_area: int = 70
    max_hole_area: int = 190
    min_component_area: int = 25
    edge_missing_area_threshold: int = 80


@dataclass
class Defect:
    type: str
    detail: str
    measurements: Dict[str, float | int] = field(default_factory=dict)


@dataclass
class InspectionResult:
    filename: str
    status: str  # "pass" or "fail"
    defects: List[Defect]
    measurements: Dict[str, float | int]

    def to_dict(self) -> Dict[str, object]:
        return {
            "filename": self.filename,
            "status": self.status,
            "defects": [asdict(defect) for defect in self.defects],
            "measurements": self.measurements,
        }

    @property
    def defect_types(self) -> List[str]:
        return [defect.type for defect in self.defects]


def _is_hole_like(component: Component, config: InspectionConfig) -> bool:
    return (
        config.min_hole_area <= component.area <= config.max_hole_area
        and 10 <= component.width <= 18
        and 10 <= component.height <= 18
        and 0.6 <= component.aspect_ratio <= 1.6
        and component.extent >= 0.5
    )


def _classify_dark_component(component: Component) -> str:
    """Classify a non-hole dark region from its shape."""

    longest_side = max(component.width, component.height)
    if longest_side >= 25 and component.extent < 0.3:
        return "scratch"
    if component.area >= 200 and component.extent >= 0.45:
        return "dent_blob"
    return "surface_defect"


def inspect_image(
    image: GrayImage,
    filename: str = "<memory>",
    config: InspectionConfig | None = None,
) -> InspectionResult:
    """Inspect one grayscale image and return pass/fail plus measurements."""

    cfg = config or InspectionConfig()
    defects: List[Defect] = []

    bright_mask = threshold_mask(image, cfg.threshold, above=True)
    bright_components = connected_components(bright_mask)
    if not bright_components:
        return InspectionResult(
            filename=filename,
            status="fail",
            defects=[Defect("part_not_found", "No bright part region was detected.")],
            measurements={"part_area_px": 0},
        )

    part = bright_components[0]
    part_width = part.width
    part_height = part.height

    if (
        abs(part_width - cfg.expected_width) > cfg.dimension_tolerance
        or abs(part_height - cfg.expected_height) > cfg.dimension_tolerance
    ):
        defects.append(
            Defect(
                "dimension_mismatch",
                "Part bounding box is outside the expected size tolerance.",
                {"width_px": part_width, "height_px": part_height},
            )
        )

    dark_mask = threshold_mask(image, cfg.threshold, above=False)
    dark_components = connected_components(dark_mask)

    # Dark regions inside the plate. The background is dark too, but it
    # touches the image border, so it gets filtered out here.
    interior_components = [
        component
        for component in dark_components
        if not component.touches_border
        and component.area >= cfg.min_component_area
        and part.min_x <= component.centroid_x <= part.max_x
        and part.min_y <= component.centroid_y <= part.max_y
    ]

    hole_like = [c for c in interior_components if _is_hole_like(c, cfg)]
    non_hole = [c for c in interior_components if c not in hole_like]

    expected_centers = [
        (part.min_x + offset_x, part.min_y + offset_y)
        for offset_x, offset_y in cfg.expected_hole_offsets
    ]

    matched_holes: List[Component] = []
    missing_positions: List[Tuple[int, int]] = []
    for expected_x, expected_y in expected_centers:
        candidates = [
            component
            for component in hole_like
            if component not in matched_holes
            and math.hypot(component.centroid_x - expected_x, component.centroid_y - expected_y)
            <= cfg.hole_match_tolerance
        ]
        if candidates:
            nearest = min(
                candidates,
                key=lambda c: math.hypot(c.centroid_x - expected_x, c.centroid_y - expected_y),
            )
            matched_holes.append(nearest)
        else:
            missing_positions.append((expected_x, expected_y))

    for expected_x, expected_y in missing_positions:
        defects.append(
            Defect(
                "missing_hole",
                "No drilled hole was found at an expected position.",
                {"expected_x": expected_x, "expected_y": expected_y},
            )
        )

    extra_holes = [component for component in hole_like if component not in matched_holes]
    for component in extra_holes:
        defects.append(
            Defect(
                "extra_hole",
                "A hole-like region was found away from the expected hole positions.",
                {
                    "centroid_x": round(component.centroid_x, 2),
                    "centroid_y": round(component.centroid_y, 2),
                    "area_px": component.area,
                },
            )
        )

    for component in non_hole:
        defect_type = _classify_dark_component(component)
        defects.append(
            Defect(
                defect_type,
                "A dark surface region does not match the expected hole shape.",
                {
                    "centroid_x": round(component.centroid_x, 2),
                    "centroid_y": round(component.centroid_y, 2),
                    "area_px": component.area,
                    "width_px": component.width,
                    "height_px": component.height,
                    "extent": round(component.extent, 3),
                },
            )
        )

    # Edge damage connects to the background, so it will not show up as its
    # own component. I estimate it from plate area that is missing after
    # accounting for holes and other interior dark regions.
    interior_dark_area = sum(component.area for component in interior_components)
    unexplained_missing_area = part.bbox_area - part.area - interior_dark_area
    if unexplained_missing_area > cfg.edge_missing_area_threshold:
        defects.append(
            Defect(
                "edge_damage",
                "A noticeable part of the plate outline is missing.",
                {"missing_area_px": unexplained_missing_area},
            )
        )

    measurements: Dict[str, float | int] = {
        "image_width_px": image.width,
        "image_height_px": image.height,
        "part_min_x": part.min_x,
        "part_min_y": part.min_y,
        "part_width_px": part_width,
        "part_height_px": part_height,
        "part_area_px": part.area,
        "part_bbox_area_px": part.bbox_area,
        "part_fill_ratio": round(part.area / part.bbox_area, 4) if part.bbox_area else 0,
        "expected_holes": len(expected_centers),
        "matched_holes": len(matched_holes),
        "extra_holes": len(extra_holes),
        "interior_dark_components": len(interior_components),
        "unexplained_missing_area_px": unexplained_missing_area,
        "defect_count": len(defects),
    }

    return InspectionResult(
        filename=filename,
        status="pass" if not defects else "fail",
        defects=defects,
        measurements=measurements,
    )


def inspect_file(path: str | Path, config: InspectionConfig | None = None) -> InspectionResult:
    image_path = Path(path)
    return inspect_image(load_pgm(image_path), filename=image_path.name, config=config)


def inspect_batch(
    input_dir: str | Path,
    config: InspectionConfig | None = None,
) -> List[InspectionResult]:
    """Inspect every ``.pgm`` file in a directory, sorted by filename."""

    directory = Path(input_dir)
    if not directory.is_dir():
        raise NotADirectoryError(f"input directory does not exist: {directory}")
    return [inspect_file(path, config=config) for path in sorted(directory.glob("*.pgm"))]
