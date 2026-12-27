from datetime import datetime, timezone

from PyQt5.QtWidgets import (
    QBoxLayout, QFrame, QGridLayout, QHBoxLayout, QLabel, QMessageBox,
    QPushButton, QScrollArea, QSizePolicy, QVBoxLayout, QWidget,
)
from PyQt5.QtGui import QPixmap
from PyQt5.QtCore import Qt, QTimer

from api.api_client import APIClient, ApiWorker
from components.banner_4 import Banner4
from components.form_dropdown import FormDropdown
from components.onboarding_table import OnboardingTable
from components.employee_activity import EmployeeActivity
from components.donut_card import DonutChartCard
from components.search_input import SearchInput
from components.style_constants import (
    COLOR_TEXT_PRIMARY, COLOR_TEXT_MUTED, FONT_FAMILY, COLOR_BORDER,
)

TABLE_MIN_HEIGHT = 320
CARD_MIN_HEIGHT = 280
STACK_BODY_BELOW = 1000
BANNERS_2COL_BELOW = 880
SIDE_CARDS_ROW_FROM = 760
FILTERS_2COL_BELOW = 640

# name: (colour, progress %, stage shown in the table, banner subtitle)
STAGES = {
    "Waiting":         ("#8AA2C3", 25,  "Created",   "Chama created"),
    "In progress":     ("#0066FF", 50,  "Members",   "Adding members"),
    "Almost done":     ("#FFD900", 75,  "Officials", "Setting officials"),
    "Needs attention": ("#FF002B", None, "Suspended", "Flagged or suspended"),
    "Completed":       ("#05FA80", 100, "Active",    "Done and active"),
}
CATEGORIES = [(name, stage[0]) for name, stage in STAGES.items()]

ACTIVITY_TEXT = {
    "chama.created": "Started onboarding",
    "chama.updated": "Updated",
    "chama.assigned": "Assigned a facilitator to",
    "chama.unassigned": "Removed a facilitator from",
    "chama.status_changed": "Changed the status of",
}


