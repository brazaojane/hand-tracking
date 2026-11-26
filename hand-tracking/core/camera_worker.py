from collections import deque
from dataclasses import dataclass
from threading import Event, Lock
from time import perf_counter

import cv2
from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import QImage

from core.hand_tracker import HandCounts, HandTracker


@dataclass(frozen=True)
class PreviewFrame:
    image: QImage
    counts: HandCounts
    fps: float | None


class CameraWorker(QThread):
    error = Signal(str)

    def __init__(self, show_landmarks, parent=None):
        super().__init__(parent)
        self._show_landmarks = Event()
        self.set_landmarks(show_landmarks)
        self._lock = Lock()
        self._latest = None

    def set_landmarks(self, enabled):
        if enabled:
            self._show_landmarks.set()
        else:
            self._show_landmarks.clear()

    def take_frame(self):
        with self._lock:
            frame = self._latest
            self._latest = None
        return frame

    def run(self):
        capture = None
        problem = None
        try:
            capture = cv2.VideoCapture()
            if not capture.open(0):
                problem = (
                    "Não foi possível abrir a webcam. Verifique a conexão, "
                    "feche outros aplicativos que usam a câmera e permita o "
                    "acesso à câmera para aplicativos de desktop no Windows."
                )
            elif not self.isInterruptionRequested():
                with HandTracker() as tracker:
                    problem = self._capture_frames(capture, tracker)
        except Exception as exc:
            problem = f"Falha ao inicializar ou processar a câmera. {exc}"
        finally:
            if capture is not None:
                try:
                    capture.release()
                except cv2.error as exc:
                    problem = f"Falha ao liberar a câmera. {exc}"

        if problem and not self.isInterruptionRequested():
            self.error.emit(problem)

    def _capture_frames(self, capture, tracker):
        timestamps = deque(maxlen=20)
        while not self.isInterruptionRequested():
            success, frame = capture.read()
            if self.isInterruptionRequested():
                break
            if not success or frame is None or not frame.size:
                return (
                    "A webcam parou de enviar imagens. Verifique a conexão "
                    "e tente iniciar novamente."
                )

            rgb, counts = tracker.process(frame, self._show_landmarks.is_set())
            height, width = rgb.shape[:2]
            image = QImage(
                rgb.data, width, height, rgb.strides[0], QImage.Format.Format_RGB888
            ).copy()

            timestamps.append(perf_counter())
            elapsed = timestamps[-1] - timestamps[0]
            fps = (len(timestamps) - 1) / elapsed if elapsed > 0 else None
            with self._lock:
                self._latest = PreviewFrame(image, counts, fps)
        return None
