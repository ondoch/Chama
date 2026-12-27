from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QPixmap
from PyQt5.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from api.api_client import APIClient, ApiWorker

from components.banner_4 import Banner4
from components.form_dropdown import FormDropdown
from components.members_table import MembersTable
from components.pagination import Pagination
from components.search_input import SearchInput
from components.style_constants import (
    COLOR_BORDER,
    COLOR_SIDEBAR_BG,
    COLOR_SIDEBAR_HOVER,
    COLOR_SIDEBAR_SELECT,
    COLOR_TEXT_MUTED,
    COLOR_TEXT_PRIMARY,
    FONT_FAMILY,
)
from modals.employee_information import EmployeeInformation

DEFAULT_PAGE_SIZE = 10     # used if the table cannot measure itself
MIN_PAGE_SIZE = 5
MAX_PAGE_SIZE = 100        # must match max_page_size on EmployeePagination
EMPLOYEES_PATH = "/api/employees/"
STATS_PATH = "/api/employees/stats/"


class EmployeeDashboard(QFrame):

    def __init__(self, api_client=None):
        super().__init__()
        self.api_client = api_client or APIClient()
        self.page = 1
        self.page_size = DEFAULT_PAGE_SIZE
        self._loaded = False
        self._request_id = 0
        self._workers = set()

        self.initUI()
        self.setStylesheet()
        self.connect_signals()

    def initUI(self):
        main_layout = QVBoxLayout(self)

        container_widget = QWidget()
        container_widget.setObjectName("container_widget")
        container_widget_layout = QVBoxLayout(container_widget)

        header_widget = QWidget()
        header_widget_layout = QHBoxLayout(header_widget)
        header_widget_layout.setContentsMargins(20, 0, 0, 0)

        header_layout = QVBoxLayout()
        header_layout.setContentsMargins(10, 0, 0, 0)
        header_widget_layout.setSpacing(0)

        icon = QLabel()
        icon.setFixedSize(50, 50)
        pixmap = QPixmap("resources/employees.svg")
        icon.setPixmap(
            pixmap.scaled(49, 49, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        )

        header = QLabel("Employees")
        header.setObjectName("header")
        label = QLabel("Manage Employees, Roles and Responsibilities")
        label.setObjectName("label")

        header_layout.addWidget(header)
        header_layout.addWidget(label)
        header_widget_layout.addWidget(icon)
        header_widget_layout.addLayout(header_layout)

        self.add_employee_button = QPushButton("+ Add Employee")
        self.add_employee_button.setObjectName("add_chama_button")
        self.add_employee_button.setCursor(Qt.PointingHandCursor)
        self.add_employee_button.setFixedHeight(38)
        self.add_employee_button.clicked.connect(self.openAddEmployee)

        self.clear_btn = QPushButton("Clear Filters")
        self.clear_btn.setObjectName("clear_filters_button")
        self.clear_btn.setCursor(Qt.PointingHandCursor)
        self.clear_btn.setFixedHeight(38)

        top_row_widget = QWidget()
        top_row_layout = QHBoxLayout(top_row_widget)
        top_row_layout.setContentsMargins(0, 0, 0, 0)

        top_row_layout.addWidget(header_widget, alignment=Qt.AlignLeft)
        top_row_layout.addStretch()
        top_row_layout.addWidget(
            self.add_employee_button,
            alignment=Qt.AlignRight | Qt.AlignVCenter,
        )

        banner_layout = QHBoxLayout()
        banner_layout.setSpacing(12)

        left, top, right, bottom = banner_layout.getContentsMargins()
        banner_layout.setContentsMargins(left, 10, right, bottom)

        self.banner_total = Banner4(
            "resources/employees_1.svg", "0", "Employees"
        )
        self.banner_active = Banner4(
            "resources/active_users.svg", "0", "Active employees"
        )
        self.banner_inactive = Banner4(
            "resources/inactive_users.svg", "0", "Inactive employees"
        )
        self.banner_managed_chamas = Banner4(
            "resources/manage.svg", "0", "Managed chamas"
        )

        banner_layout.addWidget(self.banner_total, stretch=1)
        banner_layout.addWidget(self.banner_active, stretch=1)
        banner_layout.addWidget(self.banner_inactive, stretch=1)
        banner_layout.addWidget(self.banner_managed_chamas, stretch=1)

        search_widget = QWidget()
        search_widget_layout = QHBoxLayout(search_widget)

        self.search = SearchInput("Search...")
        self.status_dropdown = FormDropdown(
            "All",
            ["Active", "Inactive"],
            height=40,
            icon_path="resources/down_arrow.svg",
        )

        search_widget_layout.addWidget(self.search, alignment=Qt.AlignLeft)
        search_widget_layout.addStretch()
        search_widget_layout.addWidget(
            self.status_dropdown, alignment=Qt.AlignRight
        )
        search_widget_layout.addWidget(self.clear_btn, alignment=Qt.AlignRight)

        container_widget_layout.addWidget(top_row_widget)
        container_widget_layout.addLayout(banner_layout)
        container_widget_layout.addWidget(search_widget)

        self.table = MembersTable(on_view=self.openViewEmployee)
        container_widget_layout.addWidget(self.table, stretch=1)

        self.footer = Pagination(page_size=self.page_size, noun="employees")
        container_widget_layout.addWidget(self.footer)

        main_layout.addWidget(container_widget)

    def connect_signals(self):
        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(400)
        self._search_timer.timeout.connect(self.reset_and_load)

        self._resize_timer = QTimer(self)
        self._resize_timer.setSingleShot(True)
        self._resize_timer.setInterval(250)
        self._resize_timer.timeout.connect(self.apply_page_size)

        self.search.textChanged.connect(lambda _text: self._search_timer.start())
        # the dropdown is either a combo box itself or wraps one
        self.status_combo = getattr(self.status_dropdown, "combo", self.status_dropdown)
        self.status_combo.currentTextChanged.connect(lambda _text: self.reset_and_load())
        self.clear_btn.clicked.connect(self.clearFilters)
        self.footer.page_changed.connect(self.go_to_page)

    def showEvent(self, event):
        super().showEvent(event)
        if not self._loaded:
            self._loaded = True
            QTimer.singleShot(0, lambda: self.apply_page_size(force=True))
        else:
            QTimer.singleShot(0, self.loadEmployeesFromBackend)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._loaded:
            self._resize_timer.start()

    def apply_page_size(self, force=False):
        fit = DEFAULT_PAGE_SIZE
        if hasattr(self.table, "rows_that_fit"):
            fit = max(MIN_PAGE_SIZE, min(MAX_PAGE_SIZE, self.table.rows_that_fit()))
        if fit == self.page_size and not force:
            return

        first_index = (self.page - 1) * self.page_size
        self.page_size = fit
        self.page = first_index // fit + 1
        self.loadEmployeesFromBackend()

    def reset_and_load(self):
        self.page = 1
        self.loadEmployeesFromBackend()

    def go_to_page(self, page):
        self.page = page
        self.loadEmployeesFromBackend()

    def clearFilters(self):
        # block signals so clearing causes only one reload
        widgets = (self.search.entry, self.status_combo)
        for widget in widgets:
            widget.blockSignals(True)

        self.search.entry.clear()
        self.status_combo.setCurrentIndex(self.status_combo.findText("All"))

        for widget in widgets:
            widget.blockSignals(False)

        self._search_timer.stop()
        self.reset_and_load()

    def loadEmployeesFromBackend(self):
        self._request_id += 1
        rid = self._request_id

        params = {"page": self.page, "page_size": self.page_size}
        search = self.search.entry.text().strip()
        if search:
            params["search"] = search
        status = self.status_combo.currentText()
        if status in ("Active", "Inactive"):
            params["status"] = status.lower()

        worker = ApiWorker(self._fetch, params)
        worker.success.connect(lambda data, rid=rid: self.on_loaded(rid, data))
        worker.error.connect(lambda msg, rid=rid: self.on_error(rid, msg))
        worker.finished.connect(lambda w=worker: self._workers.discard(w))
        self._workers.add(worker)
        worker.start()

    def _fetch(self, params):
        """Runs in the worker thread: one page of rows, then the banner totals."""
        data = self.api_client.request("GET", EMPLOYEES_PATH, params=params)
        try:
            stats = self.api_client.request("GET", STATS_PATH)
        except Exception as e:
            print(f"[DEBUG] Employee stats failed: {e}")
            stats = None
        return data, stats

    def on_loaded(self, rid, payload):
        if rid != self._request_id:
            return

        data, stats = payload
        if isinstance(data, dict):
            results = data.get("results", [])
            total = data.get("count", len(results))
        else:
            results = data or []
            total = len(results)

        # the last row of the last page may be gone
        if not results and total and self.page > 1:
            self.page = max(1, -(-total // self.page_size))
            self.loadEmployeesFromBackend()
            return

        self.table.populate([self._to_row(e) for e in results])
        self.footer.set_state(self.page, total, self.page_size)
        self.updateBanners(stats)

    def on_error(self, rid, message):
        if rid != self._request_id:
            return
        QMessageBox.warning(self, "Could not load employees", message)

    @staticmethod
    def _to_row(emp):
        first = emp.get("first_name", "")
        last = emp.get("last_name", "")
        roles = emp.get("roles") or []
        return {
            "id": emp.get("id"),
            "name": f"{first} {last}".strip() or emp.get("email", "Unknown"),
            "first_name": first,
            "last_name": last,
            "email": emp.get("email", ""),
            "phone": emp.get("phone_number", ""),
            "role": ", ".join(r.replace("_", " ").title() for r in roles)
                    or emp.get("job_title") or "Employee",
            "chamas_managed": emp.get("chamas_managed_count", 0),
            "status": "Active" if emp.get("status") else "Inactive",
            "raw_data": emp,
        }

    def openAddEmployee(self):
        dialog = EmployeeInformation(self.api_client, parent=self)
        dialog.exec()
        self.loadEmployeesFromBackend()

    def openViewEmployee(self, row):
        employee_id = row.get("id")
        if employee_id is None:
            self._showEmployee(row.get("raw_data") or row)
            return

        worker = ApiWorker(self.api_client.get_employee, employee_id)
        self._workers.add(worker)
        worker.success.connect(self._showEmployee)
        worker.error.connect(lambda msg, r=row: self._viewFallback(r, msg))
        worker.finished.connect(lambda w=worker: self._workers.discard(w))
        worker.start()

    def _viewFallback(self, row, message):
        print(f"[WARN] Could not load employee detail: {message}")
        self._showEmployee(row.get("raw_data") or row)

    def _showEmployee(self, data):
        if not isinstance(data, dict):
            return
        dialog = EmployeeInformation(
            self.api_client, employee=data, parent=self
        )
        dialog.exec()
        self.loadEmployeesFromBackend()

    def updateBanners(self, stats):
        if not stats:
            return  # keep the last good numbers
        self.banner_total.setHeader(stats.get("total", 0))
        self.banner_active.setHeader(stats.get("active", 0))
        self.banner_inactive.setHeader(stats.get("inactive", 0))
        self.banner_managed_chamas.setHeader(stats.get("managed_chamas", 0))

    def setStylesheet(self):
        self.setStyleSheet(f"""
            QWidget#container_widget{{
                border: 1px solid {COLOR_BORDER};
                background-color: #FFFFFF;
                border-radius: 10px;
            }}
            QLabel#header{{
                font-family: {FONT_FAMILY};
                color:{COLOR_TEXT_PRIMARY};
                font-size: 20px;
                font-weight: 600;
            }}
            QLabel#label{{
                font-family: {FONT_FAMILY};
                color:{COLOR_TEXT_MUTED};
                font-size: 16px;
            }}
            QPushButton#add_chama_button{{
                font-family: {FONT_FAMILY};
                background-color: {COLOR_SIDEBAR_BG};
                color: #FFFFFF;
                font-size: 14px;
                font-weight: 600;
                border: none;
                border-radius: 6px;
                padding: 0 16px;
            }}
            QPushButton#add_chama_button:hover{{
                background: {COLOR_SIDEBAR_HOVER};
            }}
            QPushButton#add_chama_button:pressed{{
                background: {COLOR_SIDEBAR_SELECT};
            }}
            QPushButton#clear_filters_button{{
                font-family: {FONT_FAMILY};
                background-color: {COLOR_SIDEBAR_BG};
                color: #FFFFFF;
                font-size: 14px;
                font-weight: 600;
                border: none;
                border-radius: 6px;
                padding: 0 16px;
            }}
            QPushButton#clear_filters_button:hover{{
                background: {COLOR_SIDEBAR_HOVER};
            }}
            QPushButton#clear_filters_button:pressed{{
                background: {COLOR_SIDEBAR_SELECT};
            }}
        """)
