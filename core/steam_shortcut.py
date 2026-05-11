from pathlib import Path

import vdf

from .launcher import find_steam_root

_APP_NAME = "Minecraft Dungeons"


def _steam_users(steam_root: Path) -> list[Path]:
    userdata = steam_root / "userdata"
    if not userdata.is_dir():
        return []
    return sorted(
        (d for d in userdata.iterdir() if d.is_dir() and d.name.isdigit()),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )


def _add_shortcut(user_dir: Path, exe: str, install_dir: Path) -> None:
    shortcuts_path = user_dir / "config" / "shortcuts.vdf"
    quoted_exe = f'"{exe}"'

    if shortcuts_path.exists():
        data = vdf.binary_loads(shortcuts_path.read_bytes())
    else:
        shortcuts_path.parent.mkdir(parents=True, exist_ok=True)
        data = {"shortcuts": {}}

    shortcuts = data.setdefault("shortcuts", {})

    for entry in shortcuts.values():
        if isinstance(entry, dict) and entry.get("Exe") == quoted_exe:
            return  # already present

    idx = str(len(shortcuts))
    shortcuts[idx] = {
        "AppName": _APP_NAME,
        "Exe": quoted_exe,
        "StartDir": f'"{install_dir}"',
        "icon": "",
        "ShortcutPath": "",
        "LaunchOptions": "--no-sandbox",
        "IsHidden": 0,
        "AllowDesktopConfig": 1,
        "AllowOverlay": 1,
        "OpenVR": 0,
        "Devkit": 0,
        "DevkitGameID": "",
        "LastPlayTime": 0,
        "tags": {},
    }
    shortcuts_path.write_bytes(vdf.binary_dumps(data))


def add_to_steam(install_dir: Path) -> None:
    steam_root = find_steam_root()
    if steam_root is None:
        raise RuntimeError("Steam installation not found.")

    users = _steam_users(steam_root)
    if not users:
        raise RuntimeError("No Steam user accounts found in userdata/.")

    exe = str(install_dir / "Dungeons.exe")
    for user_dir in users:
        _add_shortcut(user_dir, exe, install_dir)
