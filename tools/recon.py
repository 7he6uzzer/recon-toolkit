#!/usr/bin/env python3
"""
Recon Toolkit - Multi-tool reconnaissance orchestrator
Supports: ffuf, feroxbuster, gobuster, whatweb, wafw00f, gau,
          waybackurls, katana, cloud_enum, subfinder, WhatWeb
"""

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

# ── Colours ───────────────────────────────────────────────────────────────────
try:
    from colorama import Fore, Style, init as colorama_init
    colorama_init(autoreset=True)
    R = Fore.RED; G = Fore.GREEN; Y = Fore.YELLOW
    B = Fore.BLUE; C = Fore.CYAN; W = Fore.WHITE; RESET = Style.RESET_ALL
except ImportError:
    R = G = Y = B = C = W = RESET = ""

def banner():
    print(f"""{C}
╔══════════════════════════════════════════════════════╗
║          R E C O N   T O O L K I T  v1.0            ║
║   ffuf · feroxbuster · gobuster · whatweb · wafw00f  ║
║   gau · waybackurls · katana · cloud_enum · shodan   ║
╚══════════════════════════════════════════════════════╝{RESET}
""")

def info(msg):  print(f"{C}[*]{RESET} {msg}")
def ok(msg):    print(f"{G}[+]{RESET} {msg}")
def warn(msg):  print(f"{Y}[!]{RESET} {msg}")
def err(msg):   print(f"{R}[-]{RESET} {msg}", file=sys.stderr)

# ── Tool detection ─────────────────────────────────────────────────────────────
TOOL_PATHS = {
    "ffuf":         ["ffuf"],
    "feroxbuster":  ["feroxbuster"],
    "gobuster":     ["gobuster"],
    "whatweb":      ["whatweb", "/opt/WhatWeb/whatweb", "/tmp/WhatWeb/whatweb"],
    "wafw00f":      ["wafw00f"],
    "gau":          ["gau", os.path.expanduser("~/go/bin/gau")],
    "waybackurls":  ["waybackurls", os.path.expanduser("~/go/bin/waybackurls")],
    "katana":       ["katana", os.path.expanduser("~/go/bin/katana")],
    "subfinder":    ["subfinder", os.path.expanduser("~/go/bin/subfinder")],
    "cloud_enum":   ["/opt/cloud_enum/cloud_enum.py", "/tmp/cloud_enum/cloud_enum.py"],
    "shodan":       ["shodan"],
}

def find_tool(name):
    for candidate in TOOL_PATHS.get(name, [name]):
        if shutil.which(candidate) or Path(candidate).is_file():
            return candidate
    return None

def check_tools():
    available, missing = {}, []
    for name in TOOL_PATHS:
        path = find_tool(name)
        if path:
            available[name] = path
            ok(f"{name:15s} → {path}")
        else:
            warn(f"{name:15s} → NOT FOUND (will skip)")
            missing.append(name)
    return available, missing

# ── Runner ─────────────────────────────────────────────────────────────────────
def run(cmd, outfile=None, timeout=120):
    """Run a command, stream stdout, optionally save to file."""
    try:
        result = subprocess.run(
            cmd, shell=isinstance(cmd, str),
            capture_output=True, text=True, timeout=timeout
        )
        output = result.stdout + result.stderr
        if outfile:
            Path(outfile).write_text(output)
        return output, result.returncode
    except subprocess.TimeoutExpired:
        warn(f"Command timed out after {timeout}s")
        return "", -1
    except Exception as e:
        err(f"Command failed: {e}")
        return "", -1

# ── Individual scan functions ──────────────────────────────────────────────────
def run_wafw00f(target, outdir, tools):
    if "wafw00f" not in tools:
        return "SKIPPED (not installed)"
    info(f"wafw00f → {target}")
    out, _ = run([tools["wafw00f"], f"http://{target}", "--findall"], timeout=30)
    Path(outdir / "wafw00f.txt").write_text(out)
    for line in out.splitlines():
        if any(k in line for k in ["behind", "No WAF", "Reason", "site http"]):
            ok(f"  {line.strip()}")
    return out


