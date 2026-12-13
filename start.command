#!/usr/bin/env bash
# macOS: Finder 에서 더블클릭하면 서버가 켜져요. (처음 한 번은 우클릭 → 열기)
cd "$(dirname "$0")" || exit 1
PAUSE=1 bash ./run.sh
