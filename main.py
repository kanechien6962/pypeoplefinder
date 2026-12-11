"""PyFinder - Main Entry Point"""
import sys
import os
from pathlib import Path
from typing import Dict

from PyQt6.QtWidgets import (
    QApplication, QSystemTrayIcon, QMenu, QMessageBox, QDialog,
    QVBoxLayout, QLabel, QProgressBar, QPushButton,
    QWidget, QGraphicsDropShadowEffect
)
from PyQt6.QtCore import Qt, QTimer, QSharedMemory, QCoreApplication
from PyQt6.QtGui import QIcon, QAction, QFont, QPixmap, QPainter, QColor

from config import APP_NAME, APP_DATA_DIR, CONTACTS_ENC, CONTACTS_RESOURCE, THEME
from contact_store import get_store
from finder_ui import FinderBar
from outlook_sync import sync_contacts
from time_sync import TimeRecord

class SyncProgressDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent, Qt.WindowType.WindowTitleHint | Qt.WindowType.WindowCloseButtonHint)
        self.setWindowTitle("同步通訊錄")
        self.setFixedSize(240, 80)
        self.setModal(True)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        self.status_label = QLabel("準備中...")
        self.status_label.setFont(QFont("Segoe UI", 10))
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setFixedHeight(24)
        layout.addWidget(self.progress_bar)

        self.detail_label = QLabel("")
        self.detail_label.setFont(QFont("Segoe UI", 9))
        self.detail_label.setStyleSheet(f"color: {THEME['text_sub']};")
        layout.addWidget(self.detail_label)

        btn_layout = QVBoxLayout()
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.setFixedHeight(32)
        self.cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(self.cancel_btn)
        layout.addLayout(btn_layout)

        self._cancelled = False

    def update_progress(self, current: int, total: int, message: str):
        if total > 0:
            pct = int(current / total * 100)
            self.progress_bar.setValue(pct)
            self.progress_bar.setFormat(f"{pct}% ({current}/{total})")
        self.status_label.setText(message)
        QApplication.processEvents()

    def is_cancelled(self) -> bool:
        return self._cancelled

    def closeEvent(self, event):
        self._cancelled = True
        event.accept()


class ToastNotification(QWidget):
    def __init__(self, message: str, parent=None, duration_ms=1800):
        super().__init__(parent, Qt.WindowType.ToolTip | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.label = QLabel(message)
        self.label.setFont(QFont("Segoe UI", 10))
        self.label.setStyleSheet(
            f"QLabel {{"
            f"background-color: {THEME['surface']};"
            f"color: {THEME['text']};"
            f"border: 1px solid {THEME['border']};"
            f"border-radius: 8px;"
            f"padding: 10px 16px;"
            f"}}"
        )
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.label)

        from PyQt6.QtWidgets import QGraphicsDropShadowEffect
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(16)
        shadow.setOffset(0, 2)
        shadow.setColor(QColor(THEME["shadow"]))
        self.label.setGraphicsEffect(shadow)

        self.adjustSize()

        screen = QApplication.primaryScreen().availableGeometry()
        self.move(screen.right() - self.width() - 20, screen.bottom() - self.height() - 60)

        QTimer.singleShot(duration_ms, self.fade_out)

    def fade_out(self):
        self.close()
        self.deleteLater()

