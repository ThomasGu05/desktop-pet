import sys
from pathlib import Path

from PyQt6.QtCore import Qt, QSize, QRect, QVariantAnimation, QUrl
from PyQt6.QtMultimedia import QSoundEffect
from PyQt6.QtGui import QMovie, QPainter
from PyQt6.QtWidgets import QApplication, QLabel


class DesktopPet(QLabel):
    def __init__(self):
        super().__init__()
        self.drag_offset = None

        assets = Path(__file__).resolve().parent / "assets"

        self.press_sound = QSoundEffect(self)
        self.press_sound.setSource(
            QUrl.fromLocalFile(str(assets / "duck_press.wav"))
        )
        self.press_sound.setLoopCount(1)
        self.press_sound.setVolume(0.5)

        self.release_sound = QSoundEffect(self)
        self.release_sound.setSource(
            QUrl.fromLocalFile(str(assets / "duck_release.wav"))
        )
        self.release_sound.setLoopCount(1)
        self.release_sound.setVolume(0.5)

        self.stretch = 1.0

        self.bounce = QVariantAnimation(self)
        self.bounce.setDuration(450)

        self.bounce.setStartValue(0.82)
        self.bounce.setKeyValueAt(0.30, 1.05)
        self.bounce.setKeyValueAt(0.55, 0.95)
        self.bounce.setKeyValueAt(0.82, 1.02)
        self.bounce.setEndValue(1.0)

        self.bounce.valueChanged.connect(self.update_stretch)

    def update_stretch(self, value):
        self.stretch = float(value)
        self.update()

    def paintEvent(self, event):
        movie = self.movie()

        if movie is None:
            return

        pixmap = movie.currentPixmap()

        if pixmap.isNull():
            return

        height = round(pixmap.height() * self.stretch)
        width = round(pixmap.width() * (2.0 - self.stretch))

        x = (self.width() - width) // 2
        y = self.height() - height - 10

        painter = QPainter(self)
        painter.setRenderHint(
            QPainter.RenderHint.SmoothPixmapTransform
        )
        painter.drawPixmap(QRect(x, y, width, height), pixmap)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_offset = (
                    event.globalPosition().toPoint()
                    - self.frameGeometry().topLeft()
            )

            self.bounce.stop()
            self.update_stretch(0.82)

            self.release_sound.stop()
            self.press_sound.stop()
            self.press_sound.play()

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
            if self.drag_offset is not None:
                self.bounce.stop()
                self.bounce.setStartValue(self.stretch)
                self.bounce.start()

                self.press_sound.stop()
                self.release_sound.stop()
                self.release_sound.play()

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
pet.setAlignment(Qt.AlignmentFlag.AlignCenter)

screen_area = pet.screen().availableGeometry()
margin = 20

x = screen_area.left() + screen_area.width() - pet.width() - margin
y = screen_area.top() + screen_area.height() - pet.height() - margin

pet.move(x, y)

gif_path = Path(__file__).resolve().parent / "assets" / "Anon.gif"
movie = QMovie(str(gif_path))

if not movie.isValid():
    raise RuntimeError(f"无法读取 GIF：{gif_path}")

movie.jumpToFrame(0)
size = movie.currentPixmap().size()
size.scale(QSize(200, 200), Qt.AspectRatioMode.KeepAspectRatio)
movie.setScaledSize(size)

pet.setMovie(movie)

pet.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
pet.customContextMenuRequested.connect(lambda position: app.quit())

pet.show()
movie.start()

sys.exit(app.exec())