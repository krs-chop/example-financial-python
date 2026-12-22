import os
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(ROOT_DIR / ".env")


def _configured_path(value: str, base_dir: Path) -> Path:
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = base_dir / path
    return path.resolve()


DATA_DIR = _configured_path(os.getenv("DATA_DIR", "output/data"), ROOT_DIR)
CHARTS_DIR = _configured_path(os.getenv("CHARTS_DIR", "output/charts"), ROOT_DIR)
MARKET_DATA_FILE = _configured_path(
    os.getenv("MARKET_DATA_FILE", "market_data.json"), DATA_DIR
)
MACRO_DATA_FILE = _configured_path(
    os.getenv("MACRO_DATA_FILE", "macro_data.json"), DATA_DIR
)
MARKET_HISTORY_PERIOD = os.getenv("MARKET_HISTORY_PERIOD", "5y")
FRED_API_KEY = os.getenv("FRED_API_KEY")
