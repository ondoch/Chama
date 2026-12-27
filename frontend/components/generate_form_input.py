from PyQt5.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QPushButton,
    QLabel)
from PyQt5.QtGui import QPixmap, QIcon
from PyQt5.QtCore import Qt, QSize
import random
import string


class GenerateFormInput(QFrame):
    def __init__(self, icon_path, placeholder, kind="chama"):
        super().__init__()
        if kind not in ("chama", "employee"):
            raise ValueError("kind must be 'chama' or 'employee'")
        self.icon_path = icon_path
        self.placeholder = placeholder
        self.kind = kind
        self.value = ""
        self._has_error = False
        self.initUI()
        self.setStylesheet()

    def initUI(self):
        main_layout = QHBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        frame_layout = QHBoxLayout()
        frame_layout.setContentsMargins(0, 0, 0, 0)

        icon = QLabel("Icon")
        icon.setObjectName("icon")
        if self.icon_path:
            pixmap = QPixmap(self.icon_path)
            icon.setPixmap(pixmap.scaled(24, 24, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        separator = QFrame()
        separator.setObjectName("separator")
        separator.setFixedWidth(1)
        separator.setFrameShape(QFrame.VLine)

        self.label = QLabel(self.placeholder)
        self.label.setObjectName("label")

        self.generate_btn = QPushButton()
        self.generate_btn.setObjectName("generate_btn")
        self.generate_btn.setIcon(QIcon("resources/generate.svg"))
        self.generate_btn.setIconSize(QSize(18, 18))
        self.generate_btn.setCursor(Qt.PointingHandCursor)

        # pick the generator that matches the form this input is on
        if self.kind == "employee":
            self.generate_btn.clicked.connect(self.generateEmpRegNumber)
        else:
            self.generate_btn.clicked.connect(self.generateChmRegNumber)

        frame_layout.addWidget(icon)
        frame_layout.addWidget(separator)
        frame_layout.addWidget(self.label)
        frame_layout.addStretch()
        frame_layout.addWidget(self.generate_btn)
        main_layout.addLayout(frame_layout)

        self.setLayout(main_layout)
        self.setFixedHeight(40)

    def setStylesheet(self):
        border_color = "#E53935" if self._has_error else "#D8DBDE"
        self.setStyleSheet(f"""
            QFrame{{
                border: 1px solid {border_color};
                border-radius: 5px;
            }}
            QLabel#icon{{
                border: none;
                margin: 5px;
            }}
            QFrame#separator{{
                border: none;
                background-color: #D8DBDE;
            }}
            QLabel#label{{
                border: none;
                background: transparent;
                font-size: 12px;
                font-family: Arial, sans-serif;
            }}
            QPushButton#generate_btn{{
                border: none;
                background: transparent;
                margin-right: 10px;
            }}
        """)

    def generateChmRegNumber(self):
        self._generate("CHM-")

    def generateEmpRegNumber(self):
        self._generate("EMP-")

    def _generate(self, initial):
        suffix = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        self.setValue(initial + suffix)

    def returnValue(self):
        return self.label.text()

    def isEmpty(self):
        text = self.label.text().strip()
        return text == "" or text == self.placeholder

    def setValue(self, text):
        text = "" if text is None else str(text).strip()
        if not text:
            return
        self.value = text
        self.label.setText(text)
        self.generate_btn.setEnabled(False)
        self.generate_btn.setCursor(Qt.ArrowCursor)
        self.setError(False)

    def setError(self, has_error):
        self._has_error = has_error
        self.setStylesheet()
