import argparse
import sys
from pathlib import Path

from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication

from ui.main_window import DEFAULT_INSTALL_DIR, MainWindow

_ICON = Path(__file__).parent / "dungeonslauncher.png"

args = argparse.ArgumentParser(description='A simple Linux launcher for downloading, running, and adding Minecraft Dungeons to steam.')
args.add_argument('--install-dir', default=None, help=f'Folder to install Minecraft Dungeons. Default: {DEFAULT_INSTALL_DIR}')


def main(install_dir: str | None = None) -> None:
    app = QApplication(sys.argv)
    app.setApplicationName("Dungeons Launcher")
    if _ICON.exists():
        app.setWindowIcon(QIcon(str(_ICON)))
    install_dir = Path(install_dir).absolute() if install_dir else None
    window = MainWindow(install_dir)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    args = args.parse_args()
    main(args.install_dir)
