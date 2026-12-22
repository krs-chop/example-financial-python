import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from app.config import CHARTS_DIR, MACRO_DATA_FILE, MARKET_DATA_FILE

LOOKBACK_DAYS = 252
REQUIRED_MARKET_SERIES = ("SPY", "QQQ", "ARKK", "VIX", "MOVE", "TNX", "OVX")


def _load_series(path: Path) -> dict[str, pd.DataFrame]:
    with path.open(encoding="utf-8") as data_file:
        payload = json.load(data_file)
    if not isinstance(payload, dict):
        raise ValueError(f"Expected a JSON object in {path}")

    series = {}
    for name, rows in payload.items():
        frame = pd.DataFrame(rows, columns=["date", "close"])
        if not frame.empty:
            frame["date"] = pd.to_datetime(frame["date"], errors="coerce", utc=True)
            frame["date"] = frame["date"].dt.tz_convert(None)
            frame["close"] = pd.to_numeric(frame["close"], errors="coerce")
            frame = frame.dropna(subset=["date", "close"]).sort_values("date")
        series[name] = frame.reset_index(drop=True)
    return series


def _trim(frame: pd.DataFrame) -> pd.DataFrame:
    if frame.empty:
        raise ValueError("Cannot create a chart from an empty market series")
    return frame.tail(LOOKBACK_DAYS)


def _save(fig: plt.Figure, name: str) -> None:
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(CHARTS_DIR / f"{name}.png", bbox_inches="tight")
    plt.close(fig)


def _add_regime_label(ax: plt.Axes, label: str, color: str) -> None:
    ax.text(
        0.01,
        0.95,
        f"Current: {label}",
        transform=ax.transAxes,
        fontsize=10,
        verticalalignment="top",
        bbox={"boxstyle": "round", "facecolor": color, "alpha": 0.2},
    )


def _chart_price_average(
    data: dict[str, pd.DataFrame],
    ticker: str,
    window: int,
    filename: str,
) -> None:
    frame = _trim(data[ticker].copy())
    frame["average"] = frame["close"].rolling(window).mean()
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(frame["date"], frame["close"], label=ticker, color="blue")
    ax.plot(frame["date"], frame["average"], label=f"{window}-day MA", color="orange")
    ax.fill_between(
        frame["date"],
        frame["close"],
        frame["average"],
        where=frame["close"] < frame["average"],
        color="red",
        alpha=0.2,
    )
    ax.set_title(f"{ticker} vs {window}-Day Moving Average")
    ax.legend()
    _save(fig, filename)


def chart_spy(data: dict[str, pd.DataFrame]) -> None:
    _chart_price_average(data, "SPY", 200, "spy")


def chart_qqq(data: dict[str, pd.DataFrame]) -> None:
    _chart_price_average(data, "QQQ", 100, "qqq")


def chart_arkk(data: dict[str, pd.DataFrame]) -> None:
    frame = _trim(data["ARKK"].copy())
    frame["pct_3mo"] = frame["close"].pct_change(63) * 100
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(frame["date"], frame["pct_3mo"], color="purple")
    ax.axhline(-15, linestyle="--", color="black")
    ax.fill_between(
        frame["date"],
        frame["pct_3mo"],
        -15,
        where=frame["pct_3mo"] <= -15,
        color="red",
        alpha=0.3,
    )
    ax.set_title("ARKK 3-Month % Change")
    _save(fig, "arkk")


def _chart_index_regime(
    data: dict[str, pd.DataFrame],
    ticker: str,
    title: str,
    filename: str,
    low: float,
    high: float,
    low_label: str,
    high_label: str,
    line: float,
) -> None:
    frame = _trim(data[ticker].copy())
    latest = float(frame["close"].iloc[-1])
    if latest < low:
        label, color = low_label, "green"
    elif latest > high:
        label, color = high_label, "red"
    else:
        label, color = "Neutral" if ticker == "VIX" else "Elevated", "yellow"

    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(frame["date"], frame["close"], color="black")
    ax.axhspan(0, low, color="green", alpha=0.1)
    ax.axhspan(high, max(high, float(frame["close"].max())), color="red", alpha=0.1)
    ax.axhline(line, linestyle="--", color="black")
    _add_regime_label(ax, label, color)
    ax.set_title(title)
    _save(fig, filename)


