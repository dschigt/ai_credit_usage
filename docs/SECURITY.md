# Security

## Required Controls

- CSRF tokens on POST forms.
- Secure, HTTP-only, SameSite cookies.
- Password hashes instead of plaintext passwords.
- Secrets loaded from `/etc/ai_credit_usage.env`.
- No secrets in Git.
- Parameterized MariaDB queries.
- Minimal MariaDB privileges.
- Gunicorn in production.
- UFW rule for port `5009`.
- Audit logging for future admin and manual credit corrections.

## Environment Variables

Required in production:

```text
SECRET_KEY=
DATABASE_HOST=localhost
DATABASE_PORT=3306
DATABASE_NAME=ai_credit_usage
DATABASE_USER=sa-creditspender
DATABASE_PASSWORD=
ADMIN_EMAIL=
ADMIN_PASSWORD_HASH=
SESSION_COOKIE_SECURE=true
REMEMBER_COOKIE_SECURE=true
DEMO_MODE=false
PERMANENT_SESSION_LIFETIME_DAYS=3650
```

`DEMO_MODE=true` is only acceptable for temporary previews.


## Creating Your Own Login

Generate environment lines on HAWK:

```bash
cd /media/extHDD/python/ai_credit_usage
.venv/bin/python scripts/create_admin_hash.py
```

Put the generated `ADMIN_EMAIL`, `ADMIN_PASSWORD_HASH`, `DEMO_MODE=false`, and
`PERMANENT_SESSION_LIFETIME_DAYS=3650` lines in `/etc/ai_credit_usage.env` for
systemd production, or in the project `.env` for the current preview deployment.
Restart Gunicorn after changing credentials.

Persistent sessions are permanent Flask sessions. The default lifetime is 3650
days, so the app does not intentionally force a 30-day login cycle. Browsers may
still clear cookies when the user removes website data, switches browser profile,
or uses private browsing.
