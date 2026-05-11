# Minecraft Dungeons Launcher

A simple Linux launcher for downloading, running, and adding Minecraft Dungeons to steam,

![Icon](dungeonslauncher.png)

## Features

- Fetches the latest version from Mojang's servers
- Downloads only changed files (SHA1 checked)
- One-click **Play** via Wine
- **Add to Steam** shortcut with instructions to enable Proton

## Requirements

- Python 3.10+
- Wine (Needs wine installed for direct launcher play)
- PyQt6, requests, vdf (installed via pip)

## Installation

**Download the latest appimage exectutable,** 

Or run the program directly:

```bash
git clone https://github.com/HydrogenRocket/Minecraft-Dungeons-Launcher
cd Minecraft-Dungeons-Launcher
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 main.py
```

## Playing via Steam

For the best experience/use on Steam Decks, use **Add to Steam** in the launcher, then:

1. Restart Steam
2. Find **Minecraft Dungeons** in your library
3. Right-click → **Properties** → **Compatibility**
4. Tick **Force the use of a specific Steam Play compatibility tool**
5. Select **Proton Experimental**
6. Launch from Steam

This may be automated in future releases.
but modifying the .vdf data for non-steam games if fiddly and it is better if you just tick it maually

## Building from source

Builds a standalone `.AppImage` that runs on any x86_64 Linux machine.

**Requirements:**
- Python 3.10+
- `wget` (pre-installed on most distros)
- Internet connection (downloads `appimagetool` on first run)

```bash
git clone https://github.com/HydrogenRocket/Minecraft-Dungeons-Launcher
cd Minecraft-Dungeons-Launcher
python3 -m venv .venv
source .venv/bin/activate
./build.sh
```

The output file `Minecraft-Dungeons-Launcher-x86_64.AppImage` will appear in the project root. `appimagetool` is cached after the first download so subsequent builds are faster.

## Game files

Downloaded to `~/.local/share/minecraft-dungeons/` by default.

## License

MIT