def chart_vix(data: dict[str, pd.DataFrame]) -> None:
    _chart_index_regime(
        data, "VIX", "VIX Regime", "vix", 20, 25, "Calm", "Stress", 20
    )


def chart_move(data: dict[str, pd.DataFrame]) -> None:
    frame = _trim(data["MOVE"].copy())
    frame["ma50"] = frame["close"].rolling(50).mean()
    latest = float(frame["close"].iloc[-1])
    if latest < 60:
        label, color = "Highly Stable", "green"
    elif latest >= 100:
        label, color = "Aggressive Volatility", "red"
    else:
        label, color = "Elevated", "yellow"

    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(frame["date"], frame["close"], label="MOVE", color="black")
    ax.plot(frame["date"], frame["ma50"], label="50MA", color="orange")
    ax.axhspan(0, 60, color="green", alpha=0.1)
    ax.axhspan(100, max(140, float(frame["close"].max())), color="red", alpha=0.1)
    ax.axhline(60, linestyle="--", color="black", linewidth=1)
    ax.axhline(100, linestyle="--", color="black", linewidth=1)
    ax.fill_between(
        frame["date"],
        frame["close"],
        frame["ma50"],
        where=frame["close"] > frame["ma50"],
        color="red",
        alpha=0.2,
    )
    _add_regime_label(ax, label, color)
    ax.set_title("MOVE Regime + 50-Day Moving Average")
    ax.legend()
    _save(fig, "move")


def chart_tnx(data: dict[str, pd.DataFrame]) -> None:
    frame = _trim(data["TNX"].copy())
    latest = float(frame["close"].iloc[-1])
    if latest < 3:
        label, color = "Supportive", "green"
    elif latest > 4:
        label, color = "Restrictive", "red"
    else:
        label, color = "Neutral", "yellow"

    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(frame["date"], frame["close"], color="blue")
    ax.axhspan(0, 3, color="green", alpha=0.1)
    ax.axhspan(4, max(4, float(frame["close"].max())), color="red", alpha=0.1)
    ax.axhline(3.5, linestyle="--", color="black")
    _add_regime_label(ax, label, color)
    ax.set_title("10-Year Treasury Yield Regime")
    _save(fig, "tnx")


def chart_ovx(data: dict[str, pd.DataFrame]) -> None:
    _chart_index_regime(
        data,
        "OVX",
        "Oil Volatility (OVX) Regime",
        "ovx",
        60,
        90,
        "Low Vol",
        "Extreme Stress",
        78,
    )


def chart_mortgage(macro_data: dict[str, pd.DataFrame]) -> None:
    frame = macro_data.get("OBMMIVA30YF", pd.DataFrame()).copy()
    fig, ax = plt.subplots(figsize=(10, 4))
    if frame.empty:
        ax.text(0.5, 0.5, "Mortgage data unavailable", ha="center", va="center")
        ax.set_title("VA 30-Year Fixed Mortgage Rate (FRED)")
        _save(fig, "mortgage")
        return

    frame = frame.tail(60).copy()
    frame["sma"] = frame["close"].rolling(12).mean()
    latest_sma = frame["sma"].iloc[-1]
    if pd.notna(latest_sma) and frame["close"].iloc[-1] > latest_sma:
        label, color = "Above SMA (upward pressure)", "red"
    elif pd.notna(latest_sma):
        label, color = "Below SMA (easing)", "green"
    else:
        label, color = "SMA warming up", "yellow"

    ax.plot(frame["date"], frame["close"], label="VA Mortgage Rate", color="purple")
    ax.plot(frame["date"], frame["sma"], label="12-Week SMA", color="orange")
    ax.fill_between(
        frame["date"],
        frame["close"],
        frame["sma"],
        where=frame["sma"].notna() & (frame["close"] > frame["sma"]),
        interpolate=True,
        color="red",
        alpha=0.25,
    )
    _add_regime_label(ax, label, color)
    ax.set_title("VA 30-Year Fixed Mortgage Rate (FRED) vs Simple Moving Average (SMA)")
    ax.legend()
    _save(fig, "mortgage")