def parse_time(value):
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def time_ago(value):
    then = parse_time(value)
    if then is None:
        return ""
    seconds = (datetime.now(timezone.utc) - then).total_seconds()
    if seconds < 60:
        return "Just now"
    for size, unit in ((86400, "day"), (3600, "hour"), (60, "minute")):
        if seconds >= size:
            count = int(seconds // size)
            return f"{count} {unit}{'s' if count != 1 else ''} ago"


def stage_of(chama):
    """The one place that decides which stage a chama is in."""
    if chama.get("status") == "suspended":
        return "Needs attention"
    if chama.get("status") == "active":
        return "Completed"
    if chama.get("officials_count", 0) > 0:
        return "Almost done"
    if chama.get("member_count", 0) > 0:
        return "In progress"
    return "Waiting"


def to_row(chama):
    category = stage_of(chama)
    colour, progress, stage, _ = STAGES[category]
    if progress is None:    # a suspended chama keeps the progress it had reached
        if chama.get("officials_count", 0) > 0:
            progress = 75
        elif chama.get("member_count", 0) > 0:
            progress = 50
        else:
            progress = 25

    created = parse_time(chama.get("created_at"))
    assigned = chama.get("assigned_to") or []
    return {
        "public_id": chama.get("public_id"),
        "chama_name": chama.get("chama_name", ""),
        "facilitator": assigned[0]["name"] if assigned else "Unassigned",
        "progress": progress,
        "color": colour,        # for the progress bar, same as the donut
        "status": stage,
        "started": created.astimezone().strftime("%d %b %Y") if created else "",
        "category": category,
    }


class Onboarding(QFrame):
    def __init__(self, api_client=None):
        super().__init__()
        self.setObjectName("onboarding")
        self.api_client = api_client or APIClient()
        self.rows = []
        self._workers = set()

        self.initUi()
        self.setStylesheet()
        self.connect_signals()

    def initUi(self):
        main_layout = QHBoxLayout(self)
        container_widget = QWidget()
        container_widget.setObjectName("container_widget")
        main_layout.addWidget(container_widget)

        content = QVBoxLayout(container_widget)
        content.setSpacing(14)

        header_widget = QWidget()
        header_row = QHBoxLayout(header_widget)
        header_row.setSpacing(12)

        icon = QLabel()
        icon.setFixedSize(50, 50)
        pixmap = QPixmap("resources/onboarding_1.svg")
        icon.setPixmap(pixmap.scaled(49, 49, Qt.KeepAspectRatio, Qt.SmoothTransformation))

        text_col = QVBoxLayout()
        text_col.setSpacing(2)
        header = QLabel("Onboarding")
        header.setObjectName("header")
        label = QLabel("Track chama setup and identify incomplete onboarding.")
        label.setObjectName("label")
        label.setWordWrap(True)
        text_col.addWidget(header)
        text_col.addWidget(label)

        header_row.addWidget(icon)
        header_row.addLayout(text_col, 1)
        header_widget.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        content.addWidget(header_widget)

        icons = {
            "Waiting": "resources/paused.svg",
            "In progress": "resources/in_progress.svg",
            "Almost done": "resources/almost_done.svg",
            "Needs attention": "resources/warning.svg",
            "Completed": "resources/active_users.svg",
        }
        self.stage_banners = {
            name: Banner4(icons[name], "0", name, stage[3])
            for name, stage in STAGES.items()
        }
        self._banners = list(self.stage_banners.values())
        for banner in self._banners:
            banner.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Maximum)

        self.banner_grid = QGridLayout()
        self.banner_grid.setSpacing(12)
        self._banner_cols = 0
        self._reflow_banners(5)
        content.addLayout(self.banner_grid)

        self.search = SearchInput("Search...")
        self.facilitators_dropdown = self._make_dropdown([])
        self.progress_dropdown = self._make_dropdown(["25%", "50%", "75%", "100%"])
        self.status_dropdown = self._make_dropdown(
            [stage[2] for stage in STAGES.values()])

        self.clear_btn = QPushButton("Clear Filters")
        self.clear_btn.setObjectName("clear_filters_button")
        self.clear_btn.setCursor(Qt.PointingHandCursor)
        self.clear_btn.setFixedSize(110, 40)

        self._filter_boxes = [
            self._make_filter("Facilitator", self.facilitators_dropdown),
            self._make_filter("Progress", self.progress_dropdown),
            self._make_filter("Status", self.status_dropdown),
            self._make_clear_box(self.clear_btn),
        ]
        self.filter_grid = QGridLayout()
        self.filter_grid.setContentsMargins(0, 0, 0, 0)
        self.filter_grid.setHorizontalSpacing(12)
        self.filter_grid.setVerticalSpacing(8)
        self._filter_cols = 0
        self._reflow_filters(4)

        self.onboarding_chamas_table = OnboardingTable()
        self.onboarding_chamas_table.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.onboarding_chamas_table.setMinimumHeight(TABLE_MIN_HEIGHT)

        left_col = QVBoxLayout()
        left_col.setContentsMargins(0, 0, 0, 0)
        left_col.setSpacing(12)
        left_col.addWidget(self.search, alignment=Qt.AlignLeft)
        left_col.addLayout(self.filter_grid)
        left_col.addWidget(self.onboarding_chamas_table, 1)

        self.card_chart = DonutChartCard(
            title="Chama Onboarding",
            center_caption="Total Chamas",
            data=[(name, 0, colour) for name, colour in CATEGORIES],
        )
        self.card_chart.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.card_chart.setMinimumHeight(CARD_MIN_HEIGHT)

        recent_onboarding = QFrame()
        recent_onboarding.setObjectName("recent_onboarding")
        recent_onboarding.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        recent_onboarding.setMinimumHeight(CARD_MIN_HEIGHT)
        ro_layout = QVBoxLayout(recent_onboarding)
        ro_layout.setContentsMargins(18, 16, 18, 16)
        ro_layout.setSpacing(10)

        ro_title = QLabel("Recent Onboarding Activities")
        ro_title.setObjectName("card_title")

        activity_scroll = QScrollArea()
        activity_scroll.setObjectName("activity_scroll")
        activity_scroll.setWidgetResizable(True)
        activity_scroll.setFrameShape(QFrame.NoFrame)
        activity_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        activity_holder = QWidget()
        activity_holder.setObjectName("activity_holder")
        self.recent_onboarding_layout = QVBoxLayout(activity_holder)
        self.recent_onboarding_layout.setContentsMargins(0, 0, 0, 0)
        self.recent_onboarding_layout.setSpacing(0)
        self.recent_onboarding_layout.addStretch()
        activity_scroll.setWidget(activity_holder)

        ro_layout.addWidget(ro_title)
        ro_layout.addWidget(activity_scroll, 1)

        self.right_col = QBoxLayout(QBoxLayout.TopToBottom)
        self.right_col.setContentsMargins(0, 0, 0, 0)
        self.right_col.setSpacing(16)
        self.right_col.addWidget(self.card_chart, 1)
        self.right_col.addWidget(recent_onboarding, 1)

        self.body = QBoxLayout(QBoxLayout.LeftToRight)
        self.body.setContentsMargins(0, 0, 0, 0)
        self.body.setSpacing(16)
        self.body.addLayout(left_col)
        self.body.addLayout(self.right_col)
        self._set_body_stacked(False)

        scroll = QScrollArea()
        scroll.setObjectName("onboarding_scroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        scroll_content = QWidget()
        scroll_content.setObjectName("scroll_content")
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setContentsMargins(0, 0, 6, 0)
        scroll_layout.addLayout(self.body)
        scroll.setWidget(scroll_content)

        content.addWidget(scroll, 1)

    def _make_dropdown(self, items):
        return FormDropdown("All", ["All"] + items, height=40,
                            icon_path="resources/down_arrow.svg")

    @staticmethod
    def _combo(dropdown):
        return getattr(dropdown, "combo", dropdown)

    def connect_signals(self):
        self.search.textChanged.connect(lambda _text: self.apply_filters())
        for dropdown in (self.facilitators_dropdown, self.progress_dropdown,
                         self.status_dropdown):
            self._combo(dropdown).currentTextChanged.connect(
                lambda _text: self.apply_filters())
        self.clear_btn.clicked.connect(self.clear_filters)

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(0, self.refresh)    # fresh data on every visit

    def refresh(self):
        if self._workers:
            return
        worker = ApiWorker(self._fetch)
        worker.success.connect(self.on_loaded)
        worker.error.connect(
            lambda msg: QMessageBox.warning(self, "Onboarding", msg))
        worker.finished.connect(lambda w=worker: self._workers.discard(w))
        self._workers.add(worker)
        worker.start()

    def _fetch(self):
        """Runs in the worker thread."""
        chamas = self.api_client.list_chamas(page=None)    # every chama
        try:
            logs = self.api_client.list_audit_logs(page=1, page_size=100, search="chama.")
        except Exception as e:    # e.g. no permission to view audits
            print(f"[DEBUG] Activities unavailable: {e}")
            logs = []
        return chamas, logs

    def on_loaded(self, payload):
        chamas, logs = payload
        if isinstance(chamas, dict):
            chamas = chamas.get("results", [])
        if isinstance(logs, dict):
            logs = logs.get("results", [])

        self.rows = [to_row(c) for c in chamas or [] if c.get("status") != "closed"]
        self.update_facilitators()
        self.update_summary()
        self.apply_filters()

        self.clear_activities()
        for log in (logs or [])[:10]:
            text = ACTIVITY_TEXT.get(log.get("action"), log.get("action", ""))
            self.add_activity(
                log.get("actor_email") or "System",
                f"{text} '{log.get('target_label', '')}'",
                time_ago(log.get("created_at")),
            )

    def update_facilitators(self):
        combo = self._combo(self.facilitators_dropdown)
        selected = combo.currentText()
        combo.blockSignals(True)
        combo.clear()
        combo.addItems(["All"] + sorted({row["facilitator"] for row in self.rows}))
        combo.setCurrentIndex(max(0, combo.findText(selected)))
        combo.blockSignals(False)

    def update_summary(self):
        counts = {name: 0 for name, _ in CATEGORIES}
        for row in self.rows:
            counts[row["category"]] += 1

        for name, banner in self.stage_banners.items():
            banner.setHeader(counts[name])
        self.load_onboarding(
            [(name, counts[name], colour) for name, colour in CATEGORIES])

    def apply_filters(self):
        query = self.search.entry.text().strip().lower()
        facilitator = self._combo(self.facilitators_dropdown).currentText()
        progress = self._combo(self.progress_dropdown).currentText()
        status = self._combo(self.status_dropdown).currentText()

        self.load_chamas([
            row for row in self.rows
            if (query in row["chama_name"].lower() or query in row["facilitator"].lower())
            and facilitator in ("", "All", row["facilitator"])
            and progress in ("", "All", f"{row['progress']}%")
            and status in ("", "All", row["status"])
        ])

    def clear_filters(self):
        widgets = [self.search.entry] + [
            self._combo(d) for d in (self.facilitators_dropdown,
                                     self.progress_dropdown, self.status_dropdown)]
        for widget in widgets:
            widget.blockSignals(True)

        self.search.entry.clear()
        for combo in widgets[1:]:
            combo.setCurrentIndex(combo.findText("All"))

        for widget in widgets:
            widget.blockSignals(False)
        self.apply_filters()

    def load_chamas(self, rows):
        self.onboarding_chamas_table.populate(rows)

    def load_onboarding(self, data):
        self.card_chart.set_data(data)

    def add_activity(self, name, activity, time_text, avatar_path=None):
        kwargs = {"avatar_path": avatar_path} if avatar_path else {}
        row = EmployeeActivity(name, activity, time_text, **kwargs)
        self.recent_onboarding_layout.insertWidget(
            self.recent_onboarding_layout.count() - 1, row)

    def clear_activities(self):
        while self.recent_onboarding_layout.count() > 1:
            item = self.recent_onboarding_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def _make_filter(self, text, dropdown):
        box = QWidget()
        layout = QVBoxLayout(box)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        label = QLabel(text)
        label.setObjectName("filter_label")
        dropdown.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        layout.addWidget(label)
        layout.addWidget(dropdown)
        return box

    def _make_clear_box(self, button):
        box = QWidget()
        layout = QVBoxLayout(box)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addStretch()
        layout.addWidget(button, alignment=Qt.AlignLeft)
        return box

    @staticmethod
    def _fill_grid(grid, widgets, columns):
        while grid.count():
            grid.takeAt(0)
        for c in range(len(widgets)):
            grid.setColumnStretch(c, 0)
        for i, widget in enumerate(widgets):
            grid.addWidget(widget, i // columns, i % columns)
        for c in range(columns):
            grid.setColumnStretch(c, 1)

    def _reflow_banners(self, columns):
        if columns != self._banner_cols:
            self._banner_cols = columns
            self._fill_grid(self.banner_grid, self._banners, columns)

    def _banners_need_width(self):
        banners = sum(b.minimumSizeHint().width() for b in self._banners)
        return max(BANNERS_2COL_BELOW, banners + 4 * 12 + 80)

    def _reflow_filters(self, columns):
        if columns != self._filter_cols:
            self._filter_cols = columns
            self._fill_grid(self.filter_grid, self._filter_boxes, columns)
            if columns == 4:
                self.filter_grid.setColumnStretch(3, 0)

    def _set_body_stacked(self, stacked):
        direction = QBoxLayout.TopToBottom if stacked else QBoxLayout.LeftToRight
        if self.body.direction() != direction:
            self.body.setDirection(direction)
        self.body.setStretch(0, 1 if stacked else 3)
        self.body.setStretch(1, 1 if stacked else 2)

    def _set_right_side_by_side(self, side_by_side):
        direction = QBoxLayout.LeftToRight if side_by_side else QBoxLayout.TopToBottom
        if self.right_col.direction() != direction:
            self.right_col.setDirection(direction)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        width = event.size().width()
        stacked = width < STACK_BODY_BELOW
        self._reflow_banners(5 if width >= self._banners_need_width() else 3)
        self._reflow_filters(4 if width >= FILTERS_2COL_BELOW else 2)
        self._set_body_stacked(stacked)
        self._set_right_side_by_side(stacked and width >= SIDE_CARDS_ROW_FROM)

    def setStylesheet(self):
        self.setStyleSheet(f"""
            QWidget#container_widget{{
                border: 1px solid {COLOR_BORDER};
                background-color: #FFFFFF;
                border-radius: 10px;
            }}
            QWidget#scroll_content, QWidget#activity_holder{{
                background-color: #FFFFFF;
            }}
            QScrollArea#onboarding_scroll, QScrollArea#activity_scroll{{
                border: none;
            }}
            QFrame#recent_onboarding{{
                border: 1px solid {COLOR_BORDER};
                background-color: #FFFFFF;
                border-radius: 16px;
            }}
            QLabel#header{{
                font-family: {FONT_FAMILY};
                color:{COLOR_TEXT_PRIMARY};
                font-size: 22px;
                font-weight: 600;
            }}
            QLabel#label{{
                font-family: {FONT_FAMILY};
                color:{COLOR_TEXT_MUTED};
                font-size: 14px;
            }}
            QLabel#card_title{{
                font-family: {FONT_FAMILY};
                color:{COLOR_TEXT_PRIMARY};
                font-size: 16px;
                font-weight: 600;
                background: transparent;
                border: none;
            }}
            QLabel#filter_label{{
                font-family: {FONT_FAMILY};
                color:{COLOR_TEXT_MUTED};
                font-size: 13px;
            }}
            QPushButton#clear_filters_button{{
                font-family: {FONT_FAMILY};
                font-size: 12px;
                color: {COLOR_TEXT_MUTED};
                background-color: #FFFFFF;
                border: 1px solid {COLOR_BORDER};
                border-radius: 5px;
            }}
            QPushButton#clear_filters_button:hover{{
                background-color: #F0F2F4;
                color: {COLOR_TEXT_PRIMARY};
            }}
            QPushButton#clear_filters_button:pressed{{
                background-color: #E4E7EA;
            }}
            QScrollBar:vertical{{
                border: none;
                background: transparent;
                width: 10px;
                margin: 2px;
            }}
            QScrollBar::handle:vertical{{
                background: #c4c4c4;
                border-radius: 5px;
                min-height: 24px;
            }}
            QScrollBar::handle:vertical:hover{{
                background: #a6a6a6;
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical{{
                height: 0px;
            }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical{{
                background: none;
            }}
        """)