def run_whatweb(target, outdir, tools):
    if "whatweb" not in tools:
        return "SKIPPED"
    info(f"WhatWeb → {target}")
    path = tools["whatweb"]
    if path.endswith(".rb") or "WhatWeb" in path:
        cmd = ["ruby", path, f"http://{target}", "--color=never"]
    else:
        cmd = [path, f"http://{target}", "--color=never"]
    out, _ = run(cmd, timeout=30)
    Path(outdir / "whatweb.txt").write_text(out)
    if out.strip():
        ok(f"  {out.strip()[:200]}")
    return out


def run_ffuf(target, outdir, tools, wordlist):
    if "ffuf" not in tools:
        return "SKIPPED"
    info(f"ffuf → {target}")
    out_json = str(outdir / "ffuf.json")
    cmd = [
        tools["ffuf"],
        "-u", f"http://{target}/FUZZ",
        "-w", wordlist,
        "-mc", "200,301,302,403",
        "-t", "40", "-timeout", "10",
        "-o", out_json, "-of", "json", "-s"
    ]
    run(cmd, timeout=180)
    results = []
    if Path(out_json).exists():
        try:
            data = json.loads(Path(out_json).read_text())
            results = data.get("results", [])
            for r in results:
                ok(f"  [{r['status']}] {r['url']}")
        except Exception:
            pass
    return results


def run_feroxbuster(target, outdir, tools, wordlist):
    if "feroxbuster" not in tools:
        return "SKIPPED"
    info(f"feroxbuster → {target}")
    out_txt = str(outdir / "feroxbuster.txt")
    cmd = [
        tools["feroxbuster"],
        "--url", f"http://{target}",
        "--wordlist", wordlist,
        "--threads", "30", "--timeout", "10",
        "--status-codes", "200,301,302,403",
        "--no-recursion", "--quiet",
        "--output", out_txt
    ]
    out, _ = run(cmd, timeout=180)
    lines = [l for l in Path(out_txt).read_text().splitlines()
             if l and not l.startswith(("#", "Conf", "kind", "word"))] if Path(out_txt).exists() else []
    for l in lines[:20]:
        ok(f"  {l}")
    return lines


def run_gobuster(target, outdir, tools, wordlist):
    if "gobuster" not in tools:
        return "SKIPPED"
    info(f"gobuster → {target}")
    out_txt = str(outdir / "gobuster.txt")
    cmd = [
        tools["gobuster"], "dir",
        "-u", f"http://{target}",
        "-w", wordlist,
        "-t", "40", "--timeout", "10s",
        "-q", "-o", out_txt
    ]
    run(cmd, timeout=180)
    lines = Path(out_txt).read_text().splitlines() if Path(out_txt).exists() else []
    for l in lines[:20]:
        ok(f"  {l}")
    return lines


def run_gau(target, outdir, tools):
    if "gau" not in tools:
        return "SKIPPED"
    info(f"gau → {target}")
    out, _ = run([tools["gau"], "--threads", "3", "--timeout", "15", target], timeout=120)
    urls = [u for u in out.splitlines() if u.strip()]
    Path(outdir / "gau.txt").write_text("\n".join(urls))
    ok(f"  {len(urls)} URLs collected")
    return urls


def run_waybackurls(target, outdir, tools):
    if "waybackurls" not in tools:
        return "SKIPPED"
    info(f"waybackurls → {target}")
    try:
        proc = subprocess.run(
            [tools["waybackurls"]],
            input=target, text=True,
            capture_output=True, timeout=120
        )
        urls = [u for u in proc.stdout.splitlines() if u.strip()]
        Path(outdir / "waybackurls.txt").write_text("\n".join(urls))
        ok(f"  {len(urls)} URLs collected")
        return urls
    except Exception as e:
        err(str(e))
        return []


