from PyQt5.QtWidgets import (
    QFrame,
    QLabel,
    QWidget,
    QHBoxLayout,
    QVBoxLayout,
    QGridLayout,
    QSizePolicy)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap
from components.style_constants import (
    FONT_FAMILY, COLOR_TEXT_MUTED, COLOR_ACCENT_BLUE, COLOR_ACCENT_BLUE_BG,
    COLOR_ACCENT_GREEN, COLOR_ACCENT_GREEN_BG, COLOR_ACCENT_GREEN_BORDER, add_shadow
)

EMPTY = "-"

# red versions of the green "active" colours
COLOR_ACCENT_RED = "#C62828"
COLOR_ACCENT_RED_BG = "#FDECEC"
COLOR_ACCENT_RED_BORDER = "#F5C2C2"


class EmployeeSummary(QFrame):
    def __init__(self, employee=None):
        super().__init__()
        self.initUI()
        self.setStylesheet()
        add_shadow(self, blur=24, y_offset=6)
        self.set_employee(employee or {})

    def initUI(self):
        self.setObjectName("summary_card")
        main_layout = QVBoxLayout()
        main_layout.setAlignment(Qt.AlignTop)
        main_layout.setContentsMargins(20, 16, 20, 16)
        main_layout.setSpacing(16)

        header_layout = QHBoxLayout()
        header_layout.setSpacing(12)
        header_layout.setAlignment(Qt.AlignVCenter)

        body_layout = QGridLayout()
        body_layout.setHorizontalSpacing(16)
        body_layout.setVerticalSpacing(10)
        body_layout.setColumnStretch(1, 1)

        icon = QLabel()
        icon.setAlignment(Qt.AlignCenter)
        icon.setFixedSize(48, 48)
        icon.setObjectName("icon")
        pixmap = QPixmap("resources/user_1.svg")
        icon.setPixmap(pixmap.scaled(30, 30, Qt.KeepAspectRatio, Qt.SmoothTransformation))

        sub_header = QVBoxLayout()
        sub_header.setAlignment(Qt.AlignLeft)
        sub_header.setSpacing(4)

        widget = QWidget()
        widget.setObjectName("container")
        widget.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        widget_layout = QHBoxLayout(widget)
        widget_layout.setContentsMargins(10, 3, 10, 3)

        self.name_value = QLabel()
        self.name_value.setObjectName("name")
        self.number_value = QLabel()
        self.number_value.setObjectName("employee_number")

        widget_layout.addWidget(self.number_value)
        sub_header.addWidget(self.name_value)
        sub_header.addWidget(widget)

        header_layout.addWidget(icon)
        header_layout.addLayout(sub_header)
        header_layout.addStretch()

        job_title_label = QLabel("Job Title:")
        self.job_title_value = QLabel()
        email_label = QLabel("Email:")
        self.email_value = QLabel()

        self.status_widget = QWidget()
        self.status_widget.setObjectName("status_container")
        self.status_widget.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        status_layout = QHBoxLayout(self.status_widget)
        status_layout.setContentsMargins(10, 3, 10, 3)

        status_label = QLabel("Status:")
        self.status_value = QLabel()
        self.status_value.setObjectName("status_label")
        status_layout.addWidget(self.status_value)

        for lbl in (job_title_label, self.job_title_value, email_label,
                    self.email_value, status_label):
            lbl.setObjectName("meta_label")

        body_layout.addWidget(job_title_label, 0, 0)
        body_layout.addWidget(self.job_title_value, 0, 1)
        body_layout.addWidget(email_label, 1, 0)
        body_layout.addWidget(self.email_value, 1, 1)
        body_layout.addWidget(status_label, 2, 0)
        body_layout.addWidget(self.status_widget, 2, 1, alignment=Qt.AlignLeft)

        main_layout.addLayout(header_layout)
        main_layout.addLayout(body_layout)
        self.setFixedWidth(300)
        self.setLayout(main_layout)

    def set_employee(self, employee):
        """Show the given employee. Takes an API record or a table row."""
        first = employee.get("first_name") or ""
        last = employee.get("last_name") or ""
        name = f"{first} {last}".strip() or employee.get("name") or EMPTY

        self.name_value.setText(name)
        self.number_value.setText(employee.get("employee_ID") or EMPTY)
        self.job_title_value.setText(employee.get("job_title") or EMPTY)
        email = employee.get("email") or EMPTY
        self.email_value.setText(email)
        self.email_value.setToolTip(email)

        status = employee.get("status")
        if isinstance(status, str):
            active = status.strip().lower() == "active"
        else:
            active = bool(status)
        known = status is not None
        self.status_value.setText(("Active" if active else "Inactive") if known else EMPTY)

        inactive = known and not active
        self.status_widget.setObjectName(
            "status_container_inactive" if inactive else "status_container")
        self.status_value.setObjectName(
            "status_label_inactive" if inactive else "status_label")

        # Qt only restyles a renamed widget after a re-polish
        for widget in (self.status_widget, self.status_value):
            widget.style().unpolish(widget)
            widget.style().polish(widget)
        self.status_value.adjustSize()

    def setStylesheet(self):
        self.setStyleSheet(f"""
            QFrame#summary_card {{
                background-color: white;
                border-radius: 12px;
                border: 1px solid #EEF1F4;
            }}
            QWidget#container {{
                background-color: {COLOR_ACCENT_BLUE_BG};
                border-radius: 6px;
            }}
            QWidget#status_container {{
                background-color: {COLOR_ACCENT_GREEN_BG};
                border-radius: 6px;
                border: 1px solid {COLOR_ACCENT_GREEN_BORDER};
            }}
            QLabel#status_label {{
                background: transparent;
                font-family: "{FONT_FAMILY}";
                font-size: 12px;
                font-weight: 600;
                color: {COLOR_ACCENT_GREEN};
            }}
            QWidget#status_container_inactive {{
                background-color: {COLOR_ACCENT_RED_BG};
                border-radius: 6px;
                border: 1px solid {COLOR_ACCENT_RED_BORDER};
            }}
            QLabel#status_label_inactive {{
                background: transparent;
                font-family: "{FONT_FAMILY}";
                font-size: 12px;
                font-weight: 600;
                color: {COLOR_ACCENT_RED};
            }}
            QLabel#name {{
                color: #1F2937;
                font-weight: 700;
                font-size: 16px;
                font-family: "{FONT_FAMILY}";
                background-color: transparent;
            }}
            QLabel#employee_number {{
                color: {COLOR_ACCENT_BLUE};
                font-weight: 700;
                font-size: 12px;
                background-color: transparent;
            }}
            QLabel#icon {{
                background-color: {COLOR_ACCENT_BLUE_BG};
                border-radius: 24px;
            }}
            QLabel#meta_label {{
                font-family: "{FONT_FAMILY}";
                font-size: 13px;
                color: {COLOR_TEXT_MUTED};
                background-color: transparent;
            }}
        """)
