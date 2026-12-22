import json
from pathlib import Path

import pandas as pd
import requests
import yfinance as yf

from app.config import (
    DATA_DIR,
    FRED_API_KEY,
    MACRO_DATA_FILE,
    MARKET_DATA_FILE,
    MARKET_HISTORY_PERIOD,
)

CBOE_HISTORY_URLS = {
    "VIX": "https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv",
    "OVX": "https://cdn.cboe.com/api/global/us_indices/daily_prices/OVX_History.csv",
}
ADJUSTED_CLOSE_SYMBOLS = {
    "SPY",
    "QQQ",
    "ARKK",
    "SCHD",
    "JEPQ",
    "VIIIX",
    "VTSNX",
    "VITAX",
}


def _normalize_frame(frame: pd.DataFrame) -> pd.DataFrame:
    if frame.empty:
        raise ValueError("The data provider returned no observations")

    frame = frame.reset_index()
    frame.columns = [str(column).lower() for column in frame.columns]
    date_column = "date" if "date" in frame.columns else "datetime"
    if date_column not in frame.columns or "close" not in frame.columns:
        raise ValueError(f"Unexpected data columns: {list(frame.columns)}")

    frame["date"] = pd.to_datetime(frame[date_column], errors="coerce", utc=True)
    frame["date"] = frame["date"].dt.tz_convert(None)
    frame["close"] = pd.to_numeric(frame["close"], errors="coerce")
    frame = frame.dropna(subset=["date", "close"]).sort_values("date")
    if frame.empty:
        raise ValueError("The data provider returned no valid date/close observations")
    return frame[["date", "close"]].reset_index(drop=True)


def fetch_yahoo_series(symbol: str) -> pd.DataFrame:
    history = yf.Ticker(symbol).history(
        period=MARKET_HISTORY_PERIOD,
        auto_adjust=symbol in ADJUSTED_CLOSE_SYMBOLS,
    )
    return _normalize_frame(history)


def fetch_cboe_series(name: str, url: str) -> pd.DataFrame:
    frame = pd.read_csv(url)
    frame.columns = [str(column).upper() for column in frame.columns]
    value_column = "CLOSE" if "CLOSE" in frame.columns else name
    if "DATE" not in frame.columns or value_column not in frame.columns:
        raise ValueError(
            f"Unexpected {name} CSV columns: {list(frame.columns)}"
        )

    normalized = pd.DataFrame(
        {
            "date": pd.to_datetime(frame["DATE"], errors="coerce", utc=True)
            .dt.tz_convert(None),
            "close": pd.to_numeric(frame[value_column], errors="coerce"),
        }
    )
    normalized = normalized.dropna(subset=["date", "close"]).sort_values("date")
    if normalized.empty:
        raise ValueError(f"The CBOE provider returned no valid {name} observations")
    return normalized.reset_index(drop=True)


def fetch_fred_series(series_id: str) -> pd.DataFrame:
    if not FRED_API_KEY:
        return pd.DataFrame(columns=["date", "close"])

    response = requests.get(
        "https://api.stlouisfed.org/fred/series/observations",
        params={
            "series_id": series_id,
            "api_key": FRED_API_KEY,
            "file_type": "json",
            "sort_order": "asc",
            "observation_start": "2010-01-01",
        },
        timeout=30,
    )
    response.raise_for_status()
    observations = response.json().get("observations", [])
    frame = pd.DataFrame(
        [
            {"date": item["date"], "close": item["value"]}
            for item in observations
            if item.get("value") not in (None, ".")
        ]
    )
    if frame.empty:
        return pd.DataFrame(columns=["date", "close"])
    return _normalize_frame(frame)


def fetch_spy_dividend_yield() -> pd.DataFrame:
    history = yf.Ticker("SPY").history(period="2y", auto_adjust=False)
    if history.empty or "Dividends" not in history.columns:
        return pd.DataFrame(columns=["date", "close"])

    history = history.copy()
    history.index = pd.to_datetime(history.index, errors="coerce", utc=True)
    history.index = history.index.tz_convert(None)
    history = history.dropna(subset=["Close"])
    latest_close = float(history["Close"].iloc[-1])
    if latest_close <= 0:
        return pd.DataFrame(columns=["date", "close"])

    cutoff = pd.Timestamp.now(tz="UTC").tz_localize(None) - pd.Timedelta(days=365)
    trailing_dividends = float(
        history.loc[history.index >= cutoff, "Dividends"].fillna(0).sum()
    )
    if trailing_dividends <= 0:
        return pd.DataFrame(columns=["date", "close"])

    return pd.DataFrame(
        [
            {
                "date": pd.Timestamp.now(tz="UTC").tz_localize(None).normalize(),
                "close": trailing_dividends / latest_close * 100,
            }
        ]
    )


def _write_json(path: Path, series: dict[str, pd.DataFrame]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        name: [
            {"date": row.date.isoformat(), "close": float(row.close)}
            for row in frame.itertuples(index=False)
        ]
        for name, frame in series.items()
    }
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def fetch_all_data() -> tuple[dict[str, pd.DataFrame], dict[str, pd.DataFrame]]:
    market_data = {
        "SPY": fetch_yahoo_series("SPY"),
        "QQQ": fetch_yahoo_series("QQQ"),
        "ARKK": fetch_yahoo_series("ARKK"),
        "SCHD": fetch_yahoo_series("SCHD"),
        "JEPQ": fetch_yahoo_series("JEPQ"),
        "VIIIX": fetch_yahoo_series("VIIIX"),
        "VTSNX": fetch_yahoo_series("VTSNX"),
        "VITAX": fetch_yahoo_series("VITAX"),
        "VIX": fetch_cboe_series("VIX", CBOE_HISTORY_URLS["VIX"]),
        "MOVE": fetch_yahoo_series("^MOVE"),
        "TNX": fetch_yahoo_series("^TNX"),
        "OVX": fetch_cboe_series("OVX", CBOE_HISTORY_URLS["OVX"]),
    }
    macro_data = {
        "OBMMIVA30YF": fetch_fred_series("OBMMIVA30YF"),
        "SPDIVY": fetch_spy_dividend_yield(),
        "DGS10": fetch_fred_series("DGS10"),
    }

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    _write_json(MARKET_DATA_FILE, market_data)
    _write_json(MACRO_DATA_FILE, macro_data)
    return market_data, macro_data


if __name__ == "__main__":
    fetch_all_data()
    if not FRED_API_KEY:
        print("FRED_API_KEY is unset; FRED-dependent charts will show unavailable data.")
    print(f"Market data saved to {MARKET_DATA_FILE}")
    print(f"Macro data saved to {MACRO_DATA_FILE}")
