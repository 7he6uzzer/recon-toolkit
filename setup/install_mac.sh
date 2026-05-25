#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────
#  Recon Toolkit — macOS installer
#  Tested on: macOS 13+ (Apple Silicon & Intel)
#  Requirements: Homebrew, Go 1.21+
# ─────────────────────────────────────────────────────────
set -e

GREEN='\033[0;32m'; YELLOW='\033[1;33m'; RED='\033[0;31m'; NC='\033[0m'
info()  { echo -e "${GREEN}[+]${NC} $1"; }
warn()  { echo -e "${YELLOW}[!]${NC} $1"; }
err()   { echo -e "${RED}[-]${NC} $1"; exit 1; }

echo ""
echo "╔══════════════════════════════════════╗"
echo "║   Recon Toolkit — macOS Setup        ║"
echo "╚══════════════════════════════════════╝"
echo ""

# Homebrew
if ! command -v brew &>/dev/null; then
    warn "Homebrew not found. Installing..."
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
fi
info "Homebrew OK"

# Go
if ! command -v go &>/dev/null; then
    info "Installing Go via Homebrew..."
    brew install go
fi
export GOPATH="$HOME/go"
export PATH="$PATH:$GOPATH/bin"
info "Go $(go version | awk '{print $3}') OK"

# Brew tools
info "Installing brew packages..."
brew install ffuf feroxbuster gobuster 2>/dev/null || warn "Some brew tools may already be installed"

# Python tools
info "Installing Python tools..."
pip3 install --user wafw00f colorama requests dnspython shodan 2>/dev/null || \
    pip install --user wafw00f colorama requests dnspython shodan 2>/dev/null || true

# Go tools
info "Installing Go-based tools..."
go install github.com/lc/gau/v2/cmd/gau@latest
go install github.com/tomnomnom/waybackurls@latest
go install github.com/projectdiscovery/katana/cmd/katana@latest
go install github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest
go install github.com/projectdiscovery/httpx/cmd/httpx@latest

# WhatWeb (Ruby)
if command -v ruby &>/dev/null; then
    info "Setting up WhatWeb..."
    if [ ! -d "/tmp/WhatWeb" ]; then
        git clone https://github.com/urbanadventurer/WhatWeb.git /tmp/WhatWeb
    fi
    cd /tmp/WhatWeb && bundle install 2>/dev/null || gem install bundler && bundle install || true
    sudo ln -sf /tmp/WhatWeb/whatweb /usr/local/bin/whatweb 2>/dev/null || true
else
    warn "Ruby not found — WhatWeb skipped (install with: brew install ruby)"
fi

# cloud_enum
if [ ! -d "/tmp/cloud_enum" ]; then
    info "Setting up cloud_enum..."
    git clone https://github.com/initstring/cloud_enum.git /tmp/cloud_enum
    pip3 install --user -r /tmp/cloud_enum/requirements.txt 2>/dev/null || true
fi

# Add Go bin to shell config
SHELL_RC="$HOME/.zshrc"
[ -n "$BASH_VERSION" ] && SHELL_RC="$HOME/.bashrc"
if ! grep -q "GOPATH" "$SHELL_RC" 2>/dev/null; then
    echo 'export GOPATH="$HOME/go"' >> "$SHELL_RC"
    echo 'export PATH="$PATH:$GOPATH/bin"' >> "$SHELL_RC"
    warn "Added GOPATH to $SHELL_RC — restart your terminal or run: source $SHELL_RC"
fi

echo ""
info "Installation complete!"
info "Run: python3 tools/recon.py --tools-check"
info "Then: python3 tools/recon.py -t scanme.nmap.org"
echo ""
