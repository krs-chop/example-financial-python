from app.config import (
    CHARTS_DIR,
    FRED_API_KEY,
    MACRO_DATA_FILE,
    MARKET_DATA_FILE,
)
from app.fetch_data import fetch_all_data
from app.generate_charts import generate_all_charts


def main() -> None:
    print("Fetching market and macro data...")
    market_data, macro_data = fetch_all_data()
    print("Generating all nine charts...")
    generate_all_charts(market_data, macro_data)
    if not FRED_API_KEY:
        print("FRED_API_KEY is unset; FRED-dependent charts show unavailable data.")
    print(f"Market data saved to {MARKET_DATA_FILE}")
    print(f"Macro data saved to {MACRO_DATA_FILE}")
    print(f"Charts saved to {CHARTS_DIR}")


if __name__ == "__main__":
    main()
