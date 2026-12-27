from datetime import datetime
from PyQt5.QtWidgets import (
    QFrame,
    QLabel,
    QWidget,
    QHBoxLayout,
    QVBoxLayout,
    QPushButton,
    QDialog,
    QMessageBox,
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QPixmap

from api.api_client import ApiWorker
from components.style_constants import (
    COLOR_TEXT_PRIMARY,
    COLOR_TEXT_MUTED,
    FONT_FAMILY,
    COLOR_BORDER,
    COLOR_SIDEBAR_BG,
    COLOR_SIDEBAR_HOVER,
    COLOR_SIDEBAR_SELECT,
)
from components.search_input import SearchInput
from components.groups_table import GroupsTable
from components.pagination import Pagination
from components.banner_4 import Banner4
from modals.chama_information import ChamaInformation

DEFAULT_PAGE_SIZE = 10     # used if the table cannot measure itself
MIN_PAGE_SIZE = 5
MAX_PAGE_SIZE = 100        # must match max_page_size on CustomPagination
CHAMAS_PATH = "/api/chamas/"


def format_date(iso):
    if not iso:
        return ""
    try:
        dt = datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
        return f"{dt.strftime('%B')} {dt.day}, {dt.year}"
    except ValueError:
        return str(iso)[:10]


def clean_number(value):
    return str(value).replace("KSh", "").replace("%", "").replace(",", "").strip()


def normalize_chama(c):
    return {
        "id": c.get("id"),
        "public_id": c.get("public_id"),
        "name": c.get("chama_name", ""),
        "description": c.get("description", ""),
        "contribution": f"KSh {c.get('contribution', '0')}",
        "pool_percentage": c.get("pool_percentage", ""),
        "registration_number": c.get("registration_number", ""),
        "meeting_frequency": c.get("meeting_frequency", ""),
        "share_percentage": c.get("share_percentage", ""),
        "loan_percentage": c.get("loan_percentage", ""),
        "created_on": format_date(c.get("created_at")),
        "status": str(c.get("status", "")).title(),
        "member_count": c.get("member_count", 0),
        "officials_count": c.get("officials_count", 0),
        "pending_approvals": 0,
        "raw": c,
    }


def form_to_payload(values):
    return {
        "chama_name": values["chama_name"],
        "description": values["description"],
        "registration_number": values["registration_number"],
        "meeting_frequency": values["meeting_frequency"],
        "contribution": clean_number(values["contribution"]),
        "share_percentage": clean_number(values["share_percentage"]),
        "pool_percentage": clean_number(values["pool_percentage"]),
        "loan_percentage": clean_number(values["loan_percentage"]),
    }


def member_to_payload(values):
    personal = values.get("Personal details", {})
    residence = values.get("Residential information", {})
    employment = values.get("Employment information", {})
    kin = values.get("Next of kin information", {})

    payload = {
        "full_name": personal.get("full name"),
        "date_of_birth": personal.get("date of birth"),
        "phone": personal.get("phone number"),
        "email": personal.get("email address"),
        "gender": personal.get("gender"),
        "marital_status": personal.get("marital status"),
        "nationality": personal.get("nationality"),
        "national_id": personal.get("national ID"),
        "kra_pin": personal.get("pin"),

        "country": residence.get("country of residence"),
        "county": residence.get("county of residence"),
        "town": residence.get("town/city of residence"),
        "estate": residence.get("estate"),
        "physical_address": residence.get("physical address"),
        "postal_address": residence.get("postal address"),
        "postal_code": residence.get("postal code"),

        "employment_status": employment.get("employment status"),
        "employer_name": employment.get("employment/Business name"),
        "occupation": employment.get("occupation/job title"),
        "employer_address": employment.get("employer/business address"),
        "source_of_income": employment.get("source of income"),

        "kin_full_name": kin.get("full name"),
        "kin_relationship": kin.get("relationship"),
        "kin_phone": kin.get("phone number"),
        "kin_address": kin.get("physical address"),
    }
    return {k: v for k, v in payload.items() if v not in (None, "")}


class ChamaDashboard(QFrame):
    def __init__(self, api_client):
        super().__init__()
        self.api = api_client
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
        pixmap = QPixmap("resources/group_1.svg")
        icon.setPixmap(
            pixmap.scaled(49, 49, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        )

        header = QLabel("Groups")
        header.setObjectName("header")
        label = QLabel("View and manage all groups")
        label.setObjectName("label")

        header_layout.addWidget(header)
        header_layout.addWidget(label)
        header_widget_layout.addWidget(icon)
        header_widget_layout.addLayout(header_layout)

        self.add_chama_button = QPushButton("+ Add Chama")
        self.add_chama_button.setObjectName("add_chama_button")
        self.add_chama_button.setCursor(Qt.PointingHandCursor)
        self.add_chama_button.setFixedHeight(38)
        self.add_chama_button.clicked.connect(self.openAddChamaDialog)

        top_row_widget = QWidget()
        top_row_layout = QHBoxLayout(top_row_widget)
        top_row_layout.setContentsMargins(0, 0, 0, 0)

        top_row_layout.addWidget(header_widget, alignment=Qt.AlignLeft)
        top_row_layout.addStretch()
        top_row_layout.addWidget(
            self.add_chama_button, alignment=Qt.AlignRight | Qt.AlignVCenter
        )

        banner_layout = QHBoxLayout()
        banner_layout.setSpacing(12)

        left, top, right, bottom = banner_layout.getContentsMargins()
        banner_layout.setContentsMargins(left, 10, right, bottom)

        self.banner_total_chamas = Banner4(
            "resources/chamas.svg", "0", "Total Chamas", "0 Active"
        )
        self.banner_members = Banner4(
            "resources/people.svg", "0", "Members", "Across all"
        )
        self.banner_pending = Banner4(
            "resources/inactive_users.svg",
            "0",
            "Pending Approvals",
            "Waiting for confirmation",
        )
        self.banner_officials = Banner4(
            "resources/leader_1.svg",
            "0",
            "Chama Officials",
            "Across all chamas",
        )

        banner_layout.addWidget(self.banner_total_chamas, stretch=1)
        banner_layout.addWidget(self.banner_members, stretch=1)
        banner_layout.addWidget(self.banner_pending, stretch=1)
        banner_layout.addWidget(self.banner_officials, stretch=1)

        search_widget = QWidget()
        search_widget_layout = QHBoxLayout(search_widget)

        self.search = SearchInput("Search...")

        search_widget_layout.addWidget(self.search, alignment=Qt.AlignLeft)

        container_widget_layout.addWidget(top_row_widget)
        container_widget_layout.addLayout(banner_layout)
        container_widget_layout.addWidget(search_widget)

        self.table = GroupsTable(api_client=self.api)
        self.table.edit_requested.connect(self.editChama)
        self.table.close_requested.connect(self.closeChama)
        self.table.add_member_requested.connect(self.addMember)
        self.table.officials_saved.connect(lambda row: self.loadChamas())

        container_widget_layout.addWidget(self.table, stretch=1)

        self.footer = Pagination(page_size=self.page_size, noun="chamas")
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
        self.footer.page_changed.connect(self.go_to_page)

    def showEvent(self, event):
        super().showEvent(event)
        if not self._loaded:
            self._loaded = True
            QTimer.singleShot(0, lambda: self.apply_page_size(force=True))
        else:
            QTimer.singleShot(0, self.loadChamas)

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
        self.loadChamas()

    def reset_and_load(self):
        self.page = 1
        self.loadChamas()

    def go_to_page(self, page):
        self.page = page
        self.loadChamas()

    def runWorker(self, fn, on_success, on_error=None, *args, **kwargs):
        worker = ApiWorker(fn, *args, **kwargs)
        self._workers.add(worker)
        worker.success.connect(on_success)
        worker.error.connect(on_error or self.showError)
        worker.finished.connect(lambda w=worker: self._workers.discard(w))
        worker.start()

    def showError(self, message):
        QMessageBox.warning(self, "Error", message)

    def loadChamas(self):
        self._request_id += 1
        rid = self._request_id

        params = {"page": self.page, "page_size": self.page_size}
        search = self.search.entry.text().strip()
        if search:
            params["search"] = search

        self.runWorker(
            self._fetch,
            lambda data, rid=rid: self.onChamasLoaded(rid, data),
            lambda msg, rid=rid: self.onLoadFailed(rid, msg),
            params,
        )

    def _fetch(self, params):
        """Runs in the worker thread: one page of rows, then the banner totals."""
        data = self.api.request("GET", CHAMAS_PATH, params=params)
        try:
            stats = self.api.chama_stats()
        except Exception as e:
            print(f"[DEBUG] Chama stats failed: {e}")
            stats = None
        return data, stats

    def onChamasLoaded(self, rid, payload):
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
            self.loadChamas()
            return

        self.table.populate([normalize_chama(c) for c in results])
        self.footer.set_state(self.page, total, self.page_size)
        self.updateBanners(stats)

    def onLoadFailed(self, rid, message):
        if rid == self._request_id:
            self.showError(message)

    def openAddChamaDialog(self):
        dialog = ChamaInformation(self)
        if dialog.exec_() == QDialog.Accepted:
            self.createChama(dialog.values)

    def createChama(self, values):
        self.add_chama_button.setEnabled(False)
        self.runWorker(
            self.api.create_chama,
            self.onChamaCreated,
            self.onCreateFailed,
            form_to_payload(values),
        )

    def onChamaCreated(self, data):
        self.add_chama_button.setEnabled(True)
        self.reset_and_load()      # newest chamas are on page 1

    def onCreateFailed(self, message):
        self.add_chama_button.setEnabled(True)
        self.showError(message)

    def editChama(self, row):
        dialog = ChamaInformation(self, chama=row.get("raw") or {})
        if dialog.exec_() != QDialog.Accepted:
            return
        self.runWorker(
            self.api.update_chama,
            self.onChamaUpdated,
            None,
            row["public_id"],
            form_to_payload(dialog.values),
        )

    def onChamaUpdated(self, data):
        self.loadChamas()

    def changeStatus(self, row, new_status, reason=""):
        self.runWorker(
            self.api.set_chama_status,
            self.onChamaUpdated,
            None,
            row["public_id"],
            new_status,
            reason,
        )

    def activateChama(self, row):
        answer = QMessageBox.question(
            self, "Activate chama", f"Activate {row.get('name', 'this chama')}?"
        )
        if answer == QMessageBox.Yes:
            self.changeStatus(row, "active", "Activated from desktop app")

    def closeChama(self, row):
        self.changeStatus(row, "closed", "Closed from desktop app")

    def addMember(self, row, values):
        self.runWorker(
            self.api.create_member,
            self.onMemberAdded,
            None,
            row["public_id"],
            member_to_payload(values),
        )

    def onMemberAdded(self, data):
        name = (data or {}).get("full_name", "Member")
        QMessageBox.information(
            self, "Member added", f"{name} was added successfully."
        )
        self.loadChamas()

    def updateBanners(self, stats):
        if not stats:
            return  # keep the last good numbers
        self.banner_total_chamas.setHeader(stats.get("total", 0))
        self.banner_total_chamas.setSubHeader2(f"{stats.get('active', 0)} Active")
        self.banner_members.setHeader(stats.get("members") or 0)
        # every chama whose status is still "onboarding"
        self.banner_pending.setHeader(stats.get("onboarding", 0))
        self.banner_officials.setHeader(stats.get("officials", 0))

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
        """)
