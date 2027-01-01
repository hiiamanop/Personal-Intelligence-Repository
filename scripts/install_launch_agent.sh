#!/bin/zsh
set -euo pipefail

LABEL="com.ahmad.pir"
REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
LOG_DIR="$HOME/Library/Logs/PIR"
DATA_DIR="$HOME/Library/Application Support/PIR"
PYTHON="$REPO_DIR/.venv/bin/python"

if [[ ! -x "$PYTHON" ]]; then
  echo "Python environment not found at $PYTHON"
  echo "Run: cd $REPO_DIR && ~/.local/bin/uv sync --dev"
  exit 1
fi

mkdir -p "$HOME/Library/LaunchAgents" "$LOG_DIR" "$DATA_DIR"
chmod 700 "$LOG_DIR" "$DATA_DIR"

cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>$LABEL</string>
    <key>ProgramArguments</key>
    <array>
        <string>$PYTHON</string>
        <string>-m</string>
        <string>server.cli</string>
        <string>serve</string>
    </array>
    <key>WorkingDirectory</key>
    <string>$REPO_DIR</string>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>ThrottleInterval</key>
    <integer>10</integer>
    <key>ProcessType</key>
    <string>Background</string>
    <key>EnvironmentVariables</key>
    <dict>
        <key>PIR_VAULT_PATH</key>
        <string>$REPO_DIR/vault</string>
        <key>PIR_DB_PATH</key>
        <string>$DATA_DIR/pir.sqlite3</string>
        <key>PIR_HOST</key>
        <string>127.0.0.1</string>
        <key>PIR_PORT</key>
        <string>8765</string>
        <key>PIR_WATCHER_ENABLED</key>
        <string>true</string>
        <key>PIR_LOG_LEVEL</key>
        <string>INFO</string>
        <key>PIR_PROXY_ENABLED</key>
        <string>${PIR_PROXY_ENABLED:-false}</string>
        <key>PIR_PROXY_OPENAI_BASE_URL</key>
        <string>${PIR_PROXY_OPENAI_BASE_URL:-https://api.openai.com}</string>
    </dict>
    <key>StandardOutPath</key>
    <string>$LOG_DIR/pir.out.log</string>
    <key>StandardErrorPath</key>
    <string>$LOG_DIR/pir.err.log</string>
</dict>
</plist>
EOF

plutil -lint "$PLIST"
launchctl bootout "gui/$UID" "$PLIST" 2>/dev/null || true
launchctl bootstrap "gui/$UID" "$PLIST"
launchctl kickstart -k "gui/$UID/$LABEL"

echo "Installed $LABEL"
echo "Health: http://127.0.0.1:8765/health"
echo "Logs: $LOG_DIR"
