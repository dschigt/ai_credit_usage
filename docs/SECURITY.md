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
```

`DEMO_MODE=true` is only acceptable for temporary previews.

