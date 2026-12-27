from PyQt5.QtWidgets import QApplication, QFrame, QPushButton, QVBoxLayout
from PyQt5.QtCore import Qt, QPoint
from PyQt5.QtGui import QCursor


class ContextMenu(QFrame):
    MENU_WIDTH = 180

    def __init__(self, parent=None, row_data=None):
        super().__init__(parent, Qt.Popup | Qt.FramelessWindowHint)
        self.row_data = row_data
        row = row_data or {}
        self.status = str(row.get("status", "")).lower()
        self.is_closed = self.status == "closed"
        self.has_members = (row.get("member_count") or 0) > 0
        self.has_officials = (row.get("officials_count") or 0) > 0
        self.initUI()

    def _divider(self):
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setFrameShadow(QFrame.Sunken)
        return line

    def initUI(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(8, 8, 8, 8)
        main_layout.setSpacing(2)

        edit = QPushButton("Edit")
        edit.clicked.connect(self._on_edit)

        add_member = QPushButton("Add member")
        add_member.clicked.connect(self._on_add_member)

        set_officials = QPushButton("Set officials")
        set_officials.clicked.connect(self._on_set_officials)

        activate = QPushButton("Activate")
        activate.clicked.connect(self._on_activate)
        self._set_activate_state(activate)

        close_group = QPushButton("Close group")
        close_group.clicked.connect(self._on_delete)

        if self.is_closed:
            for btn in (edit, add_member, set_officials, activate, close_group):
                btn.setEnabled(False)

        main_layout.addWidget(edit)
        main_layout.addWidget(self._divider())
        main_layout.addWidget(add_member)
        main_layout.addWidget(set_officials)
        main_layout.addWidget(activate)
        main_layout.addWidget(self._divider())
        main_layout.addWidget(close_group)

        self.setStyleSheet("""
            QFrame {
                background-color: white;
                border: 1px solid #E5E7EB;
                border-radius: 8px;
            }

            QPushButton {
                background-color: transparent;
                border: none;
                border-radius: 6px;
                padding: 10px 14px;
                text-align: left;
                font-size: 14px;
                color: #374151;
            }

            QPushButton:hover {
                background-color: #F3F4F6;
                color: #111827;
            }

            QPushButton:pressed {
                background-color: #E5E7EB;
            }

            QPushButton:disabled {
                color: #9CA3AF;
            }

            QFrame[frameShape="4"] {
                color: #E5E7EB;
                max-height: 1px;
            }
        """)
        self.setFixedWidth(self.MENU_WIDTH)
        self.adjustSize()

    def _set_activate_state(self, button):
        """Enabled for a suspended chama, or an onboarding one that is set up."""
        reason = ""
        if self.status == "active":
            reason = "This chama is already active."
        elif self.status == "onboarding":
            if not self.has_members:
                reason = "Add members first."
            elif not self.has_officials:
                reason = "Set officials first."
        button.setEnabled(not reason)
        button.setToolTip(reason)

    def _on_edit(self):
        self.close()
        parent = self.parent()
        if parent is not None and hasattr(parent, "openEditDialog"):
            parent.openEditDialog(self.row_data)

    def _on_add_member(self):
        self.close()
        parent = self.parent()
        if parent is not None and hasattr(parent, "openAddMemberDialog"):
            parent.openAddMemberDialog(self.row_data)

    def _on_set_officials(self):
        self.close()
        parent = self.parent()
        if parent is not None and hasattr(parent, "openOfficialsDialog"):
            parent.openOfficialsDialog(self.row_data)
        else:
            print("Set officials for", self.row_data)

    def _on_activate(self):
        self.close()
        # walk up to the dashboard, which owns the API calls
        widget = self.parent()
        while widget is not None and not hasattr(widget, "activateChama"):
            widget = widget.parent()
        if widget is not None:
            widget.activateChama(self.row_data)
        else:
            print("No activateChama handler for", self.row_data)

    def _on_delete(self):
        self.close()
        parent = self.parent()
        if parent is not None and hasattr(parent, "openDeleteDialog"):
            parent.openDeleteDialog(self.row_data)

    @staticmethod
    def _screen_area(point):
        screen = QApplication.screenAt(point) or QApplication.primaryScreen()
        return screen.availableGeometry()

    @staticmethod
    def show_at_button(button, parent=None, row_data=None):
        menu = ContextMenu(parent=parent, row_data=row_data)
        width = menu.width()
        height = menu.height()

        if button is not None:
            below_right = button.mapToGlobal(button.rect().bottomRight())
            above_right = button.mapToGlobal(button.rect().topRight())
            area = ContextMenu._screen_area(below_right)

            x = below_right.x() - width + 1
            y = below_right.y()

            if y + height > area.bottom():
                y = above_right.y() - height
        else:
            cursor = QCursor.pos()
            area = ContextMenu._screen_area(cursor)
            x, y = cursor.x(), cursor.y()
            if y + height > area.bottom():
                y = cursor.y() - height

        x = max(area.left(), min(x, area.right() - width + 1))
        y = max(area.top(), min(y, area.bottom() - height + 1))

        menu.move(QPoint(x, y))
        menu.show()
        return menu
