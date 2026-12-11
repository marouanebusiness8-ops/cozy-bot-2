#!/usr/bin/env bash
# Configure cron to run the Cozy Bot pipeline 4 times per day.

set -euo pipefail

BOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="$BOT_DIR/venv/bin/python"
RUNNER="$BOT_DIR/run_bot.py"
LOG="$BOT_DIR/bot.log"

MARKER="# cozy-bot-pipeline"

# Remove any previously installed cozy-bot entries
CURRENT="$(crontab -l 2>/dev/null | grep -v "$MARKER" || true)"

{
  if [ -n "$CURRENT" ]; then
    echo "$CURRENT"
  fi
  echo "0 8 * * * $PYTHON $RUNNER >> $LOG 2>&1 $MARKER"
  echo "0 14 * * * $PYTHON $RUNNER >> $LOG 2>&1 $MARKER"
  echo "0 20 * * * $PYTHON $RUNNER >> $LOG 2>&1 $MARKER"
  echo "0 2 * * * $PYTHON $RUNNER >> $LOG 2>&1 $MARKER"
} | crontab -

echo "Cron installed: run_bot.py scheduled at 08:00, 14:00, 20:00 and 02:00."
crontab -l | grep "$MARKER"
