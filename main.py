import sys
from pathlib import Path

from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QMovie
from PyQt6.QtWidgets import QApplication, QLabel


class DesktopPet(QLabel):
    def __init__(self):
        super().__init__()
        self.drag_offset = None

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_offset = (
                event.globalPosition().toPoint()
                - self.frameGeometry().topLeft()
            )

        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if (
            event.buttons() & Qt.MouseButton.LeftButton
            and self.drag_offset is not None
        ):
            self.move(
                event.globalPosition().toPoint()
                - self.drag_offset
            )

        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_offset = None

        super().mouseReleaseEvent(event)


app = QApplication(sys.argv)

pet = DesktopPet()

pet.setWindowFlags(
    Qt.WindowType.FramelessWindowHint
    | Qt.WindowType.WindowStaysOnTopHint
)

pet.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
pet.setStyleSheet("background: transparent;")

pet.resize(250, 250)
pet.move(300, 300)
pet.setAlignment(Qt.AlignmentFlag.AlignCenter)

gif_path = Path(__file__).resolve().parent / "assets" / "Anon.gif"
movie = QMovie(str(gif_path))

if not movie.isValid():
    raise RuntimeError(f"无法读取 GIF：{gif_path}")

movie.jumpToFrame(0)
size = movie.currentPixmap().size()
size.scale(QSize(250, 250), Qt.AspectRatioMode.KeepAspectRatio)
movie.setScaledSize(size)

pet.setMovie(movie)

pet.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
pet.customContextMenuRequested.connect(lambda position: app.quit())

pet.show()
movie.start()

sys.exit(app.exec())