from types import SimpleNamespace
import unittest

from core.finger_counter import count_fingers


class FingerCounterTests(unittest.TestCase):
    def setUp(self):
        self.points = [SimpleNamespace(x=0.5, y=0.5) for _ in range(21)]

    def test_equal_coordinates_are_not_raised(self):
        for side in ("Left", "Right"):
            with self.subTest(side=side):
                self.assertEqual(count_fingers(self.points, side), 0)

    def test_four_fingers_compare_tip_to_middle_joint(self):
        for tip in (8, 12, 16, 20):
            with self.subTest(tip=tip):
                self.points[tip].y = 0.2
                self.assertEqual(count_fingers(self.points, "Left"), 1)
                self.points[tip].y = 0.8
                self.assertEqual(count_fingers(self.points, "Left"), 0)

    def test_thumb_comparison_depends_on_handedness(self):
        for x, raised, folded in ((0.7, "Left", "Right"), (0.3, "Right", "Left")):
            with self.subTest(side=raised):
                self.points[4].x = x
                self.assertEqual(count_fingers(self.points, raised), 1)
                self.assertEqual(count_fingers(self.points, folded), 0)

    def test_five_raised_fingers_on_either_hand(self):
        for tip in (8, 12, 16, 20):
            self.points[tip].y = 0.2
        for side, thumb_x in (("Left", 0.7), ("Right", 0.3)):
            with self.subTest(side=side):
                self.points[4].x = thumb_x
                self.assertEqual(count_fingers(self.points, side), 5)
