# Database

Target database: MariaDB.

Target database user: `sa-creditspender`.

The password must be loaded from `/etc/ai_credit_usage.env`; never hardcode it
in Python, SQL, service files, scripts, tests, or documentation.

## Schema

The initial schema is stored in `database/schema.sql`.

Main tables:

- `tenants`: future multi-tenant boundary.
- `users`: login identities and roles.
- `sessions`: remember-me token metadata.
- `providers`: Codex and Claude.
- `usage_events`: immutable usage records.
- `credit_events`: reset, refill, and correction records.
- `credit_balances`: calculated current balances.
- `audit_log`: security and admin change history.

## Query Rules

- Use parameterized queries only.
- Keep database privileges minimal.
- Keep event tables append-oriented.
- Store manual corrections as `credit_events`, not direct balance edits.
- Recalculate balances from events when possible.

