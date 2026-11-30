"""Local development entry point for ITOMS.

Loads repository-root .env settings before importing the application
configuration, then starts the Flask development server.

Run from the repository root with:

    python run.py
"""

from dotenv import load_dotenv

# Load local development settings before importing itoms.config, because
# Config reads its environment-backed values when the module is imported.
load_dotenv()

from itoms import create_app  # noqa: E402

app = create_app()


if __name__ == "__main__":
    app.run()
