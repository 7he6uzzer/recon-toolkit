# Quick launcher for Windows
# Usage: .\run.ps1 -t scanme.nmap.org testphp.vulnweb.com

param([Parameter(ValueFromRemainingArguments=$true)][string[]]$Args)

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$env:PATH += ";$env:USERPROFILE\go\bin;$env:APPDATA\Python\Scripts"

if (Get-Command python -ErrorAction SilentlyContinue) {
    python "$ScriptDir\tools\recon.py" @Args
} elseif (Get-Command docker -ErrorAction SilentlyContinue) {
    Write-Host "[*] Running via Docker..."
    docker compose -f "$ScriptDir\docker-compose.yml" run --rm recon @Args
} else {
    Write-Host "[-] Neither python nor Docker found. Run setup\install_windows.ps1 first."
    exit 1
}
