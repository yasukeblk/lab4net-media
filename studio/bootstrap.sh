#!/usr/bin/env bash
set -euo pipefail
# One-command VM bootstrap for Lab4Net Video Studio v3
if ! command -v ffmpeg >/dev/null 2>&1; then
  sudo apt-get update -qq
  sudo apt-get install -y -qq ffmpeg
fi
ffmpeg -version | head -n 1
python3 -c "import playwright; print('Playwright OK')"
node -v
echo "Lab4Net Studio v3 VM bootstrap complete."
