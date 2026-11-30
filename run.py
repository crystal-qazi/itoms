"""Local development entry point for ITOMS.

Run from the repository root with:

    python run.py
"""

from itoms import create_app

app = create_app()


if __name__ == "__main__":
    app.run()
