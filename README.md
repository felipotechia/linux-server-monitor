# Linux Server Monitor Script — CPU RAM Disk Alerts + Daily Health Report Generator

> Monitor your Linux server 24/7 with automatic Telegram alerts and daily HTML reports.
> No Prometheus. No Grafana. No paid subscriptions. 3 Python scripts, zero external agents.

![Python](https://img.shields.io/badge/Python-3.6+-blue?style=flat&logo=python) ![Platform](https://img.shields.io/badge/Platform-Linux%20%7C%20macOS%20%7C%20Windows-lightgrey) ![License](https://img.shields.io/badge/License-MIT-green) ![Free](https://img.shields.io/badge/Price-Free-brightgreen)

---

## The problem

Your server is slow. Users are complaining. You SSH in, run `top`, stare at numbers — and 20 minutes later you still don't know what happened or when it started.

**These scripts capture everything automatically, alert you the moment something goes wrong, and give you a report you can actually read.**

---

## Free — fully functional

This repo contains all 3 scripts. No demo. No limitations. Download and run.

```bash
git clone https://github.com/felipotech/linux-server-monitor
cd linux-server-monitor
pip install psutil
python server-monitor.py
```

**Expected output:**
```
=======================================================
   Linux Server Monitor — CPU RAM Disk Alerts
   @felipotech · felipotech.com · v1.0.0
=======================================================
   Capture interval:  30 seconds
   Alert thresholds:  CPU 85% | RAM 85% | Disk 90%

Capture #1 — 2026-05-28T09:41:00
   CPU:   23.4%  |  4 cores
   RAM:   61.2%  |  2048 MB used
   Disk:  78.3%  |  156 GB used

Capture #2 — 2026-05-28T09:41:30
   CPU:   87.1%
   ALERT CPU: 87.1% (threshold: 85.0%)
```

---

## What's included

| Script | What it does |
|---|---|
| `server-monitor.py` | Captures CPU, RAM, disk every N seconds — saves to JSON, alerts in console |
| `alert-telegram.py` | Sends Telegram alert with hostname, IP, severity when threshold is exceeded |
| `health-report.py` | Generates daily HTML report with top 5 processes, uptime and resource trends |

---

## Requirements

- Python 3.6+
- `pip install psutil`
- Linux / macOS / Windows
- Telegram bot token for `alert-telegram.py` (free — get from @BotFather)

---

## Need more automation tools?

These are other script bundles from the same author:

| Bundle | Description | Link |
|---|---|---|
| **AI Log Analyzer Pro** | Diagnose nginx/apache errors with AI in seconds | [Lemon Squeezy →](https://felipotech.lemonsqueezy.com) |
| **WordPress Crash Recovery Kit** | Analyze logs, check services, recover WordPress in under 10 min | [Lemon Squeezy →](https://felipotech.lemonsqueezy.com) |
| **Windows Backup Automation Kit** | Schedule, filter and verify Windows backups with PowerShell | [Lemon Squeezy →](https://felipotech.lemonsqueezy.com) |
| **Docker Cleanup & Optimization Kit** | Remove orphaned images, volumes and analyze disk usage | [Lemon Squeezy →](https://felipotech.lemonsqueezy.com) |

---

## Author

**Felipe Cortez** · [@felipotech](https://tiktok.com/@felipotech)
[felipotech.com](https://sales.felipotech.com) · [Script bundles store](https://felipotech.lemonsqueezy.com)
