import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from vision_qc.image import GrayImage, load_pgm, save_pgm


class ImageTests(unittest.TestCase):
    def test_pgm_round_trip(self):
        image = GrayImage(3, 2, [[0, 80, 160], [255, 40, 20]])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "small.pgm"
            save_pgm(image, path)
            loaded = load_pgm(path)
        self.assertEqual(loaded.width, 3)
        self.assertEqual(loaded.height, 2)
        self.assertEqual(loaded.pixels, image.pixels)

    def test_rejects_wrong_pixel_count(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "broken.pgm"
            path.write_text("P2\n2 2\n255\n0 1 2\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_pgm(path)


if __name__ == "__main__":
    unittest.main()
