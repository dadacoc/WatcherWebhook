# WatcherWebhook

A lightweight Python CLI wrapper for monitoring long-running commands and scripts, sending status alerts, live custom logs, and periodic heartbeats directly to Discord via a webhook.

## Features

- **Lifecycle alerts:** Notifies you when a process starts, finishes successfully, or crashes (including exit code and total elapsed time).
- **Smart heartbeat:** Sends a "still running" update after 6 hours of silence (`INTERVAL_REPORT`). Any log sent automatically resets the 6-hour timer.
- **Live custom logs:** Automatically creates an isolated temporary log file (`WATCHER_LOG_FILE`) so multiple instances can run in parallel without file collisions, and cleans it up on exit.

## Setup

1. **Clone the repository and install dependencies:**
   ```bash
   git clone <https://github.com/dadacoc/WatcherWebhook>
   cd WatcherWebhook
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   ```

2. **Configure your Discord webhook:**
   Create a `.env` file in the project root:
   ```env
   DISCORD_WEBHOOK="[https://discord.com/api/webhooks/YOUR_ID/YOUR_TOKEN](https://discord.com/api/webhooks/YOUR_ID/YOUR_TOKEN)"
   ```

## Usage

Run any command through `watcher.py` by providing a project title followed by the command to execute:

```bash
.venv/bin/python3 watcher.py "<Project Name>" <command...>
```

**Example:**
```bash
.venv/bin/python3 watcher.py "Model Training" python3 -u train.py --epochs 50
```

> **Tip:** You can create a symlink or an alias to simplify running the command.

### Sending custom logs from your script (optional)

`watcher.py` exposes the path to a temporary log file via the `WATCHER_LOG_FILE` environment variable. Any text appended to this file is picked up every 2 seconds and forwarded to Discord.

If your script runs without the watcher, `WATCHER_LOG_FILE` is simply unset and nothing breaks.

Here is a Python example of how to write logs (the same approach works in any language):

```python
import os

LOG_PATH = os.environ.get("WATCHER_LOG_FILE")

def log_discord(message: str):
    print(message, flush=True)
    if LOG_PATH:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(message + "\n")

log_discord("Step 1/5 completed.")
```