# Linux Server Monitor Script — CPU RAM Disk Alerts + Daily Health Report Generator
> Capture CPU, RAM and disk metrics every N seconds, fire Telegram alerts when thresholds are exceeded, and generate daily HTML reports.
> Full server monitoring with no external agents and no paid subscriptions.

## What is this?
Three Python scripts for continuous server monitoring: real-time metrics capture, automatic Telegram alerts when values go critical, and daily HTML reports with overall server health.

- `server-monitor.py` — Captures CPU, RAM and disk every N seconds with psutil, logs alerts when thresholds are exceeded and saves all metrics to JSON
- `alert-telegram.py` — Sends Markdown-formatted Telegram notifications when a metric crosses its threshold; includes hostname, IP and system state in the message
- `health-report.py` — Generates a daily HTML report with CPU, RAM, disk, uptime and top 5 processes by CPU; works with psutil or falls back to `/proc` on Linux

**Result:** Server monitored with automatic alerts and daily reports — no Prometheus, no Grafana, no external agents.

## ✓ What you get
- ✅ **Continuous metrics capture** — CPU per core, physical RAM + swap, disk with I/O stats; saved to JSON on every capture
- ✅ **Telegram alerts with context** — Markdown message with hostname, IP, escalated severity (medium/high/critical) and current system metrics
- ✅ **Daily HTML report** — Overall status (OK/WARNING/CRITICAL), resource metrics, uptime and top 5 processes by CPU
- ✅ **No mandatory external dependencies** — Works with psutil only; health-report.py falls back to `/proc` on Linux without psutil
- ✅ **Dry-run mode for alerts** — Preview the Telegram message without sending to verify format and content
- ✅ **Configurable thresholds per metric** — CPU, RAM, disk and temperature with independent warning and critical levels

## 📦 What's included

### server-monitor.py
**Captures CPU, RAM and disk metrics every N seconds and saves them to JSON with console alerts when thresholds are exceeded.**

```bash
# Basic monitoring: capture every 30s indefinitely
python server-monitor.py
# Monitor for 5 minutes with captures every 10 seconds
python server-monitor.py --interval 10 --duration 300 --output metrics.json
```

```python
DEFAULT_INTERVAL = 30          # seconds between metric captures
DEFAULT_DURATION = 0           # 0 = infinite; N = stop after N seconds
DEFAULT_OUTPUT = "server_metrics.json"  # JSON file where metrics are saved
ALERT_CPU_THRESHOLD = 85.0     # % CPU to trigger console alert
ALERT_RAM_THRESHOLD = 85.0     # % RAM to trigger console alert
ALERT_DISK_THRESHOLD = 90.0    # % disk to trigger console alert
DEFAULT_DISK_PATH = "/"        # disk path to monitor (use "C:\\" on Windows)
```

```bash
# Basic monitoring with default values
python server-monitor.py

# Capture every 10s for 1 hour saving to /var/log/metrics.json
python server-monitor.py --interval 10 --duration 3600 --output /var/log/metrics.json

# Monitor specific disk silently (no console output)
python server-monitor.py --disk /home --interval 60 --quiet
```

```
=======================================================
   Linux Server Monitor — CPU RAM Disk Alerts
   @felipotech · felipotech.com · v1.0.0
=======================================================
   Capture interval:  30 seconds
   Total duration:    infinite
   Disk monitored:    /
   Alert thresholds:  CPU 85% | RAM 85% | Disk 90%

Starting monitoring... (Ctrl+C to stop)

Capture #1 — 2025-01-15T14:30:00.123456
   CPU:   23.4% usage  |  4 cores  |  2800.0 MHz
   RAM:   61.2% usage  |  2048 MB used  |  1287 MB free
   Disk:  78.3% usage  |  156.23 GB used  |  43.77 GB free

Capture #2 — 2025-01-15T14:30:30.456789
   CPU:   87.1% usage  |  4 cores  |  2800.0 MHz
   ALERT CPU: 87.1% (threshold: 85.0%)
   RAM:   63.4% usage  |  2119 MB used  |  1216 MB free

=======================================================
   Monitoring finished — Session summary
=======================================================
   Total captures:  48
   Total alerts:    3
   Data saved:      server_metrics.json
```

### alert-telegram.py
**Sends formatted Telegram alerts with hostname, IP, severity and system state when a metric exceeds its threshold.**

```bash
# Send CPU alert at 95% with threshold of 90%
python alert-telegram.py --metric cpu --value 95 --threshold 90 \
  --token "123456:ABC-DEF" --chat-id "-100123456789"
```

```python
TELEGRAM_BOT_TOKEN_DEFAULT = ""    # bot token (obtained from @BotFather)
TELEGRAM_CHAT_ID_DEFAULT = ""      # destination chat or channel ID
THRESHOLDS_DEFAULT = {
    "cpu": 90,           # % threshold for CPU
    "memory": 85,        # % threshold for RAM
    "disk": 80,          # % threshold for disk
    "temperature": 75,   # °C threshold for temperature
    "custom": 100        # threshold for custom metrics
}
PRODUCT_NAME = "Linux Server Monitor"  # name shown in the alert message
TIMEOUT_SECONDS = 10                   # HTTP request timeout to Telegram API
```

```bash
# Alert with custom message and system metrics included
python alert-telegram.py --metric cpu --value 95 --threshold 90 \
  --token "TOKEN" --chat-id "CHAT_ID" --message "Check indexing process" --check-system

# Preview message without sending (dry-run)
python alert-telegram.py --metric memory --value 88 --threshold 85 \
  --token "TOKEN" --chat-id "CHAT_ID" --dry-run

# Force send even if value does not exceed threshold (for testing)
python alert-telegram.py --metric disk --value 75 --threshold 80 \
  --token "TOKEN" --chat-id "CHAT_ID" --force
```

