"""Gunicorn entrypoint for ai_credit_usage."""

from dashboard import create_app

app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5009)

