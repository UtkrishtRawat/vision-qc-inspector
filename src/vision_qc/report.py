"""CSV, JSON, Markdown and SVG report generation."""

from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path
from typing import Dict, List, Sequence
from xml.sax.saxutils import escape

from .inspector import InspectionResult


def summarise(results: Sequence[InspectionResult]) -> Dict[str, object]:
    defect_counts: Counter[str] = Counter()
    for result in results:
        defect_counts.update(result.defect_types)
    passed = sum(1 for result in results if result.status == "pass")
    return {
        "total": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "defect_counts": dict(sorted(defect_counts.items())),
    }


def write_csv(results: Sequence[InspectionResult], path: str | Path) -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "filename",
        "status",
        "defect_types",
        "defect_count",
        "part_width_px",
        "part_height_px",
        "matched_holes",
        "extra_holes",
        "part_fill_ratio",
        "unexplained_missing_area_px",
    ]
    with destination.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for result in results:
            measurements = result.measurements
            writer.writerow(
                {
                    "filename": result.filename,
                    "status": result.status,
                    "defect_types": ";".join(result.defect_types),
                    "defect_count": len(result.defects),
                    "part_width_px": measurements.get("part_width_px", ""),
                    "part_height_px": measurements.get("part_height_px", ""),
                    "matched_holes": measurements.get("matched_holes", ""),
                    "extra_holes": measurements.get("extra_holes", ""),
                    "part_fill_ratio": measurements.get("part_fill_ratio", ""),
                    "unexplained_missing_area_px": measurements.get(
                        "unexplained_missing_area_px", ""
                    ),
                }
            )


def write_json(results: Sequence[InspectionResult], path: str | Path) -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "summary": summarise(results),
        "results": [result.to_dict() for result in results],
    }
    destination.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def write_markdown(results: Sequence[InspectionResult], path: str | Path) -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    summary = summarise(results)
    defect_counts = summary["defect_counts"]  # type: ignore[assignment]

    lines: List[str] = [
        "# Vision QC inspection summary",
        "",
        f"- Images inspected: **{summary['total']}**",
        f"- Passed: **{summary['passed']}**",
        f"- Failed: **{summary['failed']}**",
        "",
        "## Defect counts",
        "",
    ]
    if defect_counts:
        lines.extend(f"- `{name}`: {count}" for name, count in defect_counts.items())  # type: ignore[union-attr]
    else:
        lines.append("- No defects detected.")

    lines.extend(
        [
            "",
            "## Per-image results",
            "",
            "| File | Status | Defects | Matched holes | Part size (px) |",
            "| --- | --- | --- | ---: | ---: |",
        ]
    )
    for result in results:
        defects = ", ".join(result.defect_types) if result.defect_types else "-"
        size = (
            f"{result.measurements.get('part_width_px', '-')} x "
            f"{result.measurements.get('part_height_px', '-')}"
        )
        lines.append(
            f"| `{result.filename}` | {result.status} | {defects} | "
            f"{result.measurements.get('matched_holes', '-')} | {size} |"
        )

    lines.extend(
        [
            "",
            "> These results are from synthetic sample images. They show that the",
            "> pipeline runs end to end; they are not a claim of factory accuracy.",
            "",
        ]
    )
    destination.write_text("\n".join(lines), encoding="utf-8")


def write_svg(results: Sequence[InspectionResult], path: str | Path) -> None:
    """Write a simple SVG bar chart."""

    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    summary = summarise(results)
    defect_counts: Dict[str, int] = summary["defect_counts"]  # type: ignore[assignment]

    rows: List[tuple[str, int, str]] = [
        ("pass", int(summary["passed"]), "#2e7d32"),
        ("fail", int(summary["failed"]), "#c62828"),
    ]
    rows.extend((name, count, "#455a64") for name, count in defect_counts.items())

    width = 760
    row_height = 34
    top = 78
    height = top + row_height * len(rows) + 36
    label_x = 28
    bar_x = 220
    max_bar_width = 430
    max_value = max((value for _, value, _ in rows), default=1) or 1

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" '
        'aria-label="Vision QC inspection summary chart">',
        "<title>Vision QC inspection summary</title>",
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<text x="28" y="38" font-family="Arial, sans-serif" font-size="24" '
        'font-weight="bold" fill="#17202a">Vision QC inspection summary</text>',
        f'<text x="28" y="60" font-family="Arial, sans-serif" font-size="14" '
        f'fill="#455a64">{summary["total"]} synthetic images inspected</text>',
    ]

    for index, (label, value, colour) in enumerate(rows):
        y = top + index * row_height
        bar_width = round(max_bar_width * value / max_value) if value else 0
        parts.append(
            f'<text x="{label_x}" y="{y + 17}" font-family="Arial, sans-serif" '
            f'font-size="14" fill="#17202a">{escape(label)}</text>'
        )
        parts.append(
            f'<rect x="{bar_x}" y="{y}" width="{bar_width}" height="20" '
            f'rx="3" fill="{colour}"/>'
        )
        parts.append(
            f'<text x="{bar_x + bar_width + 10}" y="{y + 15}" '
            f'font-family="Arial, sans-serif" font-size="14" fill="#17202a">{value}</text>'
        )

    parts.append("</svg>")
    destination.write_text("\n".join(parts) + "\n", encoding="utf-8")


def write_reports(results: Sequence[InspectionResult], output_dir: str | Path) -> Dict[str, Path]:
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    paths = {
        "csv": destination / "inspection_results.csv",
        "json": destination / "inspection_results.json",
        "markdown": destination / "summary.md",
        "svg": destination / "summary.svg",
    }
    write_csv(results, paths["csv"])
    write_json(results, paths["json"])
    write_markdown(results, paths["markdown"])
    write_svg(results, paths["svg"])
    return paths
