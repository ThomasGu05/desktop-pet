import sys
import time
from pathlib import Path

from PyQt6.QtCore import (
    Qt, QSize, QRect, QRectF, QVariantAnimation, QUrl,
    QTimer, QDateTime, QPoint, QObject, pyqtSignal
)
from PyQt6.QtGui import (
    QMovie, QPainter, QColor, QPen, QActionGroup
)
from PyQt6.QtWidgets import (
    QApplication, QLabel, QFrame, QPushButton,
    QVBoxLayout, QHBoxLayout, QMenu, QColorDialog,
    QWidgetAction
)
from PyQt6.QtMultimedia import QSoundEffect

class PomodoroTimer(QObject):
    FOCUS = "focus"
    BREAK = "break"

    changed = pyqtSignal()
    phase_finished = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.focus_seconds = 25 * 60
        self.break_seconds = 5 * 60

        self.phase = self.FOCUS
        self.running = False
        self.completed_focus = 0

        self._remaining = float(self.focus_seconds)
        self._deadline = 0.0

        self._ticker = QTimer(self)
        self._ticker.setInterval(200)
        self._ticker.timeout.connect(self._on_tick)

    @property
    def remaining_seconds(self):
        return max(0, int(self._remaining+0.999))

    @property
    def phase_total_seconds(self):
        return self._phase_seconds()

    def time_text(self):
        seconds = self.remaining_seconds
        return f"{seconds // 60:02d}:{seconds % 60:02d}"

    def _phase_seconds(self):
        if self.phase == self.FOCUS:
            return self.focus_seconds
        return self.break_seconds

    def _other_phase(self):
        if self.phase == self.FOCUS:
            return self.BREAK
        return self.FOCUS

    def start(self):
        if self.running:
            return
        if self._remaining <= 0.5:
            self._remaining =float(self._phase_seconds())
        self._deadline = time.monotonic() + self._remaining
        self.running = True
        self._ticker.start()
        self.changed.emit()

    def pause(self):
        if not self.running:
            return
        self._remaining = max(0.0, self._deadline - time.monotonic())
        self.running = False
        self._ticker.stop()
        self.changed.emit()

    def toggle(self):
        self.pause() if self.running else self.start()

    def reset(self):
        self.running = False
        self._ticker.stop()
        self._remaining = float(self._phase_seconds())
        self.changed.emit()

    def reset_all(self):
        self.completed_focus = 0
        self.phase = self.FOCUS
        self.reset()

    def skip(self):
        self._set_phase(self._other_phase(), running=self.running)

    def set_focus_minutes(self, minutes):
        self.focus_seconds = int(minutes * 60)
        if not self.running and self.phase == self.FOCUS:
            self._remaining = float(self.focus_seconds)
        self.changed.emit()

    def set_break_minutes(self, minutes):
        self.break_seconds = int(minutes * 60)
        if not self.running and self.phase == self.BREAK:
            self._remaining = float(self.break_seconds)
        self.changed.emit()

    def _set_phase(self, phase, running):
        self.phase = phase
        self._remaining = float(self._phase_seconds())
        self.running = running
        if running:
            self._deadline = time.monotonic() + self._remaining
            self._ticker.start()
        else:
            self._ticker.stop()
        self.changed.emit()

    def _on_tick(self):
        self._remaining = self._deadline - time.monotonic()
        if self._remaining > 0:
            self.changed.emit()
        else:
            self._finish_phase()

    def _finish_phase(self):
        finished = self.phase
        if finished == self.FOCUS:
            self.completed_focus += 1
            self._set_phase(self.BREAK, running=True)
        else:
            self._set_phase(self.FOCUS, running=False)
        self.phase_finished.emit(finished)

