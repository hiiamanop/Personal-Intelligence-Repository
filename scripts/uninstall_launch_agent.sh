#!/bin/zsh
set -euo pipefail

LABEL="com.ahmad.pir"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"

launchctl bootout "gui/$UID" "$PLIST" 2>/dev/null || true
rm -f "$PLIST"

echo "Removed $LABEL"
echo "Logs and data are kept in ~/Library/Logs/PIR and ~/Library/Application Support/PIR"
