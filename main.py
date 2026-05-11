import sys
from pathlib import Path

from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication

from ui.main_window import MainWindow

_ICON = Path(__file__).parent / "dungeonslauncher.png"


def main() -> None:
    app = QApplication(sys.argv)
    app.setApplicationName("Dungeons Launcher")
    if _ICON.exists():
        app.setWindowIcon(QIcon(str(_ICON)))

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
