#!/bin/sh
# One page for all labs in this folder.
#   ./page.sh        opens it in your browser
#   ./page.sh stop   stops it
set -eu
cd "$(dirname "$0")"
command -v python3 >/dev/null || { echo "The page needs Python 3. The labs work without it: type a lab's lab.sh." >&2; exit 1; }
exec python3 page/server.py "$@"