def run_katana(target, outdir, tools):
    if "katana" not in tools:
        return "SKIPPED"
    info(f"katana → {target}")
    cmd = [tools["katana"], "-u", f"http://{target}", "-d", "3", "-silent", "-timeout", "30"]
    out, _ = run(cmd, timeout=60)
    urls = [u for u in out.splitlines() if u.strip()]
    Path(outdir / "katana.txt").write_text("\n".join(urls))
    for u in urls[:15]:
        ok(f"  {u}")
    return urls


def run_subfinder(target, outdir, tools):
    if "subfinder" not in tools:
        return "SKIPPED"
    # Get root domain
    parts = target.split(".")
    domain = ".".join(parts[-2:])
    info(f"subfinder → {domain}")
    out, _ = run([tools["subfinder"], "-d", domain, "-silent", "-timeout", "30"], timeout=60)
    subs = [s for s in out.splitlines() if s.strip()]
    Path(outdir / "subfinder.txt").write_text("\n".join(subs))
    for s in subs[:15]:
        ok(f"  {s}")
    return subs


def run_cloud_enum(target, outdir, tools):
    if "cloud_enum" not in tools:
        return "SKIPPED"
    keyword = target.split(".")[0]
    info(f"cloud_enum → keyword: {keyword}")
    script = tools["cloud_enum"]
    cmd = ["python3", script, "-k", keyword, "-t", "20", "--quickscan"]
    out, _ = run(cmd, timeout=120)
    findings = [l for l in out.splitlines() if any(k in l for k in ["OPEN", "Found", "http", "s3", "blob", "storage"])]
    Path(outdir / "cloud_enum.txt").write_text(out)
    for f in findings[:10]:
        ok(f"  {f}")
    return findings


def run_shodan(target, outdir):
    api_key = os.environ.get("SHODAN_API_KEY", "")
    if not api_key:
        warn(f"Shodan: No SHODAN_API_KEY set — skipping live lookup")
        ip_info = f"Set SHODAN_API_KEY env var to enable.\nManual: https://www.shodan.io/search?query={target}"
        Path(outdir / "shodan.txt").write_text(ip_info)
        return ip_info
    info(f"shodan → {target}")
    try:
        import shodan as shodan_lib
        api = shodan_lib.Shodan(api_key)
        import socket
        ip = socket.gethostbyname(target)
        host = api.host(ip)
        result = json.dumps(host, indent=2, default=str)
        Path(outdir / "shodan.json").write_text(result)
        ok(f"  OS: {host.get('os', 'Unknown')}")
        ok(f"  Open ports: {[i['port'] for i in host.get('data', [])]}")
        return host
    except Exception as e:
        err(f"Shodan error: {e}")
        return str(e)


def generate_dorks(target):
    return [
        f"site:{target}",
        f"site:{target} filetype:php OR filetype:bak OR filetype:sql OR filetype:log",
        f"site:{target} inurl:admin OR inurl:login OR inurl:config OR inurl:debug",
        f"intitle:\"index of\" site:{target}",
        f"cache:{target}",
        f"site:{target} ext:xml OR ext:json OR ext:env OR ext:yaml",
        f"site:{target} \"error\" OR \"warning\" OR \"exception\" OR \"stack trace\"",
        f"site:{target} inurl:id= OR inurl:cat= OR inurl:page= OR inurl:file=",
    ]


# ── HTML helpers ──────────────────────────────────────────────────────────────
def _esc(s):
    return str(s).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace('"',"&quot;")

def _badge(text, color):
    return f'<span class="badge" style="background:{color}">{_esc(text)}</span>'

def _status_color(code):
    code = int(code) if str(code).isdigit() else 0
    if code == 200: return "#22c55e"
    if code in (301, 302): return "#3b82f6"
    if code == 403: return "#f59e0b"
    if code >= 500: return "#ef4444"
    return "#6b7280"

def _section(title, icon, content_html, collapsed=False):
    state = "" if not collapsed else " collapsed"
    return f"""
<div class="section{state}">
  <div class="section-header" onclick="toggle(this)">
    <span class="section-icon">{icon}</span>
    <span class="section-title">{title}</span>
    <span class="chevron">▾</span>
  </div>
  <div class="section-body">{content_html}</div>
</div>"""

