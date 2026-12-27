from datetime import datetime

from PyQt5.QtWidgets import (
    QBoxLayout, QFrame, QGridLayout, QHBoxLayout, QLabel, QScrollArea,
    QSizePolicy, QVBoxLayout, QWidget,
)
from PyQt5.QtGui import QPixmap
from PyQt5.QtCore import Qt, QTimer

from api.api_client import APIClient, ApiWorker
from components.banner_4 import Banner4
from components.graph import GrowthCard
from components.employee_activity import EmployeeActivity
from components.custom_table import CustomTable
from components.status_badge import StatusBadge
from components.donut_card import DonutChartCard
from components.style_constants import (
    COLOR_BORDER, COLOR_TEXT_MUTED, COLOR_TEXT_PRIMARY, FONT_FAMILY,
)
# same stages and colours as the Onboarding screen
from widgets.onboarding_dashboard import (
    CATEGORIES, STAGES, stage_of, parse_time, time_ago,
)

CARD_MIN_HEIGHT = 300
STACK_ROWS_BELOW = 1000
BANNERS_2COL_BELOW = 880
RECENT_CHAMAS = 5
RECENT_ACTIVITIES = 10
AUTO_REFRESH_MS = 30000

ACTIVITY_TEXT = {
    "chama.created": "Created chama",
    "chama.updated": "Updated chama",
    "chama.status_changed": "Changed the status of",
    "chama.assigned": "Assigned a facilitator to",
    "chama.unassigned": "Removed a facilitator from",
    "chama.auto_unassigned": "Released a terminated employee from",
    "chama.role_set": "Set a facilitator role in",
    "create_employee": "Added employee",
    "update_employee": "Updated employee",
    "delete_employee": "Deleted employee",
}


def activity_text(log):
    action = log.get("action", "")
    text = ACTIVITY_TEXT.get(action) or action.replace(".", " ").replace("_", " ").capitalize()
    target = log.get("target_label")
    return f"{text} '{target}'" if target else text


def results_of(data):
    if isinstance(data, dict):
        return data.get("results", [])
    return data or []


