import hashlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from threading import Lock

import requests
from PyQt6.QtCore import QThread, pyqtSignal

from .manifest import FileEntry

_CHUNK = 8192
_WORKERS = 4


class DownloadWorker(QThread):
    progress = pyqtSignal(float, float)      # bytes_done, total_bytes
    file_completed = pyqtSignal(str, int, int)  # filename, files_done, total_files
    finished = pyqtSignal()
    error = pyqtSignal(str)

    def __init__(self, entries: list[FileEntry], install_dir: Path):
        super().__init__()
        self._entries = entries
        self._install_dir = install_dir
        self._bytes_done = 0
        self._files_done = 0
        self._total_bytes = sum(e.size for e in entries)
        self._total_files = len(entries)
        self._lock = Lock()

    def run(self) -> None:
        try:
            with ThreadPoolExecutor(max_workers=_WORKERS) as pool:
                futures = {
                    pool.submit(self._download, entry): entry
                    for entry in self._entries
                }
                for future in as_completed(futures):
                    exc = future.exception()
                    if exc:
                        self.error.emit(str(exc))
                        return
            self.finished.emit()
        except Exception as exc:
            self.error.emit(str(exc))

    def _download(self, entry: FileEntry) -> None:
        dest = self._install_dir / entry.path
        dest.parent.mkdir(parents=True, exist_ok=True)

        sha1 = hashlib.sha1()
        resp = requests.get(entry.url, stream=True, timeout=60)
        resp.raise_for_status()

        with dest.open("wb") as f:
            for chunk in resp.iter_content(chunk_size=_CHUNK):
                f.write(chunk)
                sha1.update(chunk)
                with self._lock:
                    self._bytes_done += len(chunk)
                    done_bytes = self._bytes_done
                self.progress.emit(float(done_bytes), float(self._total_bytes))

        if sha1.hexdigest() != entry.sha1:
            dest.unlink(missing_ok=True)
            raise ValueError(f"SHA1 mismatch for {entry.path}")

        with self._lock:
            self._files_done += 1
            files_done = self._files_done
        self.file_completed.emit(entry.path, files_done, self._total_files)