class PyFinderApp:
    def __init__(self):
        self.app = QApplication(sys.argv)
        self.app.setQuitOnLastWindowClosed(False)
        self.app.setStyle("Fusion")

        self.shared_memory = QSharedMemory(f"{APP_NAME}_single_instance")
        if not self.shared_memory.create(1):
            QMessageBox.warning(None, APP_NAME, "PeopleFinder 已經在執行中")
            sys.exit(0)

        self.store = get_store()
        self.store.load()

        self.finder = FinderBar()
        self.finder.closed.connect(self.on_finder_closed)
        self.show_finder()
        self.tray = self._create_tray()
        self._toast = None

        # QTimer.singleShot(1, TimeRecord.fetch_today_record)
        
        if not CONTACTS_ENC.exists() and not CONTACTS_RESOURCE.exists():
            QTimer.singleShot(500, self.auto_sync_on_first_run)

    def _create_tray(self) -> QSystemTrayIcon:
        tray = QSystemTrayIcon()
        icon_path = Path(__file__).parent / "resources" / "finder_256x256.ico"
        if icon_path.exists():
            tray.setIcon(QIcon(str(icon_path)))
        else:
            pixmap = QPixmap(32, 32)
            pixmap.fill(Qt.GlobalColor.transparent)
            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setBrush(QColor(THEME["accent"]))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(4, 4, 24, 24, 6, 6)
            painter.setPen(QColor("white"))
            painter.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
            painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "📇")
            painter.end()
            tray.setIcon(QIcon(pixmap))

        tray.setToolTip(f"{APP_NAME} - 點擊顯示搜尋列")

        menu = QMenu()
        menu.setStyleSheet(
            f"QMenu {{"
            f"background-color: {THEME['surface']};"
            f"border: 1px solid {THEME['border']};"
            f"border-radius: 8px;"
            f"padding: 6px;"
            f"}}"
            f"QMenu::item {{"
            f"padding: 8px 24px;"
            f"border-radius: 4px;"
            f"color: {THEME['text']};"
            f"}}"
            f"QMenu::item:selected {{"
            f"background-color: {THEME['accent_soft']};"
            f"color: {THEME['accent']};"
            f"}}"
            f"QMenu::separator {{"
            f"height: 1px;"
            f"background: {THEME['divider']};"
            f"margin: 4px 8px;"
            f"}}"
        )

        show_action = QAction("🔍  開啟搜尋列", menu)
        show_action.triggered.connect(self.show_finder)
        menu.addAction(show_action)

        menu.addSeparator()

        sync_action = QAction("🔄  同步通訊錄", menu)
        sync_action.triggered.connect(self.manual_sync)
        menu.addAction(sync_action)

        # folder_action = QAction("📂  開啟資料資料夾", menu)
        # folder_action.triggered.connect(self.open_data_folder)
        # menu.addAction(folder_action)

        opacity_menu = menu.addMenu("🌗  透明度")
        opacity_menu.setStyleSheet(menu.styleSheet())

        opacity_options = [
            ("100%（不透明）", 1.0),
            ("80%", 0.8),
            ("50%", 0.5),
            ("20%", 0.2),
        ]

        current_opacity = getattr(self.finder, "_opacity", 0.5)
        opacity_actions = []

        for label, val in opacity_options:
            act = QAction(label, opacity_menu)
            act.setCheckable(True)
            act.setChecked(abs(current_opacity - val) < 0.01)
            act.triggered.connect(
                lambda checked, v=val, a=act: self._on_opacity_changed(v, a, opacity_actions)
            )
            opacity_menu.addAction(act)
            opacity_actions.append(act)

        menu.addSeparator()

        quit_action = QAction("❌  結束", menu)
        quit_action.triggered.connect(self.quit_app)
        menu.addAction(quit_action)

        tray.setContextMenu(menu)
        tray.activated.connect(self.on_tray_activated)
        tray.show()

        return tray

    def on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.show_finder()

    def show_finder(self):
        if self.finder.isVisible():
            self.finder.hide_finder()
        else:
            if not self.store.is_loaded():
                self.show_toast("通訊錄尚未載入，請先同步")
                return
            self.finder.show_at_cursor()

    def on_finder_closed(self):
        pass
    def manual_sync(self):
        if not self._confirm_sync():
            return

        dialog = SyncProgressDialog()
        dialog.show()

        def progress_cb(current, total, message):
            if dialog.is_cancelled():
                return
            dialog.update_progress(current, total, message)

        QTimer.singleShot(100, lambda: self._run_sync(dialog, progress_cb))

    def _confirm_sync(self) -> bool:
        msg = QMessageBox()
        msg.setWindowTitle("同步通訊錄")
        msg.setText("這將從 Outlook 全域通訊清單下載最新聯絡人資料。\n根據聯絡人數量，可能需要數十秒到幾分鐘。")
        msg.setIcon(QMessageBox.Icon.Question)
        msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        msg.setDefaultButton(QMessageBox.StandardButton.Yes)
        msg.setStyleSheet(
            f"QMessageBox {{"
            f"background-color: {THEME['surface']};"
            f"}}"
            f"QLabel {{"
            f"color: {THEME['text']};"
            f"}}"
            f"QPushButton {{"
            f"background-color: {THEME['surface2']};"
            f"color: {THEME['text']};"
            f"border: 1px solid {THEME['border']};"
            f"border-radius: 6px;"
            f"padding: 6px 16px;"
            f"min-width: 80px;"
            f"}}"
            f"QPushButton:hover {{"
            f"background-color: {THEME['card_hover']};"
            f"}}"
        )
        return msg.exec() == QMessageBox.StandardButton.Yes

    def _run_sync(self, dialog: SyncProgressDialog, progress_cb):
        result = sync_contacts(progress_cb)

        if dialog.is_cancelled():
            dialog.accept()
            return

        dialog.accept()

        if result["success"]:
            self.store.load(force=True)
            count = result["count"]
            elapsed = result["elapsed"]
            self.show_toast(f"同步完成！共 {count} 筆聯絡人 ({elapsed:.1f}秒)")
        else:
            QMessageBox.critical(None, "同步失敗", result["error"])

    def auto_sync_on_first_run(self):
        dialog = SyncProgressDialog()
        dialog.status_label.setText("首次執行：正在下載通訊錄...")
        dialog.show()

        def progress_cb(current, total, message):
            if dialog.is_cancelled():
                return
            dialog.update_progress(current, total, message)

        QTimer.singleShot(100, lambda: self._run_first_sync(dialog, progress_cb))

    def _run_first_sync(self, dialog: SyncProgressDialog, progress_cb):
        result = sync_contacts(progress_cb)

        if dialog.is_cancelled():
            dialog.accept()
            return

        dialog.accept()

        if result["success"]:
            self.store.load(force=True)
            count = result["count"]
            elapsed = result["elapsed"]
            self.show_toast(f"首次同步完成！共 {count} 筆聯絡人 ({elapsed:.1f}秒)")
        else:
            self.show_toast(f"同步失敗: {result['error']}", 4000)
            QMessageBox.warning(None, "同步失敗", f"首次同步失敗，請稍後手動同步。\\n{result['error']}")

    def open_data_folder(self):
        os.startfile(APP_DATA_DIR)

    def _on_opacity_changed(self, opacity: float, active_action: QAction, all_actions: list):
        self.finder.set_opacity(opacity)
        for act in all_actions:
            act.setChecked(act is active_action)

    def show_toast(self, message: str, duration_ms=1800):
        if self._toast:
            self._toast.close()
        self._toast = ToastNotification(message, duration_ms=duration_ms)
        self._toast.show()

    def quit_app(self):
        self.tray.hide()
        self.app.quit()

    def run(self):
        return self.app.exec()


def main():
    app = PyFinderApp()
    sys.exit(app.run())


if __name__ == "__main__":
    main()