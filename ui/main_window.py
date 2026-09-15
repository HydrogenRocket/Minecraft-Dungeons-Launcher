from pathlib import Path

from PyQt6.QtCore import QThread, QTimer, pyqtSignal
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.downloader import DownloadWorker
from core.installer import (
    DEFAULT_INSTALL_DIR,
    get_files_to_download,
    load_state,
    save_state,
    set_executable_bits,
)
from core.launcher import launch_game
from core.manifest import fetch_manifest
from core.metadata import fetch_metadata
from core.steam_shortcut import add_to_steam


class MetadataWorker(QThread):
    done = pyqtSignal(dict)
    error = pyqtSignal(str)

    def run(self) -> None:
        try:
            self.done.emit(fetch_metadata())
        except Exception as exc:
            self.error.emit(str(exc))


def _fmt_bytes(n: int) -> str:
    if n >= 1_073_741_824:
        return f"{n / 1_073_741_824:.2f} GB"
    return f"{n / 1_048_576:.1f} MB"


class MainWindow(QMainWindow):
    def __init__(self, install_dir: Path | None = None) -> None:
        super().__init__()
        self.setWindowTitle("Minecraft Dungeons Launcher")
        self.setFixedSize(440, 300)

        self._install_dir = (install_dir or DEFAULT_INSTALL_DIR).absolute()
        self._meta: dict | None = None
        self._download_worker: DownloadWorker | None = None
        self._meta_worker: MetadataWorker | None = None
        self._dl_session_bytes = 0
        self._dl_base_bytes = 0
        self._dl_game_bytes = 0

        self._build_ui()
        self._check_for_updates()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(6)

        self._title = QLabel("Minecraft Dungeons")
        self._title.setObjectName("title")
        layout.addWidget(self._title)

        self._version_label = QLabel("Checking for updates…")
        self._version_label.setObjectName("subtitle")
        layout.addWidget(self._version_label)

        self._install_dir_label = QLabel(f"Install folder:\n{self._install_dir}")
        self._install_dir_label.setObjectName("install_dir")
        layout.addWidget(self._install_dir_label)

        self._not_downloaded_label = QLabel("Minecraft Dungeons is not downloaded.")
        self._not_downloaded_label.setObjectName("status")
        self._not_downloaded_label.setVisible(False)
        layout.addWidget(self._not_downloaded_label)

        layout.addStretch()

        self._progress_bar = QProgressBar()
        self._progress_bar.setRange(0, 100)
        self._progress_bar.setValue(0)
        self._progress_bar.setTextVisible(False)
        self._progress_bar.setVisible(False)
        layout.addWidget(self._progress_bar)

        self._progress_label = QLabel("")
        self._progress_label.setObjectName("status")
        self._progress_label.setVisible(False)
        layout.addWidget(self._progress_label)

        layout.addSpacing(12)

        btn_row = QHBoxLayout()
        btn_row.addStretch()

        self._steam_btn = QPushButton("Add to Steam")
        self._steam_btn.setVisible(False)
        self._steam_btn.clicked.connect(self._on_add_to_steam)
        btn_row.addWidget(self._steam_btn)

        btn_row.addSpacing(8)

        self._action_btn = QPushButton("Checking…")
        self._action_btn.setEnabled(False)
        self._action_btn.clicked.connect(self._on_action)
        btn_row.addWidget(self._action_btn)

        layout.addLayout(btn_row)

    # ------------------------------------------------------------------
    # State machine helpers
    # ------------------------------------------------------------------

    def _set_installed_state(self, installed: bool) -> None:
        self._not_downloaded_label.setVisible(not installed)
        self._steam_btn.setVisible(installed)

    def _set_button(self, label: str, enabled: bool = True) -> None:
        self._action_btn.setText(label)
        self._action_btn.setEnabled(enabled)

    def _show_progress(self, visible: bool) -> None:
        self._progress_bar.setVisible(visible)
        self._progress_label.setVisible(visible)

    def _update_progress(self, done: float) -> None:
        overall_done = self._dl_base_bytes + done
        overall_total = self._dl_game_bytes
        pct = int(overall_done / overall_total * 100) if overall_total else 0
        self._progress_bar.setValue(pct)
        self._progress_label.setText(
            f"{_fmt_bytes(overall_done)} / {_fmt_bytes(overall_total)}"
        )

    # ------------------------------------------------------------------
    # Startup: fetch metadata and decide button state
    # ------------------------------------------------------------------

    def _check_for_updates(self) -> None:
        self._meta_worker = MetadataWorker()
        self._meta_worker.done.connect(self._on_metadata)
        self._meta_worker.error.connect(self._on_metadata_error)
        self._meta_worker.start()

    def _on_metadata(self, meta: dict) -> None:
        self._meta = meta
        version_name = meta["version"]["name"]
        released = meta["version"]["released"][:10]
        self._version_label.setText(f"Version: {version_name}  ({released})")

        state = load_state(self._install_dir)
        if state is None:
            self._set_installed_state(False)
            self._set_button("Download")
        elif state.version != version_name:
            self._set_installed_state(True)
            self._set_button("Update")
        else:
            self._set_installed_state(True)
            self._set_button("Play")

    def _on_metadata_error(self, msg: str) -> None:
        self._version_label.setText("Could not reach Mojang servers.")
        state = load_state(self._install_dir)
        if state:
            self._version_label.setText(f"Offline  ·  Installed: {state.version}")
            self._set_installed_state(True)
            self._set_button("Play")
        else:
            self._set_installed_state(False)
            self._set_button("Download", enabled=False)
        self._show_error("Network error", msg)

    # ------------------------------------------------------------------
    # Button handler
    # ------------------------------------------------------------------

    def _on_action(self) -> None:
        label = self._action_btn.text()
        if label in ("Download", "Update"):
            self._start_install()
        elif label == "Play":
            self._launch()

    # ------------------------------------------------------------------
    # Install / update flow
    # ------------------------------------------------------------------

    def _start_install(self) -> None:
        if self._meta is None:
            return

        self._set_button("Downloading…", enabled=False)
        self._steam_btn.setVisible(False)
        self._show_progress(True)
        self._progress_bar.setValue(0)
        self._progress_label.setText("Fetching file manifest…")

        try:
            manifest_url = self._meta["manifest"]["url"]
            entries = fetch_manifest(manifest_url)
            to_download = get_files_to_download(entries, self._install_dir)
        except Exception as exc:
            self._show_error("Manifest error", str(exc))
            self._set_button("Download")
            self._show_progress(False)
            return

        if not to_download:
            save_state(self._install_dir, self._meta["version"]["name"])
            self._show_progress(False)
            self._set_installed_state(True)
            self._set_button("Play")
            return

        session_bytes = sum(e.size for e in to_download)
        game_bytes = sum(e.size for e in entries)
        self._dl_session_bytes = session_bytes
        self._dl_base_bytes = game_bytes - session_bytes
        self._dl_game_bytes = game_bytes
        self._progress_label.setText(
            f"{_fmt_bytes(self._dl_base_bytes)} / {_fmt_bytes(game_bytes)}"
        )

        self._download_worker = DownloadWorker(to_download, self._install_dir)
        self._download_worker.progress.connect(lambda done, _: self._update_progress(done))
        self._download_worker.finished.connect(self._on_download_finished)
        self._download_worker.error.connect(self._on_download_error)
        self._download_worker.start()

    def _on_download_finished(self) -> None:
        if self._meta is None:
            return
        manifest_url = self._meta["manifest"]["url"]
        try:
            entries = fetch_manifest(manifest_url)
            set_executable_bits(entries, self._install_dir)
        except Exception:
            pass
        save_state(self._install_dir, self._meta["version"]["name"])
        self._show_progress(False)
        self._progress_label.setText("")
        self._set_installed_state(True)
        self._set_button("Play")

    def _on_download_error(self, msg: str) -> None:
        self._show_progress(False)
        self._set_button("Download")
        self._show_error("Download failed", msg)

    # ------------------------------------------------------------------
    # Launch
    # ------------------------------------------------------------------

    def _launch(self) -> None:
        self._set_button("Launching…", enabled=False)
        try:
            screen = self.screen()
            size = (screen.size().width(), screen.size().height()) if screen else None
            launch_game(self._install_dir, screen_size=size)
        except Exception as exc:
            self._show_error("Launch failed", str(exc))
            self._set_button("Play")
            return
        QTimer.singleShot(3000, lambda: self._set_button("Play"))

    # ------------------------------------------------------------------
    # Add to Steam
    # ------------------------------------------------------------------

    def _on_add_to_steam(self) -> None:
        try:
            add_to_steam(self._install_dir)
        except Exception as exc:
            self._show_error("Steam error", str(exc))
            return
        QMessageBox.information(
            self,
            "Added to Steam",
            "Minecraft Dungeons has been added to your Steam library!\n"
            "\n"
            "Important (Game wont launch otherwise):\n"
            "\n"
            "To Allow it to Launch:\n"
            "1. Restart Steam.\n"
            "2. Find Minecraft Dungeons in your library.\n"
            "3. Right-click → Properties → Compatibility.\n"
            "4. Tick \"Force the use of a specific Steam Play\n"
            "   compatibility tool\" and select \"Proton Experimental\".",
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def closeEvent(self, event) -> None:
        for worker in (self._meta_worker, self._download_worker):
            if worker and worker.isRunning():
                worker.terminate()
                worker.wait(3000)
        event.accept()

    def _show_error(self, title: str, message: str) -> None:
        QMessageBox.critical(self, title, message)
