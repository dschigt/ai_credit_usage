# AI Context

This project is a secure production-ready dashboard for tracking Codex and
Claude credit usage.

The user approved:

- Project name: `ai_credit_usage`
- Work on HAWK through SSH
- Production port: `5009`
- Production target directory: `/opt/ai_credit_usage`

Important constraints:

- Use exactly one systemd service file.
- Store the `.env` file at `/etc/ai_credit_usage.env`.
- Never hardcode database passwords or app secrets.
- Keep the mandatory directory structure.
- Keep code modular; do not create a giant `app.py`.
- Use Git and feature branches for meaningful work.

The first preview may use safe fixture data while MariaDB credentials and sudo
deployment steps are completed.

