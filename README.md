# Recon Toolkit

A portable, cross-platform reconnaissance framework wrapping:
**ffuf · feroxbuster · gobuster · WhatWeb · wafw00f · gau · waybackurls · katana · cloud_enum · Shodan · subfinder**

All results are saved per-target and a consolidated Markdown report is auto-generated.

---

## Quick Start

### Option A — Docker (recommended, works on all OSes)

```bash
# 1. Install Docker Desktop: https://www.docker.com/products/docker-desktop/
# 2. Build the image (one-time, ~5 min)
docker compose build

# 3. Run a scan
docker compose run --rm recon -t scanme.nmap.org testphp.vulnweb.com

# Results appear in ./reports/
```

### Option B — Native (faster, no Docker needed)

| OS | Command |
|----|---------|
| **macOS** | `bash setup/install_mac.sh` |
| **Kali Linux** | `sudo bash setup/install_kali.sh` |
| **Windows** | `.\setup\install_windows.ps1` (as Admin) |
| **Windows (recommended)** | Install WSL2 + Kali, then use Kali script |

Then run:
```bash
# Mac / Kali / WSL
./run.sh -t scanme.nmap.org testphp.vulnweb.com

# Windows PowerShell
.\run.ps1 -t scanme.nmap.org testphp.vulnweb.com
```

---

## Usage

```
python3 tools/recon.py [options]

Required:
  -t TARGET [TARGET ...]   One or more target domains

Optional:
  -w WORDLIST              Custom wordlist (default: wordlists/common.txt)
  -o OUTPUT                Output directory (default: reports/)
  --skip-active            Passive recon only (gau/waybackurls/subfinder/cloud_enum)
  --skip-passive           Active recon only (ffuf/gobuster/feroxbuster/katana/wafw00f)
  --tools-check            Show which tools are installed, then exit
```

### Examples

```bash
# Scan one target
./run.sh -t scanme.nmap.org

# Scan multiple targets
./run.sh -t scanme.nmap.org testphp.vulnweb.com

# Passive only (no active fuzzing)
./run.sh -t target.com --skip-active

# Custom wordlist
./run.sh -t target.com -w /path/to/big-wordlist.txt

# Check installed tools
./run.sh --tools-check

# With Shodan API key
SHODAN_API_KEY=your_key_here ./run.sh -t target.com
```

---

## Output Structure

```
reports/
├── report_20260525_143022.md   ← Consolidated report
├── scanme_nmap_org/
│   ├── ffuf.json
│   ├── feroxbuster.txt
│   ├── gobuster.txt
│   ├── whatweb.txt
│   ├── wafw00f.txt
│   ├── gau.txt
│   ├── waybackurls.txt
│   ├── katana.txt
│   ├── subfinder.txt
│   ├── cloud_enum.txt
│   └── shodan.json / shodan.txt
└── testphp_vulnweb_com/
    └── ...
```

---

## Tool Reference

| Tool | Type | What it does |
|------|------|-------------|
| ffuf | Active | Fast web fuzzer — directory/file brute force |
| feroxbuster | Active | Recursive directory brute force |
| gobuster | Active | Directory/DNS/vhost enumeration |
| WhatWeb | Active | Web technology fingerprinting |
| wafw00f | Active | WAF (Web Application Firewall) detection |
| katana | Active | JavaScript-aware web crawler |
| gau | Passive | Historical URLs from AlienVault, Wayback, Common Crawl |
| waybackurls | Passive | URLs from Wayback Machine archive |
| subfinder | Passive | Subdomain enumeration via passive sources |
| cloud_enum | Passive | AWS S3 / Azure Blob / GCP bucket enumeration |
| Shodan | Passive | Port/service/banner data (requires free API key) |
| Google Dorks | Manual | Auto-generated dorks written to report for manual use |

---

## Shodan Setup (optional)

1. Create a free account at https://account.shodan.io/
2. Get your API key from https://account.shodan.io/
3. Set it before running:

```bash
# Mac/Linux
export SHODAN_API_KEY=your_key_here
./run.sh -t target.com

# Windows
$env:SHODAN_API_KEY="your_key_here"
.\run.ps1 -t target.com

# Docker
SHODAN_API_KEY=your_key docker compose run --rm recon -t target.com
```

---

## Windows Notes

Native Windows support exists but has limitations:
- WhatWeb has no Windows binary (use WSL2)
- wafw00f may need manual PATH fix
- **Strongly recommended:** Use WSL2 with Kali Linux

### WSL2 + Kali (best Windows experience)
```powershell
# Install WSL2 + Kali (one-time, run as Admin)
wsl --install -d kali-linux

# Inside Kali WSL:
sudo bash setup/install_kali.sh
./run.sh -t scanme.nmap.org
```

---

## Project Structure

```
recon-toolkit/
├── Dockerfile                  # Container image with all tools
├── docker-compose.yml          # Docker orchestration
├── run.sh                      # Mac/Linux launcher
├── run.ps1                     # Windows launcher
├── requirements.txt            # Python dependencies
├── tools/
│   └── recon.py               # Main orchestrator script
├── setup/
│   ├── install_mac.sh
│   ├── install_kali.sh
│   └── install_windows.ps1
├── wordlists/
│   └── common.txt             # Bundled wordlist (4750 entries)
└── reports/                   # Scan output goes here
```

---

## Sharing with Your Team

```bash
# Create the zip (excludes reports/ output)
cd /path/to/recon-toolkit/..
zip -r recon-toolkit.zip recon-toolkit/ \
    --exclude "recon-toolkit/reports/*" \
    --exclude "*/__pycache__/*" \
    --exclude "*/.git/*"
```

Team members extract and run the appropriate setup script for their OS. Docker is the easiest route — one `docker compose build` and it works identically on Mac, Windows, and Kali.

---

## Authorization Reminder

Only run this toolkit against:
- Systems you own
- Explicitly authorized pentest targets
- Public training/CTF targets (scanme.nmap.org, testphp.vulnweb.com, HackTheBox, TryHackMe, etc.)

Unauthorized scanning is illegal.
