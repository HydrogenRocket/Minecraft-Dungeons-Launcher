from dataclasses import dataclass

import requests


@dataclass
class FileEntry:
    path: str
    url: str
    sha1: str
    size: int
    executable: bool


def fetch_manifest(url: str) -> list[FileEntry]:
    """Fetch and parse a manifest JSON, returning downloadable file entries."""
    resp = requests.get(url, timeout=30)
    resp.raise_for_status()
    files = resp.json()["files"]

    entries: list[FileEntry] = []
    for path, info in files.items():
        if info.get("type") == "directory":
            continue
        downloads = info.get("downloads", {})
        raw = downloads.get("raw")
        if not raw:
            continue
        entries.append(FileEntry(
            path=path,
            url=raw["url"],
            sha1=raw["sha1"],
            size=raw["size"],
            executable=info.get("executable", False),
        ))
    return entries
