# ai_credit_usage

Secure Flask dashboard for tracking Codex and Claude credit usage per hour, day,
and week, including remaining credits and reset/refill/correction events.

Production target:

- App directory: `/opt/ai_credit_usage`
- Environment file: `/etc/ai_credit_usage.env`
- Service file: `/etc/systemd/system/ai_credit_usage.service`
- Port: `5009`
- Database: MariaDB

See `docs/` for the architecture, deployment, security, and roadmap notes.

