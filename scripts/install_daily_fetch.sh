#!/bin/zsh
# Installs a macOS launchd job that runs `brain fetch` every day at 08:00 (free APIs only, no LLM).
# Undo: launchctl unload ~/Library/LaunchAgents/com.researchbrain.fetch.plist && rm that file
set -e
REPO="$(cd "$(dirname "$0")/.." && pwd)"
PLIST="$HOME/Library/LaunchAgents/com.researchbrain.fetch.plist"
cat > "$PLIST" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.researchbrain.fetch</string>
  <key>ProgramArguments</key><array><string>$REPO/fpair-env/bin/brain</string><string>fetch</string></array>
  <key>WorkingDirectory</key><string>$REPO</string>
  <key>StartCalendarInterval</key><dict><key>Hour</key><integer>8</integer><key>Minute</key><integer>0</integer></dict>
  <key>StandardOutPath</key><string>$REPO/sources/raw/fetch.log</string>
  <key>StandardErrorPath</key><string>$REPO/sources/raw/fetch.log</string>
</dict></plist>
PL
launchctl unload "$PLIST" 2>/dev/null || true
launchctl load "$PLIST"
echo "Daily fetch installed (08:00). Log: $REPO/sources/raw/fetch.log"
