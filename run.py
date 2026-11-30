"""Local development entry point for ITOMS.

Loads the repository-root .env settings before importing application
configuration, then starts the Flask development server.

Run from the repository root with:

    python run.py
"""

from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
ENV_FILE = BASE_DIR / ".env"

# Config reads environment-backed settings at import time, so load the
# exact repository-root .env file before importing the application factory.
load_dotenv(dotenv_path=ENV_FILE, override=True)

from itoms import create_app  # noqa: E402

app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