def _table(headers, rows, empty_msg="No data"):
    if not rows:
        return f'<p class="empty">{empty_msg}</p>'
    ths = "".join(f"<th>{h}</th>" for h in headers)
    trs = ""
    for row in rows:
        tds = "".join(f"<td>{c}</td>" for c in row)
        trs += f"<tr>{tds}</tr>"
    return f"<table><thead><tr>{ths}</tr></thead><tbody>{trs}</tbody></table>"

CSS = """
:root{--bg:#0f1117;--surface:#1a1d27;--surface2:#22263a;--border:#2d3250;
--text:#e2e8f0;--muted:#8892a4;--accent:#6366f1;--green:#22c55e;
--yellow:#f59e0b;--red:#ef4444;--blue:#3b82f6;}
*{box-sizing:border-box;margin:0;padding:0;}
body{background:var(--bg);color:var(--text);font-family:'Segoe UI',system-ui,sans-serif;
font-size:14px;line-height:1.6;}
a{color:var(--accent);text-decoration:none;}
a:hover{text-decoration:underline;}

/* ── Layout ── */
.shell{display:flex;min-height:100vh;}
.sidebar{width:240px;background:var(--surface);border-right:1px solid var(--border);
padding:24px 0;position:sticky;top:0;height:100vh;overflow-y:auto;flex-shrink:0;}
.main{flex:1;padding:32px;max-width:1100px;}

/* ── Sidebar ── */
.sidebar-logo{padding:0 20px 24px;border-bottom:1px solid var(--border);margin-bottom:16px;}
.sidebar-logo h2{font-size:15px;font-weight:700;color:var(--accent);}
.sidebar-logo p{font-size:11px;color:var(--muted);margin-top:2px;}
.sidebar-nav a{display:flex;align-items:center;gap:8px;padding:8px 20px;
color:var(--muted);font-size:13px;transition:.15s;}
.sidebar-nav a:hover,.sidebar-nav a.active{background:var(--surface2);color:var(--text);
text-decoration:none;border-left:3px solid var(--accent);}
.sidebar-nav .nav-group{padding:16px 20px 6px;font-size:10px;font-weight:700;
letter-spacing:.1em;color:var(--muted);text-transform:uppercase;}

/* ── Header ── */
.report-header{background:linear-gradient(135deg,#1e2140,#2d1f4e);
border:1px solid var(--border);border-radius:12px;padding:32px;margin-bottom:28px;}
.report-header h1{font-size:26px;font-weight:800;margin-bottom:6px;}
.report-header h1 span{color:var(--accent);}
.meta-grid{display:flex;gap:32px;margin-top:16px;flex-wrap:wrap;}
.meta-item{display:flex;flex-direction:column;gap:2px;}
.meta-label{font-size:11px;color:var(--muted);text-transform:uppercase;letter-spacing:.05em;}
.meta-value{font-size:13px;font-weight:600;}

/* ── Stat cards ── */
.stat-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:14px;margin-bottom:28px;}
.stat-card{background:var(--surface);border:1px solid var(--border);border-radius:10px;
padding:18px 20px;}
.stat-card .num{font-size:28px;font-weight:800;line-height:1;}
.stat-card .lbl{font-size:11px;color:var(--muted);margin-top:4px;}
.stat-card.green .num{color:var(--green);}
.stat-card.blue .num{color:var(--blue);}
.stat-card.yellow .num{color:var(--yellow);}
.stat-card.red .num{color:var(--red);}
.stat-card.purple .num{color:var(--accent);}

/* ── Target block ── */
.target-block{margin-bottom:40px;}
.target-header{display:flex;align-items:center;gap:12px;margin-bottom:20px;
padding-bottom:14px;border-bottom:1px solid var(--border);}
.target-header h2{font-size:20px;font-weight:700;}
.target-ip{font-size:12px;color:var(--muted);background:var(--surface2);
padding:3px 10px;border-radius:20px;}

/* ── Section ── */
.section{background:var(--surface);border:1px solid var(--border);
border-radius:10px;margin-bottom:14px;overflow:hidden;}
.section-header{display:flex;align-items:center;gap:10px;padding:14px 18px;
cursor:pointer;user-select:none;transition:.15s;}
.section-header:hover{background:var(--surface2);}
.section-icon{font-size:16px;width:22px;text-align:center;}
.section-title{flex:1;font-weight:600;font-size:14px;}
.chevron{color:var(--muted);transition:transform .2s;font-size:12px;}
.section.collapsed .section-body{display:none;}
.section.collapsed .chevron{transform:rotate(-90deg);}
.section-body{padding:16px 18px;border-top:1px solid var(--border);}

/* ── Tables ── */
table{width:100%;border-collapse:collapse;font-size:13px;}
th{background:var(--surface2);padding:9px 12px;text-align:left;
font-size:11px;font-weight:700;color:var(--muted);text-transform:uppercase;
letter-spacing:.05em;border-bottom:1px solid var(--border);}
td{padding:9px 12px;border-bottom:1px solid var(--border);word-break:break-all;}
tr:last-child td{border-bottom:none;}
tr:hover td{background:var(--surface2);}

/* ── Badges ── */
.badge{display:inline-block;padding:2px 8px;border-radius:4px;
font-size:11px;font-weight:700;color:#fff;}

/* ── Code blocks ── */
pre,code{font-family:'Cascadia Code','Fira Code',monospace;font-size:12px;}
pre{background:var(--surface2);border:1px solid var(--border);border-radius:8px;
padding:14px;overflow-x:auto;white-space:pre-wrap;word-break:break-all;}
.inline-code{background:var(--surface2);padding:1px 6px;border-radius:4px;font-size:12px;}

/* ── Misc ── */
.empty{color:var(--muted);font-style:italic;padding:8px 0;}
.tag-list{display:flex;flex-wrap:wrap;gap:6px;}
.tag{background:var(--surface2);border:1px solid var(--border);
border-radius:4px;padding:3px 10px;font-size:12px;}
.waf-yes{color:var(--yellow);}
.waf-no{color:var(--green);}
.finding-high{border-left:3px solid var(--red);}
.finding-med{border-left:3px solid var(--yellow);}
.finding-info{border-left:3px solid var(--blue);}

/* ── Print ── */
@media print{
  .sidebar{display:none;}
  .main{padding:0;}
  .section.collapsed .section-body{display:block !important;}
  .section-header{cursor:default;}
}
"""

