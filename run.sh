#!/usr/bin/env bash
# Quick launcher — Mac/Linux native or Docker fallback
# Usage: ./run.sh -t scanme.nmap.org testphp.vulnweb.com [options]

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Prefer native python3 if tools are available
if command -v python3 &>/dev/null && python3 -c "import colorama" &>/dev/null 2>&1; then
    export GOPATH="$HOME/go"
    export PATH="$PATH:$GOPATH/bin:/usr/local/go/bin"
    python3 "$SCRIPT_DIR/tools/recon.py" "$@"
elif command -v docker &>/dev/null; then
    echo "[*] Running via Docker..."
    docker compose -f "$SCRIPT_DIR/docker-compose.yml" run --rm recon "$@"
else
    echo "[-] Neither python3 (with deps) nor Docker found."
    echo "    Run setup/install_mac.sh or setup/install_kali.sh first."
    exit 1
fi
