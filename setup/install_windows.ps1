# ─────────────────────────────────────────────────────────
#  Recon Toolkit — Windows Installer (PowerShell)
#  Tested on: Windows 10/11 with PowerShell 5.1+
#  Run as Administrator:
#    Right-click PowerShell → Run as Administrator
#    Set-ExecutionPolicy RemoteSigned -Scope CurrentUser
#    .\setup\install_windows.ps1
#
#  NOTE: Strongly recommended to use WSL2 + Kali on Windows
#        for the best compatibility. See README.md.
# ─────────────────────────────────────────────────────────

$ErrorActionPreference = "Continue"

function Write-Info  { Write-Host "[+] $args" -ForegroundColor Green }
function Write-Warn  { Write-Host "[!] $args" -ForegroundColor Yellow }
function Write-Err   { Write-Host "[-] $args" -ForegroundColor Red }

Write-Host ""
Write-Host "╔══════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║   Recon Toolkit — Windows Setup          ║" -ForegroundColor Cyan
Write-Host "╚══════════════════════════════════════════╝" -ForegroundColor Cyan
Write-Host ""

Write-Warn "RECOMMENDED: Use WSL2 (Windows Subsystem for Linux) with Kali for best results."
Write-Warn "Install WSL2: wsl --install -d kali-linux  (then run install_kali.sh inside it)"
Write-Host ""

# ── Check Winget ──
if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
    Write-Warn "winget not found. Install from Microsoft Store: App Installer"
    Write-Warn "Alternatively install Chocolatey: https://chocolatey.org/install"
}

# ── Check Chocolatey ──
$useChoco = $false
if (Get-Command choco -ErrorAction SilentlyContinue) {
    $useChoco = $true
    Write-Info "Chocolatey found"
}

# ── Go ──
if (-not (Get-Command go -ErrorAction SilentlyContinue)) {
    Write-Info "Installing Go..."
    if ($useChoco) { choco install golang -y }
    else {
        $goInstaller = "$env:TEMP\go-installer.msi"
        Invoke-WebRequest "https://go.dev/dl/go1.22.4.windows-amd64.msi" -OutFile $goInstaller
        Start-Process msiexec.exe -ArgumentList "/i $goInstaller /quiet" -Wait
    }
    $env:PATH += ";$env:USERPROFILE\go\bin;C:\Go\bin"
}
Write-Info "Go: $(go version 2>$null)"

# ── Python ──
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Info "Installing Python..."
    if ($useChoco) { choco install python -y }
    else {
        Write-Warn "Download Python from https://www.python.org/downloads/ and install manually"
    }
}
Write-Info "Python: $(python --version 2>$null)"

# ── Go-based tools ──
Write-Info "Installing Go tools..."
$env:GOPATH = "$env:USERPROFILE\go"
$env:PATH += ";$env:GOPATH\bin"

$goTools = @(
    "github.com/lc/gau/v2/cmd/gau@latest",
    "github.com/tomnomnom/waybackurls@latest",
    "github.com/projectdiscovery/katana/cmd/katana@latest",
    "github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest",
    "github.com/projectdiscovery/httpx/cmd/httpx@latest",
    "github.com/ffuf/ffuf/v2@latest",
    "github.com/OJ/gobuster/v3@latest"
)
foreach ($tool in $goTools) {
    $name = ($tool -split "/")[-1] -replace "@latest", ""
    Write-Info "  Installing $name..."
    go install $tool 2>$null
    if ($LASTEXITCODE -ne 0) { Write-Warn "  $name install failed" }
}

# ── feroxbuster (pre-built binary) ──
Write-Info "Installing feroxbuster..."
try {
    $release = Invoke-RestMethod "https://api.github.com/repos/epi052/feroxbuster/releases/latest"
    $asset = $release.assets | Where-Object { $_.name -match "windows.*x86_64.*zip" } | Select-Object -First 1
    if ($asset) {
        $zipPath = "$env:TEMP\feroxbuster.zip"
        Invoke-WebRequest $asset.browser_download_url -OutFile $zipPath
        Expand-Archive $zipPath -DestinationPath "$env:USERPROFILE\go\bin\" -Force
        Write-Info "  feroxbuster installed"
    }
} catch { Write-Warn "feroxbuster download failed — install manually from github.com/epi052/feroxbuster" }

# ── Python packages ──
Write-Info "Installing Python packages..."
python -m pip install --user wafw00f colorama requests dnspython shodan 2>$null
if ($LASTEXITCODE -ne 0) { Write-Warn "Some Python packages failed" }

# ── wafw00f path fix ──
$waf = Get-Command wafw00f -ErrorAction SilentlyContinue
if (-not $waf) {
    $wafPath = "$env:APPDATA\Python\Scripts\wafw00f.exe"
    if (Test-Path $wafPath) {
        Write-Info "wafw00f found at $wafPath"
        $env:PATH += ";$env:APPDATA\Python\Scripts"
    } else {
        Write-Warn "wafw00f not in PATH — check Python Scripts directory"
    }
}

# ── cloud_enum ──
$cloudEnumDir = "$env:TEMP\cloud_enum"
if (-not (Test-Path $cloudEnumDir)) {
    Write-Info "Setting up cloud_enum..."
    git clone https://github.com/initstring/cloud_enum.git $cloudEnumDir 2>$null
    python -m pip install --user -r "$cloudEnumDir\requirements.txt" 2>$null
}

# ── WhatWeb (WSL fallback) ──
Write-Warn "WhatWeb: No native Windows binary. Use WSL2 or skip."

# ── PATH update ──
$userPath = [Environment]::GetEnvironmentVariable("PATH", "User")
$additions = "$env:USERPROFILE\go\bin;$env:APPDATA\Python\Scripts"
if ($userPath -notlike "*$env:USERPROFILE\go\bin*") {
    [Environment]::SetEnvironmentVariable("PATH", "$userPath;$additions", "User")
    Write-Warn "PATH updated — restart PowerShell for changes to take effect"
}

Write-Host ""
Write-Info "Installation complete!"
Write-Info "Restart PowerShell, then run:"
Write-Info "  python tools\recon.py --tools-check"
Write-Info "  python tools\recon.py -t scanme.nmap.org"
Write-Host ""
Write-Warn "TIP: For best results on Windows, use WSL2 + Kali Linux:"
Write-Warn "     wsl --install -d kali-linux"
Write-Warn "     Then run setup\install_kali.sh inside it"
Write-Host ""
