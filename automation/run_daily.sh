#!/usr/bin/env bash
# Lancement quotidien du scraper. À installer dans un cron / launchd.
#
# Crontab exemple :
#   0 7 * * 1-5 /chemin/absolu/job-search-cdi/automation/run_daily.sh
#
# Sortie standard et erreur → automation/logs/YYYY-MM-DD.log

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
LOG_DIR="$SCRIPT_DIR/logs"
LOG_FILE="$LOG_DIR/$(date +%Y-%m-%d).log"

mkdir -p "$LOG_DIR"

cd "$REPO_DIR"

{
  echo "=== $(date +'%Y-%m-%d %H:%M:%S') ==="

  if [[ ! -d "$REPO_DIR/.venv" ]]; then
    echo "ERREUR: .venv/ absent. Lance d'abord :"
    echo "  python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt"
    exit 1
  fi

  # shellcheck disable=SC1091
  source "$REPO_DIR/.venv/bin/activate"

  # Charge .env si présent
  if [[ -f "$REPO_DIR/.env" ]]; then
    set -a
    # shellcheck disable=SC1091
    source "$REPO_DIR/.env"
    set +a
  fi

  python -m scraper.cli run

  echo "=== fin $(date +'%Y-%m-%d %H:%M:%S') ==="
} >> "$LOG_FILE" 2>&1
