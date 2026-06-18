# Architecture

`ai_credit_usage` is a Flask and Gunicorn web application that tracks Codex
and Claude credit usage by hour, day, and week.

## Runtime

```mermaid
flowchart TB
    Browser["Browser / PWA"] --> Gunicorn["Gunicorn :5009"]
    Gunicorn --> Flask["Flask app factory"]
    Flask --> Auth["Auth blueprint"]
    Flask --> Dashboard["Dashboard blueprint"]
    Dashboard --> Services["execution services"]
    Services --> Database["MariaDB"]
    Services --> Agents["agents package"]
```

## Module Boundaries

- `dashboard/`: Flask app factory, auth routes, dashboard routes, CSRF helpers.
- `execution/`: business logic for usage, credits, aggregation, and summaries.
- `database/`: MariaDB connection helpers and SQL schema.
- `agents/`: provider collectors, normalizers, validators, and reconciler modules.
- `monitoring/`: health, diagnostics, and production observability helpers.
- `static/` and `templates/`: browser UI, PWA files, CSS, and JavaScript.
- `service/`: systemd service template.

The application uses one systemd service. Agents should run as in-process
commands or admin-triggered tasks until a future architecture revision is
approved.

