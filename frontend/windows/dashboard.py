from PyQt5.QtWidgets import (
    QWidget,
    QHBoxLayout
)

from widgets.overall_dashboard import Dashboard


class DashboardWindow(QWidget):
    def __init__(self, api):
        super().__init__()
        self.api = api
        self.initUI()

    def initUI(self):
        layout = QHBoxLayout(self)

        widget = Dashboard(self.api)

        layout.addWidget(widget)
