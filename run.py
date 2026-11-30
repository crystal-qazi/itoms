"""Local development entry point for ITOMS.

BASE_DIR = Path(__file__).resolve().parent
ENV_FILE = BASE_DIR / ".env"

load_dotenv(dotenv_path=ENV_FILE, override=True)

from itoms import create_app

app = create_app()

if __name__ == "__main__":
    app.run()
