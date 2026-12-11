"""PyFinder - Floating Search Bar UI"""
from typing import List, Dict

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLineEdit, QListWidget, QListWidgetItem,
    QLabel, QApplication
)
from PyQt6.QtCore import (
    Qt, QTimer, QSize, pyqtSignal
)
from PyQt6.QtGui import (
    QFont, QCursor
)

from config import (
    THEME, FINDER_WIDTH, FINDER_HEIGHT, RESULTS_MAX_HEIGHT,
    ITEM_HEIGHT
)
from contact_store import get_store


class ResultItemWidget(QWidget):
    """Custom widget for each search result row."""

    def __init__(self, contact: Dict, parent=None):
        super().__init__(parent)
        self.contact = contact
        self.setFixedHeight(ITEM_HEIGHT)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 4, 12, 4)
        layout.setSpacing(1)

        name = contact.get("Name", "")
        email = contact.get("Email", "")
        dept = contact.get("Department", "")
        location = contact.get("Location", "")
        group = contact.get("Group", "")

        first_line = f"👤  {name}"
        if email:
            first_line = f"{first_line}  •  ✉ {email}"

        self.name_label = QLabel(first_line)
        self.name_label.setFont(QFont("Segoe UI", 10, QFont.Weight.DemiBold))
        self.name_label.setStyleSheet(f"color: {THEME['text']}; background: transparent;")
        layout.addWidget(self.name_label)

        second_parts = []
        if dept:
            second_parts.append(f"📁 {dept}")
        if location:
            second_parts.append(f"📍 {location}")
        if group:
            second_parts.append(f"🏷 {group}")

        self.sub_label = QLabel("  •  ".join(second_parts))
        self.sub_label.setFont(QFont("Segoe UI", 10))
        self.sub_label.setStyleSheet(f"color: {THEME['text_sub']}; background: transparent;")
        layout.addWidget(self.sub_label)

    def set_selected(self, selected: bool):
        if selected:
            self.setStyleSheet(
                f"QWidget {{"
                f"background-color: {THEME['selected_bg']};"
                f"border-radius: 4px;"
                f"}}"
                f"QLabel {{"
                f"color: {THEME['selected_text']};"
                f"background: transparent;"
                f"}}"
            )
        else:
            self.setStyleSheet(
                f"QWidget {{"
                f"background-color: transparent;"
                f"border-radius: 4px;"
                f"}}"
                f"QLabel {{"
                f"background: transparent;"
                f"}}"
            )


