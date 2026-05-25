#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────
#  Recon Toolkit — Kali Linux installer
#  Tested on: Kali 2023+
#  Run as: sudo bash install_kali.sh
# ─────────────────────────────────────────────────────────
set -e

GREEN='\033[0;32m'; YELLOW='\033[1;33m'; RED='\033[0;31m'; NC='\033[0m'
info()  { echo -e "${GREEN}[+]${NC} $1"; }
warn()  { echo -e "${YELLOW}[!]${NC} $1"; }

echo ""
echo "╔══════════════════════════════════════╗"
echo "║   Recon Toolkit — Kali Linux Setup   ║"
echo "╚══════════════════════════════════════╝"
echo ""

# APT tools (most are pre-installed on Kali)
info "Updating apt and installing tools..."
apt-get update -qq
apt-get install -y --no-install-recommends \
    ffuf feroxbuster gobuster whatweb wafw00f \
    golang-go python3 python3-pip \
    dnsutils git curl ruby ruby-dev build-essential \
    2>/dev/null || warn "Some apt tools may have failed — continuing"

# Go environment
export GOPATH="$HOME/go"
export PATH="$PATH:$GOPATH/bin:/usr/local/go/bin"

# Install latest Go if system go is too old
GO_VERSION=$(go version 2>/dev/null | grep -oP '\d+\.\d+' | head -1 || echo "0")
if awk "BEGIN{exit !($GO_VERSION < 1.21)}"; then
    info "Installing Go 1.22..."
    curl -sL https://go.dev/dl/go1.22.4.linux-amd64.tar.gz -o /tmp/go.tar.gz
    tar -C /usr/local -xzf /tmp/go.tar.gz
    export PATH="$PATH:/usr/local/go/bin"
    echo 'export PATH="$PATH:/usr/local/go/bin"' >> /etc/profile.d/go.sh
fi
info "Go $(go version | awk '{print $3}') OK"

# Go tools
info "Installing Go-based tools..."
go install github.com/lc/gau/v2/cmd/gau@latest       2>/dev/null || warn "gau install failed"
go install github.com/tomnomnom/waybackurls@latest     2>/dev/null || warn "waybackurls install failed"
go install github.com/projectdiscovery/katana/cmd/katana@latest 2>/dev/null || warn "katana install failed"
go install github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest 2>/dev/null || warn "subfinder install failed"
go install github.com/projectdiscovery/httpx/cmd/httpx@latest 2>/dev/null || warn "httpx install failed"

# Symlink go bins to /usr/local/bin for all users
for bin in gau waybackurls katana subfinder httpx; do
    [ -f "$GOPATH/bin/$bin" ] && ln -sf "$GOPATH/bin/$bin" /usr/local/bin/$bin 2>/dev/null || true
done

# Python tools
info "Installing Python packages..."
pip3 install wafw00f colorama requests dnspython shodan \
    --break-system-packages 2>/dev/null || \
    pip3 install wafw00f colorama requests dnspython shodan || true

# cloud_enum
if [ ! -d "/opt/cloud_enum" ]; then
    info "Installing cloud_enum..."
    git clone https://github.com/initstring/cloud_enum.git /opt/cloud_enum
    pip3 install --break-system-packages -r /opt/cloud_enum/requirements.txt 2>/dev/null || \
        pip3 install -r /opt/cloud_enum/requirements.txt || true
fi

# Shell config
RC_FILE="/etc/profile.d/recon-toolkit.sh"
echo "export GOPATH=\"\$HOME/go\"" > "$RC_FILE"
echo "export PATH=\"\$PATH:\$GOPATH/bin:/usr/local/go/bin\"" >> "$RC_FILE"

echo ""
info "Installation complete!"
info "Run: python3 tools/recon.py --tools-check"
info "Then: python3 tools/recon.py -t scanme.nmap.org"
echo ""