class Dashboard(QFrame):
    def __init__(self, pet, pomodoro):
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
        self.pomodoro = pomodoro
        self.setFixedSize(330, 210)

        self.setStyleSheet("""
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
        self.settings_button.setFixedHeight(28)
        self.settings_button.clicked.connect(self.open_settings)
        top_row.addWidget(self.settings_button)

        self.close_button = QPushButton("✕")
        self.close_button.setFixedSize(30, 28)
        self.close_button.clicked.connect(self.hide_panel)
        top_row.addWidget(self.close_button)

        layout.addLayout(top_row)

        self.clock = QLabel()
        self.clock.setAlignment(
            Qt.AlignmentFlag.AlignHCenter
            | Qt.AlignmentFlag.AlignTop
        )
        layout.addWidget(self.clock)

        divider = QFrame()
        divider.setFixedHeight(1)
        divider.setStyleSheet("background-color: #3a3e52; border: none;")
        layout.addWidget(divider)

        pomodoro_row = QHBoxLayout()
        self.timer_label = QLabel()
        pomodoro_row.addWidget(self.timer_label)
        pomodoro_row.addStretch()
        self.phase_label = QLabel()
        pomodoro_row.addWidget(self.phase_label)
        layout.addLayout(pomodoro_row)

        button_row = QHBoxLayout()
        self.start_button = QPushButton()
        self.start_button.clicked.connect(self.toggle_pomodoro)
        self.reset_button = QPushButton("↺ 重置")
        self.reset_button.clicked.connect(self.reset_pomodoro)
        self.skip_button = QPushButton("⏭ 跳过")
        self.skip_button.clicked.connect(self.skip_pomodoro)
        for button in (self.start_button, self.reset_button, self.skip_button):
            button_row.addWidget(button)
        layout.addLayout(button_row)

        layout.addSpacing(4)
        self.round_label = QLabel()
        self.round_label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(self.round_label)

        self.clock_timer = QTimer(self)
        self.clock_timer.timeout.connect(self.update_clock)

        self.hide_timer = QTimer(self)
        self.hide_timer.setSingleShot(True)
        self.hide_timer.timeout.connect(self.hide)

        self.update_clock()
        self.pomodoro.changed.connect(self.update_pomodoro)
        self.pomodoro.phase_finished.connect(self.on_phase_finished)
        self.update_pomodoro()

    def update_pomodoro(self):
        p = self.pomodoro
        self.timer_label.setText(p.time_text())
        self.round_label.setText(f"已完成 {p.completed_focus} 个番茄")
        self.start_button.setText("⏸ 暂停" if p.running else "▶ 开始")

        if p.phase == p.FOCUS:
            color, name = "#ff8a65", "专注"
        else:
            color, name = "#66d9a3", "休息"

        if p.running:
            name += "中"
        elif p.remaining_seconds < p.phase_total_seconds:
            name += " · 已暂停"
        else:
            name += " · 待开始"

        self.timer_label.setStyleSheet(
            f"color: {color}; font-size: 30px; font-weight: bold;"
        )
        self.phase_label.setStyleSheet(f"color: {color}; font-size: 12px;")
        self.phase_label.setText(name)
        self.round_label.setStyleSheet("color: #8a8fa8; font-size: 11px;")

    def toggle_pomodoro(self):
        self.pomodoro.toggle()
        self.restart_hide_timer()

    def reset_pomodoro(self):
        self.pomodoro.reset()
        self.restart_hide_timer()

    def skip_pomodoro(self):
        self.pomodoro.skip()
        self.restart_hide_timer()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = QRectF(0.5, 0.5, self.width() - 1, self.height() - 1)
        painter.setPen(QPen(QColor("#52566b"), 1))
        painter.setBrush(QColor("#242735"))
        painter.drawRoundedRect(rect, 16, 16)

    def restart_hide_timer(self):
        if self.pomodoro.running:
            self.hide_timer.stop()
        elif self.isVisible():
            self.hide_timer.start(5000)

    def hide_panel(self):
        self.hide_timer.stop()
        self.hide()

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

        gap = -10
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

    def show_panel(self, auto_hide=True):
        self.update_pomodoro()
        self.update_clock()
        self.position_above_pet()
        self.show()
        self.raise_()
        self.clock_timer.start(1000)
        if self.pomodoro.running or not auto_hide:
            self.hide_timer.stop()
        else:
            self.hide_timer.start(5000)

    def on_phase_finished(self, phase):
        self.pet.play_chime()
        self.pet.bounce_happily()
        self.show_panel(auto_hide=not self.pomodoro.running)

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

        focus_menu = menu.addMenu("专注时长")
        focus_group = QActionGroup(focus_menu)
        focus_group.setExclusive(True)
        for minutes in (15, 25, 45, 60):
            action = focus_menu.addAction(f"{minutes} 分钟")
            action.setCheckable(True)
            action.setChecked(
                self.pomodoro.focus_seconds == minutes * 60
            )
            focus_group.addAction(action)
            action.triggered.connect(
                lambda _checked, m=minutes:
                self.pomodoro.set_focus_minutes(m)
            )

        break_menu = menu.addMenu("休息时长")
        break_group = QActionGroup(break_menu)
        break_group.setExclusive(True)
        for minutes in (3, 5, 10, 15):
            action = break_menu.addAction(f"{minutes} 分钟")
            action.setCheckable(True)
            action.setChecked(
                self.pomodoro.break_seconds == minutes * 60
            )
            break_group.addAction(action)
            action.triggered.connect(
                lambda _checked, m=minutes:
                self.pomodoro.set_break_minutes(m)
            )

        reset_action = menu.addAction("重置番茄计数")
        reset_action.triggered.connect(self.pomodoro.reset_all)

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
            self.update_clock()
            self.update_pomodoro()
            if self.isVisible():
                if self.pomodoro.running:
                    self.hide_timer.stop()
                else:
                    self.hide_timer.start(5000)

class DesktopPet(QLabel):
    def __init__(self):
        super().__init__()
        self.drag_offset = None

        self.pomodoro = PomodoroTimer(self)
        self.dashboard = Dashboard(self, self.pomodoro)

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

    def play_chime(self):
        self.release_sound.stop()
        self.release_sound.play()

    def bounce_happily(self):
        self.bounce.stop()
        self.bounce.setStartValue(self.stretch)
        self.bounce.start()

    def show_dashboard(self):
        self.dashboard.show_panel(auto_hide=not self.pomodoro.running)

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
                    self.show_dashboard()

        self.drag_offset = None
        self.press_position = None
        self.dragging = False

        super().mouseReleaseEvent(event)
if __name__ == "__main__":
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