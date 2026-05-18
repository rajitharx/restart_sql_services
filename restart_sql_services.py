"""
restart_sql_services.py
-----------------------
Waits 2 minutes after startup, then restarts SQL Server services.
Must be run with Administrator privileges (handled via Task Scheduler).
"""

import subprocess
import time
import logging
import sys
from datetime import datetime

# ── Configuration ────────────────────────────────────────────────────────────

DELAY_SECONDS = 120  # 2 minutes

SERVICES = [
    "MSSQL$SQLEXPRESS",   # SQL Server Express instance
    "MSSQLSERVER",        # SQL Server default instance
    "SQLSERVERAGENT",     # SQL Server Agent
]

LOG_FILE = r"C:\Scripts\restart_sql_services\Logs\restart_sql_services.log"  # Change path if needed

# ── Logging setup ─────────────────────────────────────────────────────────────

import os
os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger(__name__)

# ── Helpers ───────────────────────────────────────────────────────────────────

def run_sc(action: str, service: str) -> tuple[bool, str]:
    """Run an sc.exe command and return (success, output)."""
    cmd = ["sc", action, service]
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30,
        )
        output = (result.stdout + result.stderr).strip()
        success = result.returncode == 0
        return success, output
    except subprocess.TimeoutExpired:
        return False, "Command timed out after 30 seconds."
    except Exception as e:
        return False, str(e)


def service_is_running(service: str) -> bool:
    """Return True if the service is currently in RUNNING state."""
    success, output = run_sc("query", service)
    return success and "RUNNING" in output


def stop_service(service: str) -> bool:
    if not service_is_running(service):
        log.info(f"  [{service}] Already stopped — skipping stop step.")
        return True
    log.info(f"  [{service}] Stopping...")
    success, output = run_sc("stop", service)
    if not success:
        log.warning(f"  [{service}] Stop command failed: {output}")
        return False
    # Wait up to 15 s for the service to stop
    for _ in range(15):
        time.sleep(1)
        if not service_is_running(service):
            log.info(f"  [{service}] Stopped successfully.")
            return True
    log.warning(f"  [{service}] Did not stop within 15 seconds.")
    return False


def start_service(service: str) -> bool:
    log.info(f"  [{service}] Starting...")
    success, output = run_sc("start", service)
    if not success:
        log.warning(f"  [{service}] Start command failed: {output}")
        return False
    # Wait up to 20 s for the service to start
    for _ in range(20):
        time.sleep(1)
        if service_is_running(service):
            log.info(f"  [{service}] Started successfully.")
            return True
    log.warning(f"  [{service}] Did not reach RUNNING state within 20 seconds.")
    return False


def restart_service(service: str) -> bool:
    stopped = stop_service(service)
    if not stopped:
        log.error(f"  [{service}] Skipping start because stop failed.")
        return False
    return start_service(service)

# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    log.info("=" * 60)
    log.info("SQL Service Restart Script started.")
    log.info(f"Waiting {DELAY_SECONDS} seconds ({DELAY_SECONDS // 60} min) before restarting services...")

    time.sleep(DELAY_SECONDS)

    log.info("Delay complete. Beginning service restarts...")

    results = {}
    for service in SERVICES:
        log.info(f"Processing service: {service}")
        results[service] = restart_service(service)

    log.info("-" * 60)
    log.info("Summary:")
    all_ok = True
    for service, ok in results.items():
        status = "✓ OK" if ok else "✗ FAILED"
        log.info(f"  {status}  {service}")
        if not ok:
            all_ok = False

    if all_ok:
        log.info("All services restarted successfully.")
    else:
        log.warning("One or more services failed to restart. Check logs above.")

    log.info("=" * 60)
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()