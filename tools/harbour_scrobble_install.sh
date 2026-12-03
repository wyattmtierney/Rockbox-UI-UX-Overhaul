#!/bin/sh
# Install (or remove with --uninstall) a launchd agent that uploads the iPod's
# Last.fm log whenever a volume mounts. macOS only.
set -eu

LABEL="com.wyattmtierney.harbour-scrobbler"
APPDIR="$HOME/Library/Application Support/Harbour Scrobbler"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
LOGFILE="$HOME/Library/Logs/harbour-scrobbler.log"
PYTHON="${PYTHON:-/usr/bin/python3}"

if [ "$(uname -s)" != "Darwin" ]; then
    echo "This installer is for macOS." >&2
    exit 1
fi

launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true

if [ "${1:-}" = "--uninstall" ]; then
    rm -f "$PLIST"
    rm -rf "$APPDIR"
    echo "Removed the Harbour scrobbler agent."
    exit 0
fi

mkdir -p "$APPDIR" "$HOME/Library/LaunchAgents" "$HOME/Library/Logs"
cp "$(dirname "$0")/harbour_scrobble_upload.py" "$APPDIR/"

cat > "$PLIST" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key><string>$LABEL</string>
    <key>ProgramArguments</key>
    <array>
        <string>$PYTHON</string>
        <string>$APPDIR/harbour_scrobble_upload.py</string>
        <string>--auto</string>
    </array>
    <key>StartOnMount</key><true/>
    <key>StandardOutPath</key><string>$LOGFILE</string>
    <key>StandardErrorPath</key><string>$LOGFILE</string>
</dict>
</plist>
PLIST

launchctl bootstrap "gui/$(id -u)" "$PLIST"
echo "Installed. Plugging in the iPod now uploads its plays to Last.fm."

if [ ! -f "$HOME/.config/harbour-scrobbler.json" ]; then
    echo "One-time sign-in:"
    "$PYTHON" -c "import importlib.util as u,sys; s=u.spec_from_file_location('h', sys.argv[1]); m=u.module_from_spec(s); s.loader.exec_module(m); m.load_config()" "$APPDIR/harbour_scrobble_upload.py"
fi