JS = """
function toggle(hdr){hdr.parentElement.classList.toggle('collapsed');}
document.addEventListener('DOMContentLoaded',()=>{
  const links=document.querySelectorAll('.sidebar-nav a');
  const io=new IntersectionObserver(entries=>{
    entries.forEach(e=>{
      if(e.isIntersecting){
        links.forEach(l=>l.classList.remove('active'));
        const t=document.querySelector('.sidebar-nav a[href="#'+e.target.id+'"]');
        if(t)t.classList.add('active');
      }
    });
  },{threshold:.3});
  document.querySelectorAll('.target-block').forEach(el=>io.observe(el));
});
"""

# ── Report generator ───────────────────────────────────────────────────────────
def generate_report(targets_data, report_dir, scan_time):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    total_urls = sum(
        len(d.get("gau", [])) + len(d.get("waybackurls", []))
        for d in targets_data.values()
        if isinstance(d.get("gau"), list)
    )
    total_paths = sum(
        len(d.get("ffuf", [])) + len(d.get("gobuster", []))
        for d in targets_data.values()
        if isinstance(d.get("ffuf"), list)
    )
    total_subs = sum(
        len(d.get("subfinder", []))
        for d in targets_data.values()
        if isinstance(d.get("subfinder"), list)
    )

    # ── Sidebar nav ──
    nav_items = ""
    for target in targets_data:
        slug = target.replace(".", "-")
        nav_items += f'<a href="#{slug}">🎯 {_esc(target)}</a>\n'

    sidebar = f"""
<div class="sidebar">
  <div class="sidebar-logo">
    <h2>⚡ Recon Toolkit</h2>
    <p>Security Reconnaissance Report</p>
  </div>
  <div class="sidebar-nav">
    <div class="nav-group">Overview</div>
    <a href="#summary">📊 Executive Summary</a>
    <div class="nav-group">Targets</div>
    {nav_items}
  </div>
</div>"""

    # ── Stat cards ──
    stat_cards = f"""
<div class="stat-grid">
  <div class="stat-card blue"><div class="num">{len(targets_data)}</div><div class="lbl">Targets Scanned</div></div>
  <div class="stat-card purple"><div class="num">{total_urls:,}</div><div class="lbl">Historical URLs</div></div>
  <div class="stat-card green"><div class="num">{total_paths}</div><div class="lbl">Paths Discovered</div></div>
  <div class="stat-card yellow"><div class="num">{total_subs}</div><div class="lbl">Subdomains Found</div></div>
  <div class="stat-card red"><div class="num">{int(scan_time)}s</div><div class="lbl">Scan Duration</div></div>
</div>"""

    # ── Per-target sections ──
    target_html = ""
    for target, data in targets_data.items():
        slug = target.replace(".", "-")

        # WAF
        wafw_raw = str(data.get("wafw00f", ""))
        waf_text = "Unknown"
        waf_class = ""
        for line in wafw_raw.splitlines():
            if "behind" in line.lower():
                waf_text = line.strip()
                waf_class = "waf-yes"
                break
            if "No WAF" in line:
                waf_text = "No WAF detected"
                waf_class = "waf-no"
                break
        waf_html = f'<p class="{waf_class}">{_esc(waf_text)}</p>'

        # WhatWeb
        ww_raw = str(data.get("whatweb", "")).strip()
        ww_html = f"<pre>{_esc(ww_raw[:800]) if ww_raw else 'Tool not available or host unreachable'}</pre>"

        # Dir enum — ffuf
        ffuf_r = data.get("ffuf", [])
        ffuf_rows = []
        if isinstance(ffuf_r, list):
            for r in ffuf_r:
                code = r.get("status", "?")
                col = _status_color(code)
                ffuf_rows.append([
                    f'<span class="badge" style="background:{col}">{code}</span>',
                    f'<a href="{_esc(r["url"])}" target="_blank">{_esc(r["url"])}</a>',
                    str(r.get("length", "-")),
                ])
        ffuf_html = _table(["Status", "URL", "Size"], ffuf_rows, "No results or tool skipped")

        # gobuster
        gob_r = data.get("gobuster", [])
        gob_rows = []
        if isinstance(gob_r, list):
            for line in gob_r:
                parts = line.split()
                if len(parts) >= 2:
                    path = parts[0]
                    status_match = [p for p in parts if "(Status:" in p]
                    code = status_match[0].replace("(Status:", "").replace(")", "") if status_match else "?"
                    col = _status_color(code)
                    gob_rows.append([
                        f'<span class="badge" style="background:{col}">{_esc(code)}</span>',
                        f'<code>{_esc(path)}</code>',
                    ])
        gob_html = _table(["Status", "Path"], gob_rows, "No results or tool skipped")

        dir_html = f"<h4 style='margin-bottom:10px'>ffuf</h4>{ffuf_html}<h4 style='margin:14px 0 10px'>gobuster</h4>{gob_html}"

        # Passive URLs
        gau_urls  = data.get("gau",  []) if isinstance(data.get("gau"),  list) else []
        wb_urls   = data.get("waybackurls", []) if isinstance(data.get("waybackurls"), list) else []
        interesting_ext = (".php", ".bak", ".sql", ".log", ".env", ".xml", ".json", ".config", ".zip", ".yaml")
        interesting = [u for u in gau_urls if any(u.endswith(e) for e in interesting_ext)][:20]
        int_rows = [[f'<a href="{_esc(u)}" target="_blank">{_esc(u)}</a>'] for u in interesting]
        passive_html = f"""
<div class="stat-grid" style="margin-bottom:14px">
  <div class="stat-card blue" style="padding:12px 16px"><div class="num">{len(gau_urls):,}</div><div class="lbl">gau URLs</div></div>
  <div class="stat-card purple" style="padding:12px 16px"><div class="num">{len(wb_urls):,}</div><div class="lbl">waybackurls</div></div>
  <div class="stat-card yellow" style="padding:12px 16px"><div class="num">{len(interesting)}</div><div class="lbl">Sensitive files</div></div>
</div>
<h4 style="margin-bottom:10px">Sensitive Extension URLs (from gau)</h4>
{_table(["URL"], int_rows, "No sensitive-extension URLs found")}"""

        # Katana
        kat_urls = data.get("katana", []) if isinstance(data.get("katana"), list) else []
        kat_rows = [[f'<a href="{_esc(u)}" target="_blank">{_esc(u)}</a>'] for u in kat_urls[:30]]
        kat_html = _table(["Crawled URL"], kat_rows, "No URLs crawled — host may be unreachable")

        # Subdomains
        subs = data.get("subfinder", []) if isinstance(data.get("subfinder"), list) else []
        sub_rows = [[f'<code>{_esc(s)}</code>'] for s in subs[:30]]
        sub_html = _table(["Subdomain"], sub_rows, "No subdomains found")

        # Cloud
        cloud = data.get("cloud_enum", []) if isinstance(data.get("cloud_enum"), list) else []
        cloud_html = (
            _table(["Finding"], [[_esc(c)] for c in cloud]) if cloud
            else '<p class="empty">No public cloud assets found</p>'
        )

        # Dorks
        dorks = data.get("dorks", [])
        dork_html = "<pre>" + "\n".join(_esc(d) for d in dorks) + "</pre>"

        # Shodan
        shodan_raw = data.get("shodan", "Not run")
        if isinstance(shodan_raw, dict):
            ports = [str(i["port"]) for i in shodan_raw.get("data", [])]
            shodan_html = f"""
<div class="tag-list" style="margin-bottom:10px">
  {''.join(f'<span class="tag">{p}</span>' for p in ports) or '<span class="tag">No open ports</span>'}
</div>
<pre>{_esc(json.dumps({k:v for k,v in shodan_raw.items() if k!='data'}, indent=2, default=str)[:600])}</pre>"""
        else:
            shodan_html = f"<pre>{_esc(str(shodan_raw))}</pre>"

        target_html += f"""
<div class="target-block" id="{slug}">
  <div class="target-header">
    <h2>🎯 {_esc(target)}</h2>
  </div>

  {_section("WAF Detection", "🛡️", waf_html)}
  {_section("Technology Fingerprinting (WhatWeb)", "🔬", ww_html)}
  {_section("Directory Enumeration (ffuf + gobuster)", "📂", dir_html)}
  {_section("Passive URL Collection (gau + waybackurls)", "📡", passive_html)}
  {_section("Web Crawler (Katana)", "🕷️", kat_html, collapsed=True)}
  {_section("Subdomain Enumeration (subfinder)", "🌐", sub_html)}
  {_section("Cloud Assets (cloud_enum)", "☁️", cloud_html)}
  {_section("Google Dorks", "🔍", dork_html, collapsed=True)}
  {_section("Shodan", "📡", shodan_html, collapsed=True)}
</div>"""

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Recon Report — {_esc(', '.join(targets_data.keys()))}</title>
<style>{CSS}</style>
</head>
<body>
<div class="shell">
{sidebar}
<div class="main">

  <div class="report-header" id="summary">
    <h1>⚡ <span>Recon Toolkit</span> — Security Reconnaissance Report</h1>
    <div class="meta-grid">
      <div class="meta-item"><div class="meta-label">Generated</div><div class="meta-value">{ts}</div></div>
      <div class="meta-item"><div class="meta-label">Targets</div><div class="meta-value">{_esc(', '.join(targets_data.keys()))}</div></div>
      <div class="meta-item"><div class="meta-label">Duration</div><div class="meta-value">{scan_time:.1f}s</div></div>
      <div class="meta-item"><div class="meta-label">Platform</div><div class="meta-value">{_esc(platform.system())} {_esc(platform.release())}</div></div>
    </div>
  </div>

  {stat_cards}
  {target_html}

  <p style="text-align:center;color:var(--muted);margin-top:40px;font-size:12px">
    Generated by Recon Toolkit · {ts} · For authorized use only
  </p>
