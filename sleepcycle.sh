#!/usr/bin/env bash
# Launcher that works from any cwd (e.g. `ssh pc -t ~/Develop/sleepcycle/sleepcycle.sh`).
cd "$(dirname "$(readlink -f "$0")")" && exec python3 -m sleepcycle "$@"
