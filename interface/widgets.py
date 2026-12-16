"""Custom glassmorphic widgets, chat bubbles, and animated voice waveform."""

import math
from datetime import datetime
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget


class VoiceWaveformWidget(QWidget):
    """Animated futuristic voice waveform visualizer."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(44)
        self.setMaximumHeight(52)
        self._active = False
        self._phase = 0.0
        self._bar_count = 28

        self._timer = QTimer(self)
        self._timer.setInterval(45)
        self._timer.timeout.connect(self._advance_animation)

    def set_active(self, active: bool) -> None:
        """Start or stop waveform animation."""
        self._active = active
        if active and not self._timer.isActive():
            self._timer.start()
        elif not active and self._timer.isActive():
            self._timer.stop()
        self.update()

    def _advance_animation(self) -> None:
        self._phase += 0.28
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        width = self.width()
        height = self.height()
        center_y = height / 2.0

        spacing = width / (self._bar_count + 1)
        bar_width = max(3.0, spacing * 0.45)

        gradient = QLinearGradient(0, 0, width, 0)
        gradient.setColorAt(0.0, QColor("#3B82F6"))
        gradient.setColorAt(0.5, QColor("#8B5CF6"))
        gradient.setColorAt(1.0, QColor("#38BDF8"))

        pen = QPen()
        pen.setBrush(gradient)
        pen.setWidthF(bar_width)
        pen.setCapStyle(Qt.RoundCap)
        painter.setPen(pen)

        for i in range(self._bar_count):
            x = spacing * (i + 1)
            if self._active:
                amp = (math.sin(self._phase + i * 0.45) + 1.0) * 0.5
                envelope = math.sin((i / max(1, self._bar_count - 1)) * math.pi)
                bar_h = max(6.0, (height * 0.72) * amp * (0.35 + 0.65 * envelope))
            else:
                bar_h = 4.0

            painter.drawLine(
                int(x),
                int(center_y - bar_h / 2.0),
                int(x),
                int(center_y + bar_h / 2.0),
            )


class ChatBubble(QFrame):
    """Styled message bubble for user and assistant messages."""

    def __init__(self, sender: str, message: str, is_user: bool, parent=None) -> None:
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)

        outer_layout = QHBoxLayout(self)
        outer_layout.setContentsMargins(8, 4, 8, 4)

        bubble = QFrame()
        bubble.setMaximumWidth(640)
        bubble_layout = QVBoxLayout(bubble)
        bubble_layout.setContentsMargins(14, 10, 14, 10)
        bubble_layout.setSpacing(4)

        header_row = QHBoxLayout()
        sender_lbl = QLabel(sender)
        sender_lbl.setStyleSheet(
            "font-size: 11px; font-weight: 700; color: #A78BFA;"
            if not is_user
            else "font-size: 11px; font-weight: 700; color: #93C5FD;"
        )
        time_lbl = QLabel(datetime.now().strftime("%H:%M"))
        time_lbl.setStyleSheet("font-size: 10px; color: #64748B;")
        header_row.addWidget(sender_lbl)
        header_row.addStretch()
        header_row.addWidget(time_lbl)

        msg_lbl = QLabel(message)
        msg_lbl.setWordWrap(True)
        msg_lbl.setTextInteractionFlags(Qt.TextSelectableByMouse)
        msg_lbl.setStyleSheet("font-size: 13px; color: #F1F5F9; line-height: 1.4;")

        bubble_layout.addLayout(header_row)
        bubble_layout.addWidget(msg_lbl)

        if is_user:
            bubble.setStyleSheet(
                "QFrame { background-color: rgba(59, 130, 246, 0.22); "
                "border: 1px solid rgba(59, 130, 246, 0.45); border-radius: 14px; }"
            )
            outer_layout.addStretch()
            outer_layout.addWidget(bubble)
        else:
            bubble.setStyleSheet(
                "QFrame { background-color: rgba(17, 25, 48, 0.85); "
                "border: 1px solid rgba(139, 92, 246, 0.35); border-radius: 14px; }"
            )
            outer_layout.addWidget(bubble)
            outer_layout.addStretch()
