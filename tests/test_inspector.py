import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from vision_qc.inspector import inspect_image
from vision_qc.synthetic import DEFECT_TYPES, generate_part


class InspectorTests(unittest.TestCase):
    def test_clean_part_passes(self):
        result = inspect_image(generate_part("clean", seed=7), "clean.pgm")
        self.assertEqual(result.status, "pass")
        self.assertEqual(result.measurements["matched_holes"], 4)

    def test_each_defect_type_is_detected(self):
        for defect_type in DEFECT_TYPES:
            if defect_type == "clean":
                continue
            with self.subTest(defect_type=defect_type):
                result = inspect_image(generate_part(defect_type, seed=11), "sample.pgm")
                self.assertEqual(result.status, "fail")
                self.assertIn(defect_type, result.defect_types)

    def test_different_seeds_still_work(self):
        for seed in (1, 19, 101, 2026):
            with self.subTest(seed=seed):
                result = inspect_image(generate_part("scratch", seed=seed), "scratch.pgm")
                self.assertIn("scratch", result.defect_types)


if __name__ == "__main__":
    unittest.main()
