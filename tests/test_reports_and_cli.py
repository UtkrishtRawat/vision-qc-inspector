import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from vision_qc.cli import main
from vision_qc.inspector import inspect_batch
from vision_qc.report import write_reports
from vision_qc.synthetic import generate_dataset


class ReportAndCliTests(unittest.TestCase):
    def test_dataset_and_reports(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            samples = generate_dataset(root / "samples", count_per_type=1, seed=5)
            self.assertEqual(len(samples), 6)
            self.assertTrue((root / "samples" / "manifest.csv").exists())

            results = inspect_batch(root / "samples")
            paths = write_reports(results, root / "reports")

            for path in paths.values():
                self.assertTrue(path.exists(), path)
                self.assertGreater(path.stat().st_size, 0)

            payload = json.loads(paths["json"].read_text(encoding="utf-8"))
            self.assertEqual(payload["summary"]["total"], 6)
            self.assertEqual(payload["summary"]["passed"], 1)

            with paths["csv"].open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 6)

            svg = paths["svg"].read_text(encoding="utf-8")
            self.assertIn("<svg", svg)
            self.assertIn("Vision QC inspection summary", svg)

    def test_cli_demo(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            exit_code = main(
                [
                    "demo",
                    "--samples",
                    str(root / "samples"),
                    "--reports",
                    str(root / "reports"),
                    "--count-per-type",
                    "1",
                ]
            )
            self.assertEqual(exit_code, 0)
            self.assertTrue((root / "reports" / "summary.md").exists())


if __name__ == "__main__":
    unittest.main()
