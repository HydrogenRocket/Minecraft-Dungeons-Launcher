import shutil
import subprocess
from pathlib import Path

_STEAM_CANDIDATES = [
    Path.home() / ".steam" / "root",
    Path.home() / ".steam" / "steam",
    Path.home() / ".local" / "share" / "Steam",
    Path.home() / "snap" / "steam" / "common" / ".steam" / "root",
    Path.home() / "snap" / "steam" / "common" / ".steam" / "steam",
    Path.home() / "snap" / "steam" / "common" / ".local" / "share" / "Steam",
    Path.home() / ".var" / "app" / "com.valvesoftware.Steam" / ".steam" / "root",
    Path.home() / ".var" / "app" / "com.valvesoftware.Steam" / ".local" / "share" / "Steam",
]


def find_steam_root() -> Path | None:
    for path in _STEAM_CANDIDATES:
        resolved = path.resolve() if path.is_symlink() else path
        if resolved.is_dir():
            return resolved
    return None


def find_wine() -> Path | None:
    result = shutil.which("wine")
    return Path(result) if result else None


def steam_is_running() -> bool:
    return subprocess.run(["pgrep", "-x", "steam"], capture_output=True).returncode == 0


def launch_game(install_dir: Path, screen_size: tuple[int, int] | None = None) -> None:
    wine = find_wine()
    if wine is None:
        raise RuntimeError(
            "Wine is not installed.\n\n"
            "Install it with:\n"
            "  sudo apt install wine"
        )

    exe = install_dir / "Dungeons.exe"
    game_args = [str(exe), "--no-sandbox"]
    if screen_size:
        w, h = screen_size
        cmd = [str(wine), "explorer", f"/desktop=Dungeons,{w}x{h}"] + game_args
    else:
        cmd = [str(wine)] + game_args
    subprocess.Popen(cmd, cwd=str(install_dir))
