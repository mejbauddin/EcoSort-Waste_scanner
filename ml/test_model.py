"""Checks for the model on its own, without the API or the database.

Run inside ml/ with:  python -m unittest -v test_model.py
"""

import unittest
from pathlib import Path

from PIL import Image

from model import LABELS, needs_review, predict, to_tensor

PHOTO = Path(__file__).parent.parent / "frontend" / "photos" / "can.jpg"


class ModelTest(unittest.TestCase):
    def test_photo_gives_one_of_the_labels(self):
        result = predict(PHOTO.read_bytes())
        self.assertIn(result["predicted"], LABELS)
        self.assertEqual(len(result["top3"]), 3)

    def test_top_three_is_sorted(self):
        scores = [item["score"] for item in predict(PHOTO.read_bytes())["top3"]]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_tensor_is_224_and_scaled(self):
        with Image.open(PHOTO) as image:
            tensor = to_tensor(image.convert("RGB"))
        self.assertEqual(tensor.shape, (224, 224, 3))
        self.assertGreaterEqual(float(tensor.min()), -1)
        self.assertLessEqual(float(tensor.max()), 1)

    def test_review_rule(self):
        self.assertTrue(needs_review("other", 0.95))
        self.assertTrue(needs_review("paper", 0.50))
        self.assertFalse(needs_review("paper", 0.80))


if __name__ == "__main__":
    unittest.main()
