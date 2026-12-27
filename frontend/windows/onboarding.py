from PyQt5.QtWidgets import QWidget, QHBoxLayout

from widgets.onboarding_dashboard import Onboarding


class OnboardingWindow(QWidget):
    def __init__(self, api):
        super().__init__()
        self.api = api
        self.initUI()

    def initUI(self):
        layout = QHBoxLayout(self)
        layout.addWidget(Onboarding(self.api))
