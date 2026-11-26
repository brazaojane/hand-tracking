import os
import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.framework.formats.landmark_pb2 import NormalizedLandmarkList
from PySide6.QtWidgets import QApplication

from core.hand_tracker import HandTracker
from ui.main_window import MainWindow


def detection(*sides):
    hands = []
    labels = []
    for side in sides:
        points = NormalizedLandmarkList()
        for index in range(21):
            x = 0.5
            if index == 4:
                x = 0.65 if side == "Left" else 0.35
            y = 0.25 if index in (8, 12, 16, 20) else 0.5
            points.landmark.add(x=x, y=y, z=0)
        hands.append(points)
        labels.append(SimpleNamespace(classification=[SimpleNamespace(label=side)]))
    return SimpleNamespace(multi_hand_landmarks=hands, multi_handedness=labels)


class FakeCapture:
    def __init__(self):
        self.available = True
        self.readable = True
        self.releases = 0

    def open(self, index):
        return index == 0 and self.available

    def read(self):
        time.sleep(0.006)
        return self.readable, np.zeros((120, 160, 3), dtype=np.uint8)

    def release(self):
        self.releases += 1


class DesktopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        self.window = MainWindow()
        self.window.show()
        self.addCleanup(self.close_window)

    def close_window(self):
        self.window.close()
        self.wait_until(lambda: not self.window.isVisible())

    def wait_until(self, condition):
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            self.app.processEvents()
            if condition():
                return
            time.sleep(0.005)
        self.fail("A interface não atingiu o estado esperado")

    def metric(self, name):
        return self.window.metrics[name].text()

    def test_real_mediapipe_graph_accepts_blank_image(self):
        with HandTracker() as tracker:
            preview, counts = tracker.process(np.zeros((120, 160, 3), np.uint8), True)
        self.assertEqual(preview.shape, (120, 160, 3))
        self.assertEqual((counts.hands, counts.total), (0, 0))

    def test_start_update_resize_stop_and_restart(self):
        capture = FakeCapture()
        graph = SimpleNamespace(result=detection("Left"), close=lambda: None)
        graph.process = lambda frame: graph.result
        with (
            patch.object(cv2, "VideoCapture", return_value=capture) as open_camera,
            patch.object(mp.solutions.hands, "Hands", return_value=graph),
        ):
            self.assertEqual(self.metric("status"), "Desligada")
            open_camera.assert_not_called()
            self.window.start_button.click()
            try:
                self.wait_until(lambda: self.metric("left") == "5")
                self.assertEqual(self.metric("hands"), "1")
                self.assertEqual(self.metric("total"), "5")
                self.wait_until(lambda: self.metric("fps") != "—")

                graph.result = detection("Left", "Right")
                self.wait_until(lambda: self.metric("total") == "10")
                self.assertEqual(self.metric("hands"), "2")
                self.assertEqual(self.metric("right"), "5")

                self.window.landmarks.setChecked(False)
                self.wait_until(lambda: self.window.preview._image.pixelColor(80, 60).name() == "#000000")
                self.window.landmarks.setChecked(True)
                self.wait_until(lambda: self.window.preview._image.pixelColor(80, 60).name() != "#000000")

                width = self.window.preview.width()
                self.window.resize(900, 560)
                self.wait_until(lambda: self.window.preview.width() < width)
                self.assertEqual(self.metric("status"), "Ativa")

                graph.result = detection()
                self.wait_until(lambda: self.metric("hands") == "0")
                self.assertEqual(self.metric("total"), "0")

                self.window.stop_button.click()
                self.wait_until(lambda: self.metric("status") == "Desligada")
                self.assertEqual(capture.releases, 1)
                self.window.start_button.click()
                self.wait_until(lambda: self.metric("status") == "Ativa")
            finally:
                self.close_window()
            self.assertEqual(capture.releases, 2)
            self.assertIsNone(self.window._worker)

    def test_open_and_read_failures_allow_retry(self):
        capture = FakeCapture()
        capture.available = False
        capture.readable = False
        with patch.object(cv2, "VideoCapture", return_value=capture):
            self.window.start_button.click()
            self.wait_until(lambda: self.metric("status") == "Com falha")
            self.assertIn("permita", self.window.error_message.text())
            self.assertTrue(self.window.start_button.isEnabled())

            capture.available = True
            self.window.start_button.click()
            self.wait_until(lambda: self.metric("status") == "Com falha")
            self.assertIn("parou de enviar", self.window.error_message.text())
            self.assertEqual(self.metric("total"), "0")
            self.assertEqual(capture.releases, 2)
