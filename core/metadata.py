import requests

METADATA_URL = (
    "https://piston-meta.mojang.com/v1/products/dungeons"
    "/f4c685912beb55eb2d5c9e0713fe1195164bba27/windows-x64.json"
)


def fetch_metadata() -> dict:
    """Fetch the Mojang metadata endpoint and return the first dungeons entry."""
    resp = requests.get(METADATA_URL, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    return data["dungeons"][0]
