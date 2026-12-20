"""Starts the hospital as it works TODAY (branch main): Nirmaya Mail, the legacy HMS and the Insurer Desk (demo),
each as its own process, like separate servers in real life.
Run: python start_legacy.py      Stop: Ctrl+C       Reset the demo data first with: python demo/seed.py
"""
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# The three systems to start: each with its script and port.
SERVICES = [  # (name, script, port, what it is)
    ("Nirmaya Mail", "mail_portal/backend/server.py", 8025, "webmail  (SMTP on port 2525)"),
    ("Nirmaya HMS", "legacy_system/backend/app.py", 8061, "the hospital's HMS (original)"),
    ("Insurer Desk", "demo/insurer_desk/app.py", 8070, "DEMO TOOL: plays the insurers"),
]


# Starts all three systems, prints their addresses, and stops them when you press Ctrl+C.
def main():
    env = os.environ.copy()
    repo_root = str(ROOT.parent.parent)  # .../gcloud-basics
    existing_pp = env.get("PYTHONPATH", "")
    parts = [p for p in (repo_root, str(ROOT), existing_pp) if p]
    env["PYTHONPATH"] = os.pathsep.join(dict.fromkeys(parts))

    if not (ROOT / "database" / "hms.db").exists():
        print("No HMS database yet: seeding the demo data first...")
        subprocess.run(
            [sys.executable, str(ROOT / "demo" / "seed.py")],
            cwd=ROOT,
            env=env,
            check=True,
        )

    logs = ROOT / "logs"
    logs.mkdir(exist_ok=True)
    procs, handles = [], []
    for name, script, port, _ in SERVICES:
        log_name = f"{name.lower().replace(' ', '_')}.log"
        fh = open(logs / log_name, "w", encoding="utf-8")
        handles.append(fh)
        svc_env = {**env, "PORT": str(port)}
        procs.append(
            subprocess.Popen(
                [sys.executable, str(ROOT / script)],
                cwd=ROOT,
                env=svc_env,
                stdout=fh,
                stderr=subprocess.STDOUT,
            )
        )

    time.sleep(3)
    print("\nAll systems running:\n")
    for (name, _, port, what), p in zip(SERVICES, procs):
        status = "OK  " if p.poll() is None else f"FAIL ({p.returncode})"
        print(f"  {status} {name:15} http://localhost:{port}   {what}")
    print(f"\nLogs are being written to: {logs}")
    print("Press Ctrl+C to stop everything.")

    try:
        while all(p.poll() is None for p in procs):
            time.sleep(1)
        for (name, _, port, _), p in zip(SERVICES, procs):
            if p.poll() is not None:
                log_name = f"{name.lower().replace(' ', '_')}.log"
                print(f"Service exited unexpectedly: {name} (port {port}, exit code {p.returncode}); see logs/{log_name}")
        print("Stopping the remaining services.")
    except KeyboardInterrupt:
        print("\nStopping services...")
    finally:
        for p in procs:
            if p.poll() is None:
                p.terminate()
        for fh in handles:
            fh.close()


# Runs main() when this file is started directly.
if __name__ == "__main__":
    main()