```
=======================================================
   Linux Server Monitor — Telegram Alert System
=======================================================

Validating configuration...  OK
Checking Telegram connection...  OK  Bot: @my_monitor_bot
Building alert message...  OK
Sending alert to Telegram (chat: -100123456789)...  OK  Message ID: 1247

=======================================================
   ALERT SENT SUCCESSFULLY
=======================================================
   Metric:    CPU
   Value:     95.0%
   Threshold: 90.0%
   Severity:  CRITICAL
   Server:    prod-web-01
   Chat ID:   -100123456789
=======================================================
```

### health-report.py
**Generates a daily HTML report with CPU, RAM, disk, uptime and top 5 processes by CPU; works with or without psutil.**

```bash
# Generate HTML report in default directory
python3 health-report.py
# Save to specific path and open in browser
python3 health-report.py --output /var/reports --open
```

```python
REPORTS_DIR = "./reports"               # directory where HTML reports are saved
REPORT_BASE_NAME = "health-report"      # file name prefix (date is appended)
CPU_WARNING_THRESHOLD = 75.0            # % CPU for warning status
CPU_CRITICAL_THRESHOLD = 90.0           # % CPU for critical status
RAM_WARNING_THRESHOLD = 75.0            # % RAM for warning status
RAM_CRITICAL_THRESHOLD = 90.0           # % RAM for critical status
DISK_WARNING_THRESHOLD = 80.0           # % disk for warning status
DISK_CRITICAL_THRESHOLD = 95.0          # % disk for critical status
REPORT_TITLE = "Linux Server Monitor — Health Report"
```

```bash
# Generate report with default values
python3 health-report.py

# Save to /var/reports and open automatically
python3 health-report.py --output /var/reports --open

# Show details during generation
python3 health-report.py --output ./reports --verbose
```

```
=======================================================
   Linux Server Monitor — Health Report Generator
=======================================================

[1/3] Collecting system metrics...
  Measuring CPU usage...
  Measuring RAM usage...
  Measuring disk usage...
  Getting system uptime...
  Getting process list...

[2/3] Generating HTML report...

[3/3] Saving report to: /var/reports

=======================================================
   Report generated successfully
=======================================================
   File   : /var/reports/health-report_2025-01-15_14-30-00.html
   Server : prod-web-01
   Date   : 01/15/2025 14:30:00
   Status : WARNING — Some resources are elevated
=======================================================
```

## 🚀 Quickstart (10 minutes)

1. **Install psutil and verify it works**
```bash
pip install psutil
python server-monitor.py --interval 5 --duration 30
```

2. **Create Telegram bot and test alert in dry-run**
```bash
# 1. Talk to @BotFather on Telegram to get your TOKEN
# 2. Get CHAT_ID by messaging the bot and calling getUpdates API
python alert-telegram.py --metric cpu --value 95 --threshold 90 \
  --token "YOUR_TOKEN" --chat-id "YOUR_CHAT_ID" --dry-run
```

3. **Set up continuous monitoring and real alerts**
```bash
# Verify bot works before running real monitoring
python alert-telegram.py --metric cpu --value 95 --threshold 90 \
  --token "YOUR_TOKEN" --chat-id "YOUR_CHAT_ID" --force
# Start continuous monitoring in background
nohup python server-monitor.py --interval 30 --output /var/log/server_metrics.json &
```

4. **Generate first HTML report and schedule with cron**
```bash
python3 health-report.py --output /var/reports --open
# Add to crontab for daily report at 8am
echo "0 8 * * * /usr/bin/python3 /opt/monitor/health-report.py --output /var/reports" | crontab -
```

## 📈 Real-world use cases

**Scenario:** E-commerce VPS with unexplained CPU spikes during early morning hours.

- `server-monitor.py` captured 288 snapshots over 24 hours (every 5 minutes); JSON data showed CPU spikes to 97% between 2:00 and 3:00 AM with stable RAM, ruling out memory leaks.
- `alert-telegram.py` integrated with cron sent 4 critical severity alerts during that window, each with hostname, IP and full system state at the time of the spike.
- `health-report.py` generated the next day showed in the top 5 processes that `php-fpm` was consuming 94% of CPU; the process corresponded to a WooCommerce plugin running scheduled exports.
- Resolution: move exports to 4:00 AM and limit `pm.max_children` in PHP-FPM to 8.

## ⚠️ Prerequisites
- Python 3.6+
- `psutil` for full metrics (health-report.py works without it on Linux via `/proc`)
- Linux, macOS or Windows
- Internet connection for `alert-telegram.py` (Telegram API)

```bash
pip install psutil
python -c "import psutil; print(psutil.__version__)"
```

## 🔍 Troubleshooting

**Error: `psutil is not installed`**
```bash
pip install psutil
python -m ensurepip --upgrade && python -m pip install psutil
pip install --user psutil
```

**Error: `Telegram bot token is required (--token)`**
```bash
# Get token from @BotFather on Telegram using /newbot command
curl "https://api.telegram.org/botYOUR_TOKEN/getUpdates"
# The chat_id appears in the "chat" -> "id" field
```

**health-report.py shows "Not available" for all metrics**
```bash
python3 -c "import psutil; print(psutil.cpu_percent(interval=1))"
pip3 install --upgrade psutil
cat /proc/stat | head -3
```

**A server without monitoring is not running fine — it's running and nobody knows it.**
