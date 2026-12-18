import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from vision_qc.processing import connected_components


class ProcessingTests(unittest.TestCase):
    def test_finds_separate_components(self):
        mask = [
            [True, True, False, False],
            [True, False, False, True],
            [False, False, True, True],
        ]
        components = connected_components(mask)
        self.assertEqual([component.area for component in components], [3, 3])

    def test_component_measurements(self):
        mask = [
            [False, False, False, False],
            [False, True, True, False],
            [False, True, True, False],
            [False, False, False, False],
        ]
        component = connected_components(mask)[0]
        self.assertEqual(component.width, 2)
        self.assertEqual(component.height, 2)
        self.assertEqual(component.extent, 1.0)
        self.assertFalse(component.touches_border)


if __name__ == "__main__":
    unittest.main()
