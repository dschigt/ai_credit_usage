# Roadmap

## Phase 1: Foundation

- Create mandatory structure.
- Add documentation.
- Add Flask app factory.
- Add health endpoint.
- Add login shell, CSRF, secure cookie settings.

## Phase 2: Data Model

- Install MariaDB schema.
- Add repository layer.
- Add usage and credit event write paths.
- Add parameterized aggregation queries.

## Phase 3: Dashboard

- Replace fixture data with MariaDB-backed summaries.
- Add hourly, daily, and weekly views.
- Add remaining credits and extra credit event timelines.
- Add iPhone, tablet, and laptop QA.

## Phase 4: Production

- Install `/opt/ai_credit_usage`.
- Install `/etc/ai_credit_usage.env`.
- Install exactly one systemd service.
- Configure UFW and optional reverse proxy.

## Phase 5: Admin Readiness

- Add user management.
- Add tenant management.
- Add audit review.
- Add backup and restore scripts.

