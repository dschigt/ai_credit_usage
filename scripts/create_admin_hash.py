"""Create ADMIN_EMAIL and ADMIN_PASSWORD_HASH environment lines."""

from __future__ import annotations

import getpass

from werkzeug.security import generate_password_hash


def main() -> None:
    email = input("Admin email: ").strip().lower()
    if not email:
        raise SystemExit("Email is required")
    password = getpass.getpass("Admin password: ")
    confirm = getpass.getpass("Confirm password: ")
    if password != confirm:
        raise SystemExit("Passwords do not match")
    print(f"ADMIN_EMAIL={email}")
    print(f"ADMIN_PASSWORD_HASH={generate_password_hash(password)}")
    print("DEMO_MODE=false")
    print("PERMANENT_SESSION_LIFETIME_DAYS=3650")


if __name__ == "__main__":
    main()
