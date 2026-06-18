"""Create a password hash for ADMIN_PASSWORD_HASH."""

from __future__ import annotations

import getpass

from werkzeug.security import generate_password_hash


def main() -> None:
    password = getpass.getpass("Admin password: ")
    confirm = getpass.getpass("Confirm password: ")
    if password != confirm:
        raise SystemExit("Passwords do not match")
    print(generate_password_hash(password))


if __name__ == "__main__":
    main()

