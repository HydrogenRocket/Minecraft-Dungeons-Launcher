import hashlib
import json
import os
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from .manifest import FileEntry

STATE_FILE = ".launcher_state.json"
DEFAULT_INSTALL_DIR = Path.home() / ".local" / "share" / "minecraft-dungeons"


@dataclass
class InstallState:
    version: str
    install_dir: str
    installed_at: str


def load_state(install_dir: Path) -> InstallState | None:
    state_path = install_dir / STATE_FILE
    if not state_path.exists():
        return None
    try:
        data = json.loads(state_path.read_text())
        return InstallState(**data)
    except Exception:
        return None


def save_state(install_dir: Path, version: str) -> None:
    install_dir.mkdir(parents=True, exist_ok=True)
    state = InstallState(
        version=version,
        install_dir=str(install_dir),
        installed_at=datetime.now(timezone.utc).isoformat(),
    )
    state_path = install_dir / STATE_FILE
    state_path.write_text(json.dumps(asdict(state), indent=2))


def _sha1(path: Path) -> str:
    h = hashlib.sha1()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def get_files_to_download(entries: list[FileEntry], install_dir: Path) -> list[FileEntry]:
    """Return entries whose local file is missing or has a SHA1 mismatch."""
    missing = []
    for entry in entries:
        local = install_dir / entry.path
        if local.exists() and _sha1(local) == entry.sha1:
            continue
        missing.append(entry)
    return missing


def set_executable_bits(entries: list[FileEntry], install_dir: Path) -> None:
    for entry in entries:
        if entry.executable:
            local = install_dir / entry.path
            if local.exists():
                os.chmod(local, 0o755)
