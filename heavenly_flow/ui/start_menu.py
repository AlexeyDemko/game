"""Small launcher shown before the simulation world is created."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QLabel, QPushButton, QVBoxLayout


class StartMenuDialog(QDialog):
    """New game / load / exit shell for the desktop build.

    Loading is deliberately visible but disabled until the engine has real,
    versioned save serialization. The existing database stores generated world
    rows; treating that as a save would present a destructive fake Continue.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Heavenly Flow")
        self.setModal(True)
        self.setFixedSize(470, 420)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet("""
            QDialog {
                background-color: #0d1627;
                border: 1px solid #2e4161;
            }
            QLabel#title {
                color: #f1f4fa;
                font-size: 27px;
                font-weight: 700;
                letter-spacing: 2px;
            }
            QLabel#subtitle {
                color: #7e91ae;
                font-size: 12px;
            }
            QLabel#note {
                color: #667991;
                font-size: 10px;
            }
            QPushButton {
                min-height: 46px;
                border-radius: 9px;
                border: 1px solid #3d5272;
                background-color: #17253d;
                color: #dce5f2;
                font-size: 12px;
                font-weight: 600;
                padding: 0 18px;
            }
            QPushButton:hover {
                background-color: #243a5c;
                border-color: #6680a6;
            }
            QPushButton#start {
                background-color: #876528;
                border-color: #c59c49;
                color: #fff2cf;
            }
            QPushButton#start:hover { background-color: #9b7731; }
            QPushButton:disabled {
                background-color: #111b2c;
                border-color: #26354c;
                color: #53627a;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(48, 42, 48, 38)
        layout.setSpacing(12)

        title = QLabel("HEAVENLY FLOW")
        title.setObjectName("title")
        title.setAlignment(Qt.AlignCenter)
        subtitle = QLabel("天道流转  ·  a living cultivation world")
        subtitle.setObjectName("subtitle")
        subtitle.setAlignment(Qt.AlignCenter)

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(30)

        start_button = QPushButton("START NEW GAME")
        start_button.setObjectName("start")
        start_button.clicked.connect(self.accept)
        layout.addWidget(start_button)

        load_button = QPushButton("LOAD GAME")
        load_button.setEnabled(False)
        load_button.setToolTip("Save/load serialization is the next foundation milestone.")
        layout.addWidget(load_button)

        exit_button = QPushButton("EXIT")
        exit_button.clicked.connect(self.reject)
        layout.addWidget(exit_button)

        layout.addStretch(1)
        note = QLabel("Starting blessings were removed. Every first life now begins\nfrom the same weak foundation; identity is earned in the world.")
        note.setObjectName("note")
        note.setAlignment(Qt.AlignCenter)
        layout.addWidget(note)

