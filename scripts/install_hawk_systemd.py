#!/usr/bin/env python3
"""Install ai_credit_usage as a HAWK systemd service.

Run from HAWK with sudo:

    cd /media/extHDD/python/ai_credit_usage
    sudo .venv/bin/python scripts/install_hawk_systemd.py
"""

from __future__ import annotations

import getpass
import os
import secrets
import subprocess
from pathlib import Path

from werkzeug.security import generate_password_hash

PROJECT_DIR = Path("/media/extHDD/python/ai_credit_usage")
OPT_LINK = Path("/opt/ai_credit_usage")
ENV_FILE = Path("/etc/ai_credit_usage.env")
SERVICE_FILE = Path("/etc/systemd/system/ai_credit_usage.service")
SERVICE_NAME = "ai_credit_usage.service"


def main() -> None:
    require_root()
    require_project()
    email, password_hash = prompt_credentials()
    install_opt_link()
    install_env(email, password_hash)
    install_service()
    restart_service()
    print("\nInstalled ai_credit_usage as a HAWK systemd service.")
    print("Environment: /etc/ai_credit_usage.env")
    print("Service:     /etc/systemd/system/ai_credit_usage.service")
    print("URL:         http://192.168.2.195:5009/")


def require_root() -> None:
    if os.geteuid() != 0:
        raise SystemExit("Run this installer with sudo.")


def require_project() -> None:
    if not (PROJECT_DIR / "wsgi.py").exists():
        raise SystemExit(f"Project not found at {PROJECT_DIR}")
    if not (PROJECT_DIR / ".venv/bin/gunicorn").exists():
        raise SystemExit("Project venv/gunicorn not found. Expected .venv/bin/gunicorn.")


def prompt_credentials() -> tuple[str, str]:
    print("Create the dashboard admin login. Existing /etc env will be replaced.")
    email = input("Admin email: ").strip().lower()
    if not email:
        raise SystemExit("Email is required.")
    password = getpass.getpass("Admin password: ")
    confirm = getpass.getpass("Confirm password: ")
    if password != confirm:
        raise SystemExit("Passwords do not match.")
    if len(password) < 12:
        raise SystemExit("Use at least 12 characters for the admin password.")
    return email, generate_password_hash(password)


def install_opt_link() -> None:
    if OPT_LINK.is_symlink() and OPT_LINK.resolve() == PROJECT_DIR:
        return
    if OPT_LINK.exists() or OPT_LINK.is_symlink():
        raise SystemExit(f"{OPT_LINK} already exists and is not the expected symlink.")
    OPT_LINK.symlink_to(PROJECT_DIR, target_is_directory=True)


def install_env(email: str, password_hash: str) -> None:
    content = f"""SECRET_KEY={secrets.token_urlsafe(48)}
DATABASE_HOST=localhost
DATABASE_PORT=3306
DATABASE_NAME=ai_credit_usage
DATABASE_USER=sa-creditspender
DATABASE_PASSWORD=
ADMIN_EMAIL={email}
ADMIN_PASSWORD_HASH={password_hash}
SESSION_COOKIE_SECURE=false
REMEMBER_COOKIE_SECURE=false
DEMO_MODE=false
PERMANENT_SESSION_LIFETIME_DAYS=3650
"""
    ENV_FILE.write_text(content, encoding="utf-8")
    os.chown(ENV_FILE, 0, gid_for_user("schigtde"))
    ENV_FILE.chmod(0o640)


def install_service() -> None:
    content = f"""[Unit]
Description=AI Credit Usage dashboard
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=schigtde
Group=schigtde
WorkingDirectory={OPT_LINK}
EnvironmentFile={ENV_FILE}
ExecStart={OPT_LINK}/.venv/bin/gunicorn --workers 2 --bind 0.0.0.0:5009 wsgi:app
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
"""
    SERVICE_FILE.write_text(content, encoding="utf-8")
    SERVICE_FILE.chmod(0o644)


def restart_service() -> None:
    run(["systemctl", "daemon-reload"])
    run(["systemctl", "enable", SERVICE_NAME])
    run(["systemctl", "stop", SERVICE_NAME], check=False)
    # Stop the old manual preview gunicorn if it is still holding port 5009.
    run(["pkill", "-f", "ai_credit_usage/.venv/bin/python .venv/bin/gunicorn"], check=False)
    run(["systemctl", "start", SERVICE_NAME])
    run(["systemctl", "--no-pager", "--full", "status", SERVICE_NAME], check=False)


def gid_for_user(user: str) -> int:
    import pwd

    return pwd.getpwnam(user).pw_gid


def run(command: list[str], check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, text=True, check=check)


if __name__ == "__main__":
    main()
