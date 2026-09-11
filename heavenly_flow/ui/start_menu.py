"""Small launcher shown before the simulation world is created."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QDialog, QLabel, QPushButton, QVBoxLayout


class StartMenuDialog(QDialog):
    """New game / load / exit shell for the desktop build.

    Only validated M6 aggregate saves are shown. Legacy generated-world rows are
    deliberately ignored and can never enable Continue.
    """

    def __init__(self, save_slots=None, parent=None):
        super().__init__(parent)
        self.save_slots = [row for row in (save_slots or []) if row.get("valid")]
        self.selected_action = "new"
        self.selected_slot = ""
        self.setWindowTitle("Heavenly Flow")
        self.setModal(True)
        self.setFixedSize(470, 594)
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
        start_button.clicked.connect(self._new_game)
        layout.addWidget(start_button)

        companion_button = QPushButton("ТИХАЯ КУЛЬТИВАЦИЯ")
        companion_button.setObjectName("companion")
        companion_button.setToolTip("Открыть малое фоновое окно с медленной автокультивацией.")
        companion_button.clicked.connect(self._companion)
        layout.addWidget(companion_button)

        ascension_button = QPushButton("ПУТЬ ВОЗНЕСЕНИЯ")
        ascension_button.setObjectName("ascension")
        ascension_button.setToolTip("Открыть сянься-инкременталку с одной активной полосой и перерождениями.")
        ascension_button.clicked.connect(self._ascension)
        layout.addWidget(ascension_button)

        prototype_button = QPushButton("MECULTIVATE · В РАЗРАБОТКЕ")
        prototype_button.setObjectName("mecultivate")
        prototype_button.setToolTip("Текущая играбельная сборка: свободная карта, время и поиск своего Пути.")
        prototype_button.clicked.connect(self._mecultivate)
        layout.addWidget(prototype_button)

        autosave = next((row for row in self.save_slots if row.get("slotId") == "autosave"), None)
        continue_button = QPushButton("CONTINUE")
        continue_button.setEnabled(autosave is not None)
        continue_button.clicked.connect(lambda: self._load_slot("autosave"))
        continue_button.setToolTip("Continue from the latest validated autosave.")
        layout.addWidget(continue_button)

        self.slot_box = QComboBox()
        for row in self.save_slots:
            self.slot_box.addItem(
                f"{row.get('slotId')}  ·  day {row.get('day', 0)}  ·  {row.get('realm', '')}",
                row.get("slotId"),
            )
        self.slot_box.setVisible(bool(self.save_slots))
        layout.addWidget(self.slot_box)

        load_button = QPushButton("LOAD SELECTED")
        load_button.setEnabled(bool(self.save_slots))
        load_button.clicked.connect(self._load_selected)
        load_button.setToolTip("Load the selected validated save generation.")
        layout.addWidget(load_button)

        exit_button = QPushButton("EXIT")
        exit_button.clicked.connect(self.reject)
        layout.addWidget(exit_button)

        layout.addStretch(1)
        note = QLabel("Starting blessings were removed. Every first life now begins\nfrom the same weak foundation; identity is earned in the world.")
        note.setObjectName("note")
        note.setAlignment(Qt.AlignCenter)
        layout.addWidget(note)

    def _new_game(self) -> None:
        self.selected_action = "new"
        self.selected_slot = ""
        self.accept()

    def _companion(self) -> None:
        self.selected_action = "companion"
        self.selected_slot = ""
        self.accept()

    def _ascension(self) -> None:
        self.selected_action = "ascension"
        self.selected_slot = ""
        self.accept()

    def _mecultivate(self) -> None:
        self.selected_action = "mecultivate"
        self.selected_slot = ""
        self.accept()

    def _load_slot(self, slot_id: str) -> None:
        self.selected_action = "load"
        self.selected_slot = slot_id
        self.accept()

    def _load_selected(self) -> None:
        slot_id = self.slot_box.currentData()
        if slot_id:
            self._load_slot(str(slot_id))
