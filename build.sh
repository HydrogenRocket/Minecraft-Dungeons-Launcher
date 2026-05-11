#!/bin/bash
set -e

APPNAME="minecraft-dungeons-launcher"
OUTNAME="Minecraft-Dungeons-Launcher-x86_64.AppImage"

echo "==> Installing build dependencies..."
pip install -q -r requirements.txt pyinstaller

echo "==> Building with PyInstaller..."
pyinstaller --onedir \
    --name "$APPNAME" \
    --collect-all PyQt6 \
    --hidden-import vdf \
    --noconfirm \
    main.py

echo "==> Assembling AppDir..."
rm -rf AppDir
mkdir -p AppDir/usr/bin
mv "dist/$APPNAME" AppDir/usr/bin/
cp dungeonslauncher.png AppDir/dungeonslauncher.png

cat > AppDir/AppRun << 'EOF'
#!/bin/bash
HERE="$(dirname "$(readlink -f "$0")")"
exec "$HERE/usr/bin/minecraft-dungeons-launcher/minecraft-dungeons-launcher" "$@"
EOF
chmod +x AppDir/AppRun

cat > AppDir/minecraft-dungeons-launcher.desktop << 'EOF'
[Desktop Entry]
Name=Minecraft Dungeons Launcher
Exec=minecraft-dungeons-launcher
Icon=dungeonslauncher
Type=Application
Categories=Game;
EOF

echo "==> Fetching appimagetool..."
if [ ! -f appimagetool ]; then
    wget -q -O appimagetool \
        https://github.com/AppImage/AppImageKit/releases/download/continuous/appimagetool-x86_64.AppImage
    chmod +x appimagetool
fi

echo "==> Building AppImage..."
APPIMAGE_EXTRACT_AND_RUN=1 ./appimagetool AppDir "$OUTNAME"

echo ""
echo "Done: $OUTNAME"