def chart_income_spread(macro_data: dict[str, pd.DataFrame]) -> None:
    dividend_yield = macro_data.get("SPDIVY", pd.DataFrame()).copy()
    treasury_yield = macro_data.get("DGS10", pd.DataFrame()).copy()
    fig, ax = plt.subplots(figsize=(10, 4))

    if treasury_yield.empty:
        ax.text(0.5, 0.5, "10Y yield data unavailable", ha="center", va="center")
        ax.set_title("Income Spread: S&P Dividend Yield - 10Y Treasury")
        _save(fig, "income_spread")
        return
    if dividend_yield.empty:
        ax.text(0.5, 0.5, "Dividend yield data unavailable", ha="center", va="center")
        ax.set_title("Income Spread: S&P Dividend Yield - 10Y Treasury")
        _save(fig, "income_spread")
        return

    treasury_yield = treasury_yield.tail(LOOKBACK_DAYS)
    merged = dividend_yield.merge(
        treasury_yield,
        on="date",
        how="inner",
        suffixes=("_dy", "_10y"),
    ).sort_values("date")
    if not merged.empty:
        merged = merged.tail(LOOKBACK_DAYS)
        spread = merged["close_dy"] - merged["close_10y"]
        dates = merged["date"]
        label_line = "SPDIVY - DGS10"
    else:
        latest_yield = float(dividend_yield["close"].iloc[-1])
        dates = treasury_yield["date"]
        spread = latest_yield - treasury_yield["close"]
        label_line = f"Latest SPDIVY ({latest_yield:.2f}%) - DGS10"

    latest_spread = float(spread.iloc[-1])
    if latest_spread > 0:
        label, color = "Equity income > 10Y", "green"
    elif latest_spread < 0:
        label, color = "10Y yield > equity income", "red"
    else:
        label, color = "Parity", "yellow"

    ax.plot(dates, spread, color="teal", linewidth=2, label=label_line)
    ax.axhline(0, linestyle="--", color="black", linewidth=1)
    ax.fill_between(dates, spread, 0, where=spread > 0, color="green", alpha=0.15)
    ax.fill_between(dates, spread, 0, where=spread < 0, color="red", alpha=0.15)
    _add_regime_label(ax, label, color)
    ax.set_title("Income Spread: S&P Dividend Yield - 10Y Treasury")
    ax.legend()
    _save(fig, "income_spread")


def generate_all_charts(
    data: dict[str, pd.DataFrame],
    macro_data: dict[str, pd.DataFrame] | None = None,
) -> None:
    missing = [name for name in REQUIRED_MARKET_SERIES if name not in data or data[name].empty]
    if missing:
        raise ValueError(f"Missing required market series: {', '.join(missing)}")
    macro_data = macro_data or {}

    chart_spy(data)
    chart_qqq(data)
    chart_arkk(data)
    chart_vix(data)
    chart_move(data)
    chart_tnx(data)
    chart_ovx(data)
    chart_mortgage(macro_data)
    chart_income_spread(macro_data)


def generate_from_saved_data() -> None:
    market_data = _load_series(MARKET_DATA_FILE)
    macro_data = _load_series(MACRO_DATA_FILE) if MACRO_DATA_FILE.exists() else {}
    generate_all_charts(market_data, macro_data)
    print(f"Charts saved to {CHARTS_DIR}")


if __name__ == "__main__":
    generate_from_saved_data()