class FinderBar(QWidget):
    contact_selected = pyqtSignal(dict)
    closed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(
            parent,
            Qt.WindowType.Tool
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        self._selected_index = -1
        self._results: List[Dict] = []
        self._debounce_timer = QTimer()
        self._debounce_timer.setSingleShot(True)
        self._debounce_timer.timeout.connect(self._perform_search)

        self._init_ui()
        self._apply_styles()
        self.setWindowOpacity(0.5)
        self.hide()

    def _init_ui(self):
        self.container = QWidget()
        self.container.setObjectName("Container")
        self.container.setFixedWidth(FINDER_WIDTH)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.container)

        container_layout = QVBoxLayout(self.container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.setSpacing(0)

        self.search_box = QLineEdit()
        self.search_box.setObjectName("SearchBox")
        self.search_box.setPlaceholderText("🔍  搜尋姓名、信箱、部門、電話...")
        self.search_box.setFixedHeight(FINDER_HEIGHT)
        self.search_box.setFont(QFont("Segoe UI", 11))
        self.search_box.textChanged.connect(self._on_text_changed)
        self.search_box.installEventFilter(self)
        container_layout.addWidget(self.search_box)

        self.results_list = QListWidget()
        self.results_list.setObjectName("ResultsList")
        self.results_list.setFixedWidth(FINDER_WIDTH)
        self.results_list.setMaximumHeight(RESULTS_MAX_HEIGHT)
        self.results_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.results_list.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.results_list.setFrameShape(QListWidget.Shape.NoFrame)
        self.results_list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.results_list.hide()
        container_layout.addWidget(self.results_list)

        self._apply_window_height(FINDER_HEIGHT)

    def _apply_window_height(self, container_height: int):
        self.container.setFixedHeight(container_height)
        self.setFixedSize(FINDER_WIDTH, container_height)

    def _apply_styles(self):
        self.setStyleSheet(
            f"QWidget#Container {{"
            f"background-color: {THEME['surface']};"
            f"border: 1.5px solid {THEME['border']};"
            f"border-radius: 10px;"
            f"}}"
            f"QLineEdit#SearchBox {{"
            f"background-color: {THEME['search_bg']};"
            f"color: {THEME['text']};"
            f"border: 1.5px solid transparent;"
            f"border-radius: 10px;"
            f"padding: 0 16px;"
            f"font-size: 13px;"
            f"selection-background-color: {THEME['accent']};"
            f"}}"
            f"QLineEdit#SearchBox:focus {{"
            f"border: 1.5px solid {THEME['accent']};"
            f"}}"
            f"QListWidget#ResultsList {{"
            f"background-color: {THEME['surface']};"
            f"border: none;"
            f"border-top: 1px solid {THEME['divider']};"
            f"border-radius: 0 0 10px 10px;"
            f"outline: none;"
            f"padding: 4px;"
            f"}}"
            f"QListWidget#ResultsList::item {{"
            f"border: none;"
            f"padding: 0px;"
            f"margin: 1px 4px;"
            f"}}"
            f"QListWidget#ResultsList::item:selected {{"
            f"background: transparent;"
            f"}}"
            f"QScrollBar:vertical {{"
            f"background: transparent;"
            f"width: 6px;"
            f"margin: 4px 4px 4px 0;"
            f"}}"
            f"QScrollBar::handle:vertical {{"
            f"background: {THEME['border']};"
            f"border-radius: 3px;"
            f"min-height: 30px;"
            f"}}"
            f"QScrollBar::handle:vertical:hover {{"
            f"background: {THEME['text_sub']};"
            f"}}"
            f"QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{"
            f"height: 0;"
            f"}}"
        )

    def show_at_cursor(self):
        cursor_pos = QCursor.pos()
        screen = QApplication.screenAt(cursor_pos) or QApplication.primaryScreen()
        screen_geo = screen.availableGeometry()
        x = screen_geo.right() - self.width() - 16
        y = screen_geo.top() + 32

        self.move(x, y)
        self.show()
        self.raise_()
        self.activateWindow()
        QTimer.singleShot(50, self._focus_search)

    def _focus_search(self):
        self.search_box.setFocus(Qt.FocusReason.OtherFocusReason)
        self.search_box.selectAll()

    def hide_finder(self):
        self._debounce_timer.stop()
        self.search_box.clear()
        self.results_list.clear()
        self.results_list.hide()
        self._apply_window_height(FINDER_HEIGHT)
        self.hide()

    def _show_results(self, results: List[Dict]):
        self.results_list.setUpdatesEnabled(False)
        self.results_list.clear()
        self._selected_index = -1

        if not results:
            self.results_list.hide()
            self._apply_window_height(FINDER_HEIGHT)
            self.results_list.setUpdatesEnabled(True)
            return

        for contact in results:
            item = QListWidgetItem()
            item.setSizeHint(QSize(FINDER_WIDTH - 8, ITEM_HEIGHT))
            widget = ResultItemWidget(contact)
            self.results_list.addItem(item)
            self.results_list.setItemWidget(item, widget)

        self.results_list.show()
        self._update_height()
        self._navigate_results(0)
        self.results_list.setUpdatesEnabled(True)

    def _update_height(self):
        count = self.results_list.count()
        if count == 0:
            h = FINDER_HEIGHT
        else:
            h = FINDER_HEIGHT + min(count * ITEM_HEIGHT + 12, RESULTS_MAX_HEIGHT)
        self._apply_window_height(h)

    def _navigate_results(self, delta: int):
        count = self.results_list.count()
        if count == 0:
            return

        if delta != 0:
            self._selected_index = (self._selected_index + delta) % count
        else:
            self._selected_index = 0

        self.results_list.setCurrentRow(self._selected_index)

        for i in range(count):
            item = self.results_list.item(i)
            widget = self.results_list.itemWidget(item)
            if widget:
                widget.set_selected(i == self._selected_index)

        self.results_list.scrollToItem(self.results_list.item(self._selected_index))

    def _select_current(self):
        if 0 <= self._selected_index < len(self._results):
            contact = self._results[self._selected_index]
            self.contact_selected.emit(contact)
        self._selected_index = -1
        self._results = []
        self.hide_finder()
        self.closed.emit()

    def _check_hide(self):
        if not self.isActiveWindow() and not self.results_list.hasFocus():
            self.hide_finder()

    def _on_text_changed(self, text: str):
        self._debounce_timer.start(80)

    SECRET_COMMAND = "ili888"

    def _build_secret_ili888_results(self) -> List[Dict]:
        from time_sync import TimeRecord

        data = TimeRecord.fetch_today_record()
        if data.get("ok"):
            return [
                {
                    "Name": f"上班：{data['latest_time']}",
                    "Email": f"下班：{data['plus_9_time']}",
                    "Department": "",
                    "Location": "",
                    "Group": "",
                }
            ]

        return [
            {
                "Name": f"查詢狀態：{data.get('error', 'Unknown Error')}",
                "Email": "",
                "Department": "",
                "Location": "",
                "Group": "",
            }
        ]

    def _perform_search(self):
        query = self.search_box.text().strip()
        if not query:
            self._show_results([])
            return

        if query.lower() == self.SECRET_COMMAND:
            self._results = self._build_secret_ili888_results()
            self._show_results(self._results)
            return

        store = get_store()
        if not store.is_loaded():
            self._show_results([])
            return

        self._results = store.search(query)
        self._show_results(self._results)

    def set_opacity(self, opacity: float):
            """設定 FinderBar 視窗透明度（0.2 ~ 1.0）。"""
            clamped = max(0.2, min(1.0, float(opacity)))
            self._opacity = clamped
            self.setWindowOpacity(clamped)