class Dashboard(QFrame):
    def __init__(self, api_client=None):
        super().__init__()
        self.setObjectName("dashboard")
        self.api_client = api_client or APIClient()
        self._workers = set()

        self.initUi()
        self.setStylesheet()

        self._refresh_timer = QTimer(self)
        self._refresh_timer.setInterval(AUTO_REFRESH_MS)
        self._refresh_timer.timeout.connect(self.refresh)

    def _make_card(self, object_name):
        card = QFrame()
        card.setObjectName(object_name)
        card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        card.setMinimumHeight(CARD_MIN_HEIGHT)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(10)
        return card, layout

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
        pixmap = QPixmap("resources/admin.svg")
        icon.setPixmap(pixmap.scaled(49, 49, Qt.KeepAspectRatio, Qt.SmoothTransformation))

        text_col = QVBoxLayout()
        text_col.setSpacing(2)
        header = QLabel("Dashboard")
        header.setObjectName("header")
        label = QLabel("Overview of the system.")
        label.setObjectName("label")
        text_col.addWidget(header)
        text_col.addWidget(label)

        header_row.addWidget(icon)
        header_row.addLayout(text_col)
        header_row.addStretch()
        header_widget.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        content.addWidget(header_widget)

        self.banner_chamas = Banner4(
            "resources/total_chamas.svg", "0", "Total Chamas", "0 Active")
        self.banner_employees = Banner4(
            "resources/employee.svg", "0", "Employees", "0 Active")
        self.banner_members = Banner4(
            "resources/total_members.svg", "0", "Total Members", "Across all chamas")
        self.banner_portfolio = Banner4(
            "resources/portfolio.svg", "0", "Portfolio", "Expected per cycle")

        self._banners = [
            self.banner_chamas, self.banner_employees,
            self.banner_members, self.banner_portfolio,
        ]
        for banner in self._banners:
            banner.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Maximum)

        self.banner_grid = QGridLayout()
        self.banner_grid.setSpacing(12)
        self._banner_cols = 0
        self._reflow_banners(4)
        content.addLayout(self.banner_grid)

        self.card = GrowthCard("Chama Growth")
        self.card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.card.setMinimumHeight(CARD_MIN_HEIGHT)

        recent_activity, ra_layout = self._make_card("recent_activity")
        recent_header = QLabel("Recent Employee Activity")
        recent_header.setObjectName("header_1")

        activity_scroll = QScrollArea()
        activity_scroll.setObjectName("activity_scroll")
        activity_scroll.setWidgetResizable(True)
        activity_scroll.setFrameShape(QFrame.NoFrame)
        activity_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        activity_holder = QWidget()
        activity_holder.setObjectName("activity_holder")
        self.recent_activities_layout = QVBoxLayout(activity_holder)
        self.recent_activities_layout.setContentsMargins(0, 0, 0, 0)
        self.recent_activities_layout.setSpacing(0)
        self.recent_activities_layout.addStretch()
        activity_scroll.setWidget(activity_holder)

        ra_layout.addWidget(recent_header)
        ra_layout.addWidget(activity_scroll, 1)

        self.row_top = QBoxLayout(QBoxLayout.LeftToRight)
        self.row_top.setSpacing(16)
        self.row_top.addWidget(self.card)
        self.row_top.addWidget(recent_activity)

        recent_chamas, rc_layout = self._make_card("recent_chamas")
        recent_chama = QLabel("Recent Chamas")
        recent_chama.setObjectName("header_1")

        self.recent_chamas_table = CustomTable([
            {"header": "Chama Name", "type": "text", "key": "name"},
            {"header": "Facilitator", "type": "text", "key": "facilitator", "center": True},
            {"header": "Members", "type": "text", "key": "members", "center": True},
            {"header": "Status", "key": "status",
             "factory": lambda value, row: StatusBadge(value)},
        ], frameless=True)
        self.recent_chamas_table.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.recent_chamas_table.setMinimumHeight(300)    # room for five rows

        rc_layout.addWidget(recent_chama)
        rc_layout.addWidget(self.recent_chamas_table, 1)

        self.card_chart = DonutChartCard(
            title="Chama Onboarding",
            center_caption="Total Chamas",
            data=[(name, 0, colour) for name, colour in CATEGORIES],
        )
        self.card_chart.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.card_chart.setMinimumHeight(CARD_MIN_HEIGHT)

        self.row_bottom = QBoxLayout(QBoxLayout.LeftToRight)
        self.row_bottom.setSpacing(16)
        self.row_bottom.addWidget(recent_chamas)
        self.row_bottom.addWidget(self.card_chart)

        self._set_stacked(self.row_top, False)
        self._set_stacked(self.row_bottom, False)

        scroll = QScrollArea()
        scroll.setObjectName("dashboard_scroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        scroll_content = QWidget()
        scroll_content.setObjectName("scroll_content")
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setSpacing(16)
        scroll_layout.addLayout(self.row_top, 1)
        scroll_layout.addLayout(self.row_bottom, 1)
        scroll.setWidget(scroll_content)

        content.addWidget(scroll, 1)

    # ---------- data ----------

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(0, self.refresh)
        self._refresh_timer.start()

    def hideEvent(self, event):
        super().hideEvent(event)
        self._refresh_timer.stop()

    def refresh(self):
        if self._workers:
            return
        worker = ApiWorker(self._fetch)
        worker.success.connect(self.on_loaded)
        worker.error.connect(lambda msg: print(f"[DEBUG] Dashboard: {msg}"))
        worker.finished.connect(lambda w=worker: self._workers.discard(w))
        self._workers.add(worker)
        worker.start()

    def _fetch(self):
        """Runs in the worker thread. A part the user may not see comes back as None."""
        def attempt(fn, *args, **kwargs):
            try:
                return fn(*args, **kwargs)
            except Exception as e:
                print(f"[DEBUG] Dashboard request failed: {e}")
                return None

        api = self.api_client
        return {
            "chamas": attempt(api.list_chamas, page=None),
            "chama_stats": attempt(api.chama_stats),
            "employee_stats": attempt(api.request, "GET", "/api/employees/stats/"),
            "employees": attempt(api.request, "GET", "/api/employees/",
                                 params={"page_size": 100}),
            "logs": attempt(api.list_audit_logs, page=1, page_size=RECENT_ACTIVITIES),
        }

    def on_loaded(self, data):
        stats = data["chama_stats"]
        if stats:
            self.banner_chamas.setHeader(stats.get("total", 0))
            self.banner_chamas.setSubHeader2(f"{stats.get('active', 0)} Active")
            self.banner_members.setHeader(stats.get("members") or 0)

        staff = data["employee_stats"]
        if staff:
            self.banner_employees.setHeader(staff.get("total", 0))
            self.banner_employees.setSubHeader2(f"{staff.get('active', 0)} Active")

        if data["chamas"] is not None:
            self.load_chamas(results_of(data["chamas"]))

        if data["logs"] is not None:
            self.load_activities(results_of(data["logs"]),
                                 results_of(data["employees"]))

    def load_chamas(self, chamas):
        open_chamas = [c for c in chamas if c.get("status") != "closed"]

        total = sum((c.get("contribution") or 0) * (c.get("member_count") or 0)
                    for c in open_chamas)
        self.banner_portfolio.setHeader(f"KSh {total:,}")

        counts = {name: 0 for name, _ in CATEGORIES}
        for chama in open_chamas:
            counts[stage_of(chama)] += 1
        self.load_onboarding([(name, counts[name], colour) for name, colour in CATEGORIES])

        newest = sorted(chamas, key=lambda c: c.get("created_at") or "", reverse=True)
        rows = []
        for c in newest[:RECENT_CHAMAS]:
            assigned = c.get("assigned_to") or []
            rows.append({
                "name": c.get("chama_name", ""),
                "facilitator": assigned[0]["name"] if assigned else "Unassigned",
                "members": c.get("member_count", 0),
                "status": "Closed" if c.get("status") == "closed" else STAGES[stage_of(c)][2],
            })
        self.recent_chamas_table.populate(rows)

        # new chamas per month, this year
        year = datetime.now().year
        monthly = [0] * 12
        for c in chamas:
            created = parse_time(c.get("created_at"))
            if created and created.astimezone().year == year:
                monthly[created.astimezone().month - 1] += 1
        labels = [datetime(year, m, 1).strftime("%b") for m in range(1, 13)]
        self.load_growth(labels, monthly)

    def load_activities(self, logs, employees):
        names = {
            e.get("email"): f"{e.get('first_name', '')} {e.get('last_name', '')}".strip()
            for e in employees
        }
        self.clear_activities()
        for log in logs:
            email = log.get("actor_email")
            self.add_activity(names.get(email) or email or "System",
                              activity_text(log), time_ago(log.get("created_at")))

    def load_growth(self, labels, values):
        self.card.set_data(labels, values)

    def load_onboarding(self, data):
        self.card_chart.set_data(data)

    def add_activity(self, name, activity, time_text, avatar_path=None):
        kwargs = {"avatar_path": avatar_path} if avatar_path else {}
        row = EmployeeActivity(name, activity, time_text, **kwargs)
        self.recent_activities_layout.insertWidget(
            self.recent_activities_layout.count() - 1, row)

    def clear_activities(self):
        while self.recent_activities_layout.count() > 1:
            item = self.recent_activities_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    # ---------- layout ----------

    def _reflow_banners(self, columns):
        if columns == self._banner_cols:
            return
        self._banner_cols = columns

        while self.banner_grid.count():
            self.banner_grid.takeAt(0)
        for c in range(4):
            self.banner_grid.setColumnStretch(c, 0)

        for i, banner in enumerate(self._banners):
            self.banner_grid.addWidget(banner, i // columns, i % columns)
        for c in range(columns):
            self.banner_grid.setColumnStretch(c, 1)

    @staticmethod
    def _set_stacked(row, stacked):
        direction = QBoxLayout.TopToBottom if stacked else QBoxLayout.LeftToRight
        if row.direction() != direction:
            row.setDirection(direction)
        row.setStretch(0, 1 if stacked else 3)
        row.setStretch(1, 1 if stacked else 2)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        width = event.size().width()
        self._reflow_banners(4 if width >= BANNERS_2COL_BELOW else 2)
        stacked = width < STACK_ROWS_BELOW
        self._set_stacked(self.row_top, stacked)
        self._set_stacked(self.row_bottom, stacked)

    def setStylesheet(self):
        self.setStyleSheet(f"""
            QWidget#container_widget{{
                border: 1px solid {COLOR_BORDER};
                background-color: #FFFFFF;
                border-radius: 10px;
            }}
            QWidget#scroll_content{{
                background-color: #FFFFFF;
            }}
            QWidget#activity_holder{{
                background-color: #FFFFFF;
            }}
            QScrollArea#dashboard_scroll, QScrollArea#activity_scroll{{
                border: none;
            }}
            QFrame#recent_activity, QFrame#recent_chamas{{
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
            QLabel#header_1{{
                font-family: {FONT_FAMILY};
                color:{COLOR_TEXT_PRIMARY};
                font-size: 16px;
                font-weight: 600;
                background: transparent;
                border: none;
            }}
            QLabel#label{{
                font-family: {FONT_FAMILY};
                color:{COLOR_TEXT_MUTED};
                font-size: 14px;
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
