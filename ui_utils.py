from PyQt6.QtCore import QSize
from PyQt6.QtWidgets import QApplication


AUTH_WINDOW_SIZE = QSize(960, 640)
AUTH_MINIMUM_SIZE = QSize(850, 560)
MAIN_WINDOW_SIZE = QSize(1280, 800)
MAIN_MINIMUM_SIZE = QSize(1100, 700)


def available_geometry():
    screen = QApplication.primaryScreen()
    return screen.availableGeometry() if screen is not None else None


def target_size(preferred: QSize, minimum: QSize) -> QSize:
    geometry = available_geometry()
    if geometry is None:
        return QSize(preferred)

    width = min(preferred.width(), max(minimum.width(), int(geometry.width() * 0.92)))
    height = min(preferred.height(), max(minimum.height(), int(geometry.height() * 0.9)))
    return QSize(width, height)


def center_window(window):
    geometry = available_geometry()
    if geometry is None:
        return

    frame = window.frameGeometry()
    frame.moveCenter(geometry.center())
    window.move(frame.topLeft())


def apply_auth_window_size(window):
    window.setMinimumSize(AUTH_MINIMUM_SIZE)
    window.resize(target_size(AUTH_WINDOW_SIZE, AUTH_MINIMUM_SIZE))
    center_window(window)


def apply_main_window_size(window):
    window.setMinimumSize(MAIN_MINIMUM_SIZE)
    window.resize(target_size(MAIN_WINDOW_SIZE, MAIN_MINIMUM_SIZE))
    center_window(window)


def apply_window_size(window, mode="main"):
    if mode == "auth":
        apply_auth_window_size(window)
    else:
        apply_main_window_size(window)


def transfer_window_geometry(source_window, target_window, fallback="main"):
    if source_window is None:
        apply_window_size(target_window, fallback)
        return

    if source_window.isMaximized():
        target_window.setMinimumSize(MAIN_MINIMUM_SIZE if fallback == "main" else AUTH_MINIMUM_SIZE)
        target_window.showMaximized()
        return

    source_geometry = source_window.geometry()
    minimum = MAIN_MINIMUM_SIZE if fallback == "main" else AUTH_MINIMUM_SIZE
    if source_geometry.width() < minimum.width() or source_geometry.height() < minimum.height():
        apply_window_size(target_window, fallback)
        return

    target_window.setMinimumSize(minimum)
    target_window.setGeometry(source_geometry)


def open_window_with_geometry(source_window, target_window, mode="main", transfer=False):
    if transfer:
        transfer_window_geometry(source_window, target_window, fallback=mode)
        if not target_window.isVisible():
            target_window.show()
    else:
        apply_window_size(target_window, mode)
        target_window.show()
