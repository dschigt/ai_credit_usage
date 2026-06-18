# Raspberry Pi 4 Deployment

Production target:

- Directory: `/opt/ai_credit_usage`
- Port: `5009`
- Service: `/etc/systemd/system/ai_credit_usage.service`
- Environment: `/etc/ai_credit_usage.env`
- Database: MariaDB

## Steps

1. Copy or clone the project to `/opt/ai_credit_usage`.
2. Create a Python virtual environment in `/opt/ai_credit_usage/.venv`.
3. Install dependencies with `pip3 install -r requirements.txt`.
4. Create the MariaDB database and `sa-creditspender` user.
5. Load `database/schema.sql`.
6. Create `/etc/ai_credit_usage.env`.
7. Copy `service/ai_credit_usage.service` to `/etc/systemd/system/`.
8. Run `sudo systemctl daemon-reload`.
9. Run `sudo systemctl enable ai_credit_usage`.
10. Run `sudo systemctl start ai_credit_usage`.
11. Open UFW port `5009/tcp`.

The current development preview can run directly from the HAWK workspace before
the sudo-controlled production files are installed.


## HAWK One-Step Systemd Installer

From an existing HAWK shell, run:

```bash
cd /media/extHDD/python/ai_credit_usage
sudo .venv/bin/python scripts/install_hawk_systemd.py
```

The installer prompts for your dashboard admin email and password, writes
`/etc/ai_credit_usage.env`, installs `/etc/systemd/system/ai_credit_usage.service`,
creates `/opt/ai_credit_usage` as a symlink to the HAWK project directory, enables
the service, stops the old preview Gunicorn process, and starts systemd.

The preview HTTP deployment sets `SESSION_COOKIE_SECURE=false` because browsers
will not retain Secure cookies over `http://192.168.2.195:5009`. Switch it to
`true` after putting the dashboard behind HTTPS.
