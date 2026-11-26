from PySide6.QtCore import QRect, Qt, QTimer, Slot
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from core.camera_worker import CameraWorker


class VideoPreview(QWidget):
    def __init__(self):
        super().__init__()
        self._image = None
        self.setMinimumSize(320, 230)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.placeholder = QLabel("Câmera desligada")
        self.placeholder.setObjectName("previewMessage")
        self.placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.placeholder)

    def show_image(self, image):
        self._image = image
        self.placeholder.hide()
        self.update()

    def clear(self, message):
        self._image = None
        self.placeholder.setText(message)
        self.placeholder.show()
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        frame = self.rect().adjusted(6, 6, -6, -6)
        active = self._image is not None
        painter.fillRect(self.rect(), QColor("#101720"))
        painter.fillRect(frame, QColor("#070c11" if active else "#101c27"))

        if active:
            size = self._image.size().scaled(frame.size(), Qt.AspectRatioMode.KeepAspectRatio)
            target = QRect(0, 0, size.width(), size.height())
            target.moveCenter(frame.center())
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            painter.drawImage(target, self._image)
        else:
            painter.setPen(QColor("#1b2a37"))
            for x in range(frame.left() + 16, frame.right(), 24):
                painter.drawLine(x, frame.top(), x, frame.bottom())
            for y in range(frame.top() + 16, frame.bottom(), 24):
                painter.drawLine(frame.left(), y, frame.right(), y)

        painter.setPen(QColor("#304454"))
        painter.drawRect(frame)
        corner = frame.adjusted(2, 2, -2, -2)
        for x, dx in ((corner.left(), 1), (corner.right(), -1)):
            for y, dy in ((corner.top(), 1), (corner.bottom(), -1)):
                for color, width in (("#28546a", 4), ("#8bd9eb" if active else "#5b8fa6", 1)):
                    painter.setPen(QPen(QColor(color), width))
                    painter.drawLine(x, y, x + 15 * dx, y)
                    painter.drawLine(x, y, x, y + 15 * dy)

        if active:
            live = QRect(frame.left() + 16, frame.top() + 15, 52, 23)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(QColor("#689d89"))
            painter.setBrush(QColor("#15332b"))
            painter.drawRoundedRect(live, 5, 5)
            painter.setPen(QColor("#b5ffdc"))
            painter.setFont(QFont("Consolas", 9, QFont.Weight.DemiBold))
            painter.drawText(live, Qt.AlignmentFlag.AlignCenter, "LIVE")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Hand Tracking")
        self.resize(1080, 660)
        self.setMinimumSize(740, 510)
        self._worker = None
        self._closing = False
        self._camera_error = None
        self._preview_timer = QTimer(self, interval=25)
        self._preview_timer.timeout.connect(self._update_preview)

        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(20)

        header = QHBoxLayout()
        titles = QVBoxLayout()
        titles.setSpacing(2)
        title = QLabel("Hand Tracking")
        title.setObjectName("title")
        subtitle = QLabel("Real-time Computer Vision")
        subtitle.setObjectName("muted")
        titles.addWidget(title)
        titles.addWidget(subtitle)
        header.addLayout(titles)
        header.addStretch()
        self.badge = QLabel()
        self.badge.setObjectName("badge")
        header.addWidget(self.badge, alignment=Qt.AlignmentFlag.AlignVCenter)
        layout.addLayout(header)

        body = QHBoxLayout()
        body.setSpacing(16)
        video_panel = QFrame()
        video_panel.setObjectName("panel")
        video_layout = QVBoxLayout(video_panel)
        video_layout.setContentsMargins(14, 12, 14, 14)
        video_layout.setSpacing(10)
        video_title = QLabel("Prévia da webcam")
        video_title.setObjectName("section")
        video_layout.addWidget(video_title)
        self.preview = VideoPreview()
        video_layout.addWidget(self.preview, 1)
        body.addWidget(video_panel, 1)

        indicators = QFrame()
        indicators.setObjectName("panel")
        indicators.setFixedWidth(262)
        grid = QGridLayout(indicators)
        grid.setContentsMargins(14, 12, 14, 14)
        grid.setSpacing(10)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        section = QLabel("Indicadores")
        section.setObjectName("section")
        grid.addWidget(section, 0, 0, 1, 2)
        self.metrics = {}
        for index, (key, name) in enumerate((
            ("hands", "Mãos detectadas"), ("total", "Dedos levantados"),
            ("left", "Mão esquerda"), ("right", "Mão direita"),
            ("fps", "FPS"), ("status", "Câmera"),
        )):
            card = QFrame()
            card.setObjectName("card")
            card.setProperty("highlight", key == "total")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(9, 8, 9, 8)
            card_layout.setSpacing(1)
            label = QLabel(name)
            label.setObjectName("metricLabel")
            value = QLabel()
            value.setObjectName("cameraValue" if key == "status" else "metric")
            if key == "fps":
                value.setProperty("accent", "cyan")
            card_layout.addWidget(label)
            card_layout.addWidget(value)
            self.metrics[key] = value
            grid.addWidget(card, 1 + index // 2, index % 2)
        grid.setRowStretch(4, 1)
        body.addWidget(indicators)
        layout.addLayout(body, 1)

        controls = QHBoxLayout()
        controls.setSpacing(10)
        self.start_button = QPushButton("Iniciar câmera")
        self.start_button.setObjectName("primary")
        self.start_button.clicked.connect(self._start_camera)
        self.stop_button = QPushButton("Parar câmera")
        self.stop_button.clicked.connect(self._stop_camera)
        self.landmarks = QCheckBox("Exibir landmarks")
        self.landmarks.setChecked(True)
        self.landmarks.toggled.connect(self._set_landmarks)
        exit_button = QPushButton("Encerrar")
        exit_button.clicked.connect(self.close)
        controls.addWidget(self.start_button)
        controls.addWidget(self.stop_button)
        controls.addSpacing(6)
        controls.addWidget(self.landmarks)
        controls.addStretch()
        controls.addWidget(exit_button)
        layout.addLayout(controls)

        self.error_message = QLabel()
        self.error_message.setObjectName("errorMessage")
        self.error_message.setWordWrap(True)
        self.error_message.hide()
        layout.addWidget(self.error_message)
        self._reset_metrics()
        self._set_status("Desligada")
        self.stop_button.setEnabled(False)

    def _reset_metrics(self):
        for key in ("hands", "total", "left", "right"):
            self.metrics[key].setText("0")
        self.metrics["fps"].setText("—")

    def _set_status(self, status):
        self.metrics["status"].setText(status)
        self.badge.setText(f"●  Câmera {status.lower()}")
        self.badge.setProperty("active", status == "Ativa")
        style = self.badge.style()
        style.unpolish(self.badge)
        style.polish(self.badge)

    @Slot()
    def _start_camera(self):
        if self._worker is not None:
            return
        self._camera_error = None
        self.error_message.hide()
        self._set_status("Iniciando")
        self.preview.clear("Iniciando câmera…")
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self._worker = CameraWorker(self.landmarks.isChecked(), self)
        self._worker.error.connect(self._show_error)
        self._worker.finished.connect(self._camera_finished)
        self._worker.start()
        self._preview_timer.start()

    @Slot()
    def _stop_camera(self):
        if self._worker is not None:
            self._preview_timer.stop()
            self._worker.requestInterruption()
            self.stop_button.setEnabled(False)
            self._reset_metrics()
            self._set_status("Parando")
            self.preview.clear("Parando câmera…")

    @Slot(bool)
    def _set_landmarks(self, enabled):
        if self._worker is not None:
            self._worker.set_landmarks(enabled)

    @Slot()
    def _update_preview(self):
        frame = self._worker.take_frame()
        if frame is None:
            return
        if self.metrics["status"].text() != "Ativa":
            self._set_status("Ativa")
        self.preview.show_image(frame.image)
        for key in ("hands", "total", "left", "right"):
            self.metrics[key].setText(str(getattr(frame.counts, key)))
        self.metrics["fps"].setText(f"{frame.fps:.1f}" if frame.fps is not None else "—")

    @Slot(str)
    def _show_error(self, message):
        self._camera_error = message

    @Slot()
    def _camera_finished(self):
        self._preview_timer.stop()
        worker = self._worker
        worker.wait()
        self._worker = None
        worker.deleteLater()
        if self._closing:
            self.close()
            return

        self._reset_metrics()
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        if self._camera_error:
            self._set_status("Com falha")
            self.preview.clear("Prévia indisponível")
            self.error_message.setText(self._camera_error)
            self.error_message.show()
        else:
            self._set_status("Desligada")
            self.preview.clear("Câmera desligada")

    def closeEvent(self, event):
        if self._worker is None:
            super().closeEvent(event)
            return
        event.ignore()
        self._closing = True
        self._stop_camera()
