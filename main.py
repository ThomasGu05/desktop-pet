import sys
from pathlib import Path

from PyQt6.QtCore import (
    Qt, QSize, QRect, QVariantAnimation, QUrl,
    QTimer, QDateTime, QPoint
)
from PyQt6.QtGui import QMovie, QPainter, QColor
from PyQt6.QtWidgets import (
    QApplication, QLabel, QFrame, QPushButton,
    QVBoxLayout, QHBoxLayout, QMenu, QColorDialog,
    QWidgetAction
)
from PyQt6.QtMultimedia import QSoundEffect

class Dashboard(QFrame):
    def __init__(self, pet):
        super().__init__(
            pet,
            Qt.WindowType.Tool
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
        )

        self.pet = pet
        self.use_24_hour = True
        self.clock_color = QColor("#ffffff")

        self.setObjectName("dashboard")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(330, 130)

        self.setStyleSheet("""
            QFrame#dashboard {
                background-color: #242735;
                border: 1px solid #52566b;
                border-radius: 16px;
            }
            QLabel {
                background: transparent;
                border: none;
            }
            QPushButton {
                color: white;
                background-color: #41465c;
                border: none;
                border-radius: 8px;
                padding: 6px 10px;
            }
            QPushButton:hover {
                background-color: #606780;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 8, 18, 8)
        layout.setSpacing(0)

        top_row = QHBoxLayout()

        top_row.addStretch()

        self.settings_button = QPushButton("⚙ 设置")
        self.settings_button.clicked.connect(self.open_settings)
        top_row.addWidget(self.settings_button)

        layout.addLayout(top_row)

        self.clock = QLabel()
        self.clock.setAlignment(
            Qt.AlignmentFlag.AlignHCenter
            | Qt.AlignmentFlag.AlignTop
        )
        layout.addWidget(self.clock, 1)

        self.clock_timer = QTimer(self)
        self.clock_timer.timeout.connect(self.update_clock)

        self.hide_timer = QTimer(self)
        self.hide_timer.setSingleShot(True)
        self.hide_timer.timeout.connect(self.hide)

        self.update_clock()

    def update_clock(self):
        time_format = (
            "HH:mm:ss" if self.use_24_hour else "hh:mm:ss AP"
        )
        self.clock.setText(
            QDateTime.currentDateTime().toString(time_format)
        )

        font_size = 40 if self.use_24_hour else 30
        self.clock.setStyleSheet(
            f"color: {self.clock_color.name()};"
            f"font-size: {font_size}px;"
            "font-weight: bold;"
        )

    def position_above_pet(self):
        area = self.pet.screen().availableGeometry()

        x = self.pet.x() + (self.pet.width() - self.width()) // 2
        pixmap = self.pet.movie().currentPixmap()
        pet_top = (
                self.pet.y()
                + self.pet.height()
                - pixmap.height()
                - 10
        )

        gap = -40
        y = pet_top - self.height() - gap

        x = max(
            area.left(),
            min(x, area.left() + area.width() - self.width())
        )
        y = max(
            area.top(),
            min(y, area.top() + area.height() - self.height())
        )

        self.move(x, y)

    def show_for_five_seconds(self):
        self.update_clock()
        self.position_above_pet()
        self.show()
        self.raise_()
        self.clock_timer.start(1000)
        self.hide_timer.start(5000)

    def hideEvent(self, event):
        self.clock_timer.stop()
        self.hide_timer.stop()
        super().hideEvent(event)

    def open_settings(self):
        self.hide_timer.stop()

        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background-color: #303448;
                color: white;
                padding: 6px;
            }
            QMenu::item:selected {
                background-color: #606780;
            }
        """)

        color_action = menu.addAction("时钟颜色…")
        format_action = menu.addAction("使用 24 小时制")
        format_action.setCheckable(True)
        format_action.setChecked(self.use_24_hour)
        menu.addSeparator()

        exit_action = QWidgetAction(menu)

        exit_button = QPushButton("退出")
        exit_button.setFixedHeight(36)
        exit_button.setStyleSheet("""
            QPushButton {
                color: #ff6b6b;
                background-color: #303448;
                border: none;
                border-radius: 4px;
                padding: 0px 12px;
                text-align: left;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #54333d;
            }
        """)

        exit_action.setDefaultWidget(exit_button)
        menu.addAction(exit_action)

        def quit_app():
            self.hide_timer.stop()
            self.hide()
            menu.close()
            QApplication.quit()

        exit_button.clicked.connect(quit_app)

        try:
            selected = menu.exec(
                self.settings_button.mapToGlobal(
                    QPoint(0, self.settings_button.height())
                )
            )

            if selected == color_action:
                color = QColorDialog.getColor(
                    self.clock_color, self, "选择时钟颜色"
                )
                if color.isValid():
                    self.clock_color = color

            elif selected == format_action:
                self.use_24_hour = format_action.isChecked()

            self.update_clock()

        finally:
            if self.isVisible():
                self.hide_timer.start(5000)

class DesktopPet(QLabel):
    def __init__(self):
        super().__init__()
        self.drag_offset = None

        self.dashboard = Dashboard(self)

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

    def moveEvent(self, event):
        super().moveEvent(event)

        if hasattr(self, "dashboard") and self.dashboard.isVisible():
            self.dashboard.position_above_pet()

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
            self.press_position = event.globalPosition().toPoint()
            self.drag_offset = (
                self.press_position - self.frameGeometry().topLeft()
            )
            self.dragging = False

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
            position = event.globalPosition().toPoint()
            distance = (
                position - self.press_position
            ).manhattanLength()

            if distance >= QApplication.startDragDistance():
                self.dragging = True

            if self.dragging:
                self.move(position - self.drag_offset)

        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if self.drag_offset is not None:
                distance = (
                    event.globalPosition().toPoint()
                    - self.press_position
                ).manhattanLength()

                was_dragging = (
                    self.dragging
                    or distance >= QApplication.startDragDistance()
                )

                self.bounce.stop()
                self.bounce.setStartValue(self.stretch)
                self.bounce.start()

                self.press_sound.stop()
                self.release_sound.stop()
                self.release_sound.play()

                if not was_dragging:
                    self.dashboard.show_for_five_seconds()

            self.drag_offset = None
            self.press_position = None
            self.dragging = False

        super().mouseReleaseEvent(event)


        super().mouseReleaseEvent(event)


app = QApplication(sys.argv)

pet = DesktopPet()

pet.setWindowFlags(
    Qt.WindowType.FramelessWindowHint
    | Qt.WindowType.WindowStaysOnTopHint
    | Qt.WindowType.NoDropShadowWindowHint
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

pet.show()
movie.start()

sys.exit(app.exec())