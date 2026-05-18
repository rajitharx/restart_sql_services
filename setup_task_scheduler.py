"""
setup_task_scheduler.py
------------------------
Run this ONCE (as Administrator) to register restart_sql_services.py
as a Windows Task Scheduler task that fires at every user logon.

Usage:
    Right-click this script → "Run as administrator"
    or run from an elevated command prompt:
        python setup_task_scheduler.py
"""

import subprocess
import sys
import os

# ── Configuration — update these paths ───────────────────────────────────────

# Full path to your Python executable (update if different)
PYTHON_EXE = sys.executable  # Uses the same Python that runs this script

# Full path to the restart script (update to wherever you saved it)
SCRIPT_PATH = r"C:\Scripts\restart_sql_services\restart_sql_services.py"  # <-- CHANGE THIS

TASK_NAME = "RestartSQLServices"
TASK_DESCRIPTION = "Restarts MSSQL$SQLEXPRESS, MSSQLSERVER, and SQLSERVERAGENT on logon."

# ── Build the schtasks command ────────────────────────────────────────────────

def register_task():
    # /RU SYSTEM     → runs as SYSTEM (always has admin rights, no password needed)
    # /RL HIGHEST    → highest privilege level
    # /SC ONLOGON    → trigger: at logon of any user
    # /DELAY 0000:00 → no additional scheduler delay (our script handles the 2-min wait)
    # /F             → force overwrite if task already exists

    cmd = [
        "schtasks", "/Create",
        "/TN", TASK_NAME,
        "/TR", f'"{PYTHON_EXE}" "{SCRIPT_PATH}"',
        "/SC", "ONLOGON",
        "/RU", "SYSTEM",
        "/RL", "HIGHEST",
        "/DELAY", "0000:00",
        "/IT",          # Allow task to interact if needed
        "/F",           # Overwrite existing task
        "/D", "DESCRIPTION", TASK_DESCRIPTION,  # Not all Windows versions support /D
    ]

    # Simpler, reliable version without /D (Windows XP–11 compatible):
    cmd_simple = [
        "schtasks", "/Create",
        "/TN", TASK_NAME,
        "/TR", f'"{PYTHON_EXE}" "{SCRIPT_PATH}"',
        "/SC", "ONLOGON",
        "/RU", "SYSTEM",
        "/RL", "HIGHEST",
        "/F",
    ]

    print(f"Registering Task Scheduler task: '{TASK_NAME}'")
    print(f"  Python : {PYTHON_EXE}")
    print(f"  Script : {SCRIPT_PATH}")
    print()

    if not os.path.isfile(SCRIPT_PATH):
        print(f"WARNING: Script not found at: {SCRIPT_PATH}")
        print("  The task will still be created, but make sure the path is correct.")

    result = subprocess.run(cmd_simple, capture_output=True, text=True)
    output = (result.stdout + result.stderr).strip()

    if result.returncode == 0:
        print("✓ Task registered successfully!")
        print()
        print("To verify, open Task Scheduler and look for:")
        print(f"  Task Scheduler Library → '{TASK_NAME}'")
        print()
        print("Or run this command to confirm:")
        print(f'  schtasks /Query /TN "{TASK_NAME}" /FO LIST')
    else:
        print(f"✗ Failed to register task (exit code {result.returncode}):")
        print(f"  {output}")
        print()
        print("Make sure you are running this script as Administrator.")
        sys.exit(1)


def delete_task():
    """Optional: call this to remove the task."""
    result = subprocess.run(
        ["schtasks", "/Delete", "/TN", TASK_NAME, "/F"],
        capture_output=True, text=True
    )
    if result.returncode == 0:
        print(f"✓ Task '{TASK_NAME}' deleted.")
    else:
        print(f"✗ Could not delete task: {result.stderr.strip()}")


if __name__ == "__main__":
    register_task()