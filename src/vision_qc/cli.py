"""Command-line interface for generating samples and inspecting parts."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

from .inspector import inspect_batch, inspect_file
from .report import summarise, write_reports
from .synthetic import generate_dataset


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="vision-qc",
        description="Inspect synthetic sheet-metal parts from ASCII PGM images.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    generate = subparsers.add_parser("generate", help="generate synthetic sample images")
    generate.add_argument("--output", default="samples", help="output directory")
    generate.add_argument("--count-per-type", type=int, default=2)
    generate.add_argument("--seed", type=int, default=42)

    inspect = subparsers.add_parser("inspect", help="inspect one PGM image")
    inspect.add_argument("image", help="path to an ASCII PGM image")
    inspect.add_argument("--json", action="store_true", help="print the full result as JSON")

    batch = subparsers.add_parser("batch", help="inspect every PGM image in a directory")
    batch.add_argument("input", help="directory containing .pgm files")
    batch.add_argument("--output", default="reports", help="report output directory")

    demo = subparsers.add_parser("demo", help="generate samples, inspect them, and write reports")
    demo.add_argument("--samples", default="samples", help="sample output directory")
    demo.add_argument("--reports", default="reports", help="report output directory")
    demo.add_argument("--count-per-type", type=int, default=2)
    demo.add_argument("--seed", type=int, default=42)

    return parser


def _print_result_summary(results) -> None:
    summary = summarise(results)
    print(
        f"Inspected {summary['total']} image(s): "
        f"{summary['passed']} passed, {summary['failed']} failed."
    )
    defect_counts = summary["defect_counts"]
    if defect_counts:
        counts = ", ".join(f"{name}={count}" for name, count in defect_counts.items())
        print(f"Defects: {counts}")


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "generate":
            samples = generate_dataset(args.output, args.count_per_type, args.seed)
            print(f"Generated {len(samples)} sample image(s) in {args.output}")
            print(f"Manifest: {Path(args.output) / 'manifest.csv'}")
            return 0

        if args.command == "inspect":
            result = inspect_file(args.image)
            if args.json:
                print(json.dumps(result.to_dict(), indent=2))
            else:
                defects = ", ".join(result.defect_types) if result.defect_types else "none"
                print(f"{result.filename}: {result.status.upper()} (defects: {defects})")
                print(
                    "Part: "
                    f"{result.measurements.get('part_width_px')} x "
                    f"{result.measurements.get('part_height_px')} px, "
                    f"matched holes: {result.measurements.get('matched_holes')}/"
                    f"{result.measurements.get('expected_holes')}"
                )
            return 0 if result.status == "pass" else 1

        if args.command == "batch":
            results = inspect_batch(args.input)
            if not results:
                print(f"No .pgm files found in {args.input}", file=sys.stderr)
                return 2
            paths = write_reports(results, args.output)
            _print_result_summary(results)
            for label, path in paths.items():
                print(f"{label}: {path}")
            return 0

        if args.command == "demo":
            samples = generate_dataset(args.samples, args.count_per_type, args.seed)
            print(f"Generated {len(samples)} sample image(s) in {args.samples}")
            results = inspect_batch(args.samples)
            paths = write_reports(results, args.reports)
            _print_result_summary(results)
            for label, path in paths.items():
                print(f"{label}: {path}")
            return 0

    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    parser.error(f"unknown command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
