#!/usr/bin/env bash
set -euo pipefail
# One-command VM bootstrap for Lab4Net Video Studio v3 (Phases 1-3)
STUDIO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if ! command -v ffmpeg >/dev/null 2>&1; then
  sudo apt-get update -qq
  sudo apt-get install -y -qq ffmpeg
fi

if [ ! -d "$STUDIO_DIR/remotion/node_modules/remotion" ]; then
  (cd "$STUDIO_DIR/remotion" && npm install --no-audit --no-fund)
fi

ffmpeg -version | head -n 1
python3 -c "import playwright; print('Playwright OK')"
node -v
echo "Lab4Net Studio v3 bootstrap complete."