</div>
</div>
<script>{JS}</script>
</body>
</html>"""

    report_path = report_dir / f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
    report_path.write_text(html, encoding="utf-8")
    return report_path


# ── Main ───────────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(
        description="Recon Toolkit — multi-tool passive + active recon"
    )
    parser.add_argument("-t", "--targets", nargs="+", required=True,
                        help="Target domains (e.g. scanme.nmap.org)")
    parser.add_argument("-w", "--wordlist", default=None,
                        help="Wordlist path (default: wordlists/common.txt)")
    parser.add_argument("-o", "--output", default="reports",
                        help="Output directory (default: reports/)")
    parser.add_argument("--skip-active", action="store_true",
                        help="Skip active scanning (ffuf/gobuster/feroxbuster/katana)")
    parser.add_argument("--skip-passive", action="store_true",
                        help="Skip passive scanning (gau/waybackurls)")
    parser.add_argument("--tools-check", action="store_true",
                        help="Only check which tools are available, then exit")
    args = parser.parse_args()

    banner()

    # Resolve wordlist
    script_dir = Path(__file__).parent.parent
    wordlist = args.wordlist or str(script_dir / "wordlists" / "common.txt")
    if not Path(wordlist).exists():
        wordlist = "/tmp/common.txt"
        warn(f"Wordlist not found, falling back to {wordlist}")

    # Check tools
    info("Checking installed tools...")
    tools, missing = check_tools()
    print()

    if args.tools_check:
        sys.exit(0)

    if missing:
        warn(f"Missing tools: {', '.join(missing)}")
        warn("Run setup/install_<your_os>.sh to install them")
        print()

    # Output dir
    report_dir = Path(args.output)
    report_dir.mkdir(parents=True, exist_ok=True)

    start = datetime.now()
    targets_data = {}

    for target in args.targets:
        # Strip protocol prefix and trailing slashes so both
        # "https://example.com/" and "example.com" work identically
        target = target.strip()
        for prefix in ("https://", "http://"):
            if target.startswith(prefix):
                target = target[len(prefix):]
                break
        target = target.rstrip("/")
        print(f"\n{B}{'═'*56}{RESET}")
        print(f"{B}  TARGET: {target}{RESET}")
        print(f"{B}{'═'*56}{RESET}\n")

        out_base = report_dir / target.replace(".", "_")
        out_base.mkdir(parents=True, exist_ok=True)

        data = {}

        # — Passive —
        if not args.skip_passive:
            data["gau"]          = run_gau(target, out_base, tools)
            data["waybackurls"]  = run_waybackurls(target, out_base, tools)
            data["subfinder"]    = run_subfinder(target, out_base, tools)
            data["cloud_enum"]   = run_cloud_enum(target, out_base, tools)
            data["shodan"]       = run_shodan(target, out_base)
            data["dorks"]        = generate_dorks(target)

        # — Active —
        if not args.skip_active:
            data["wafw00f"]      = run_wafw00f(target, out_base, tools)
            data["whatweb"]      = run_whatweb(target, out_base, tools)
            data["ffuf"]         = run_ffuf(target, out_base, tools, wordlist)
            data["gobuster"]     = run_gobuster(target, out_base, tools, wordlist)
            data["feroxbuster"]  = run_feroxbuster(target, out_base, tools, wordlist)
            data["katana"]       = run_katana(target, out_base, tools)

        targets_data[target] = data

    elapsed = (datetime.now() - start).total_seconds()
    report_path = generate_report(targets_data, report_dir, elapsed)

    print(f"\n{G}{'═'*56}{RESET}")
    ok(f"Scan complete in {elapsed:.1f}s")
    ok(f"Report saved to: {report_path}")
    ok(f"Raw outputs in:  {report_dir}/")
    print(f"{G}{'═'*56}{RESET}\n")


if __name__ == "__main__":
    main()
