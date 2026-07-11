from PyQt6.QtCore import QEvent, QObject, QRectF, Qt
from PyQt6.QtGui import QColor, QLinearGradient, QPainter
from PyQt6.QtWidgets import QWidget

_CREAM = QColor("#F4EEE4")
_CREAM_WARM = QColor("#EADAC6")
_INK = QColor(42, 22, 12)  # #2A160C


class FilmStripBackground(QWidget):
    def __init__(self, parent=None, band_alpha=26):
        super().__init__(parent)
        self._band_alpha = band_alpha
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def paintEvent(self, event):
        w, h = self.width(), self.height()
        if w <= 0 or h <= 0:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        gradient = QLinearGradient(0, 0, 0, h)
        gradient.setColorAt(0.0, _CREAM)
        gradient.setColorAt(1.0, _CREAM_WARM)
        painter.fillRect(self.rect(), gradient)

        strip_w = max(84, int(min(w, h) * 0.16))
        self._draw_strip(painter, w, h, center_x=w * 0.15, angle=-20, strip_w=strip_w)
        self._draw_strip(painter, w, h, center_x=w * 0.85, angle=16, strip_w=strip_w)

        painter.end()

    def _draw_strip(self, painter, w, h, center_x, angle, strip_w):
        painter.save()
        painter.translate(center_x, h * 0.5)
        painter.rotate(angle)

        length = (w + h) * 1.3
        painter.setPen(Qt.PenStyle.NoPen)

        band = QRectF(-strip_w / 2, -length / 2, strip_w, length)
        painter.setBrush(QColor(_INK.red(), _INK.green(), _INK.blue(), self._band_alpha))
        painter.drawRect(band)

        hole_w = strip_w * 0.17
        hole_h = strip_w * 0.11
        radius = hole_h * 0.35
        margin = strip_w * 0.11
        step = hole_h * 2.3
        painter.setBrush(_CREAM)
        y = -length / 2 + step
        left_x = -strip_w / 2 + margin
        right_x = strip_w / 2 - margin - hole_w
        while y < length / 2:
            painter.drawRoundedRect(QRectF(left_x, y, hole_w, hole_h), radius, radius)
            painter.drawRoundedRect(QRectF(right_x, y, hole_w, hole_h), radius, radius)
            y += step

        painter.setBrush(QColor(_INK.red(), _INK.green(), _INK.blue(), max(10, self._band_alpha - 8)))
        frame_gap = strip_w * 1.35
        inner_x = -strip_w / 2 + margin * 2 + hole_w
        inner_w = strip_w - 2 * (margin * 2 + hole_w)
        y = -length / 2 + frame_gap
        while y < length / 2:
            painter.drawRect(QRectF(inner_x, y, inner_w, max(1.0, strip_w * 0.01)))
            y += frame_gap

        painter.restore()


class _ResizeRelay(QObject):
    def __init__(self, background, target):
        super().__init__(target)
        self._background = background
        self._target = target

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.Resize:
            self._background.setGeometry(self._target.rect())
            self._background.lower()
        return False


def _make_transparent(window, names):
    for name in names:
        widget = window.findChild(QWidget, name)
        if widget is None:
            continue
        rules = widget.styleSheet()
        rules += f"\n#{name} {{ background: transparent; }}"
        # QScrollArea: cần cho cả viewport trong suốt.
        if hasattr(widget, "viewport") and callable(widget.viewport):
            rules += "\n#qt_scrollarea_viewport { background: transparent; }"
        widget.setStyleSheet(rules)


def apply_film_background(window, band_alpha=26, transparent=None):
    container = window.centralWidget() if hasattr(window, "centralWidget") else None
    if container is None:
        container = window

    background = FilmStripBackground(container, band_alpha=band_alpha)
    background.setGeometry(container.rect())
    background.lower()
    background.show()

    relay = _ResizeRelay(background, container)
    container.installEventFilter(relay)

    if transparent:
        _make_transparent(window, transparent)

    window._film_background = background
    window._film_background_relay = relay
    return background
