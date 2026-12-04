
import json
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from nse_data import load_history

MIN_PRICE = 100
MAX_PRICE = 1000
MIN_VOLUME = 200000
SMA_PERIOD = 50


def scan_stock(df):

    df = df.sort_values("date").copy()

    if len(df) < 51:
        return None

    df["sma50"] = df["close"].rolling(
        SMA_PERIOD
    ).mean()

    rows = df.to_dict("records")

    active = False
    reference_high = None
    setup_date = None
    signal = "NONE"

    for i in range(50, len(rows)):

        current = rows[i]
        previous = rows[i - 1]

        close = current["close"]
        sma = current["sma50"]

        signal = "NONE"

        if active:

            if close < sma:
                active = False
                reference_high = None
                setup_date = None

            elif close > reference_high and close > sma:
                signal = "BUY"
                active = False

            else:
                signal = "WAITING"

        elif (
            previous["close"] < previous["sma50"]
            and current["open"] <= sma
            and close > sma
        ):
            active = True
            reference_high = current["high"]
            setup_date = current["date"]
            signal = "WAITING"

    last = rows[-1]

    if last["low"] < MIN_PRICE:
        return None

    if last["high"] > MAX_PRICE:
        return None

    if last["volume"] < MIN_VOLUME:
        return None

    if signal not in ["BUY", "WAITING"]:
        return None

    return {
        "symbol": str(last["symbol"]),
        "isin": str(last["isin"]),
        "date": str(last["date"]),
        "close": round(float(last["close"]), 2),
        "low": float(last["low"]),
        "high": float(last["high"]),
        "volume": int(last["volume"]),
        "sma50": round(float(last["sma50"]), 2),
        "reference_high": (
            float(reference_high)
            if reference_high is not None
            else None
        ),
        "setup_date": setup_date,
        "signal": signal
    }


def run_scan():

    output = Path("stocks.json")

    result = {
        "date": None,
        "verified": False,
        "buy": [],
        "waiting": []
    }

    try:
        history = load_history(365)

        latest_date = history["date"].max()

        result["date"] = str(latest_date)
        result["source"] = "NSE Official Bhavcopy"

        total = 0

        for isin, group in history.groupby("isin"):

            if group["date"].max() != latest_date:
                continue

            total += 1

            stock = scan_stock(group)

            if stock is None:
                continue

            if stock["signal"] == "BUY":
                result["buy"].append(stock)

            elif stock["signal"] == "WAITING":
                result["waiting"].append(stock)

        result["buy"].sort(
            key=lambda x: x["volume"],
            reverse=True
        )

        result["waiting"].sort(
            key=lambda x: x["volume"],
            reverse=True
        )

        result["total_scanned"] = total

        result["risk_screened"] = False

        result["verified"] = False

        print("NSE DATA SCAN COMPLETED")
        print("Latest date:", latest_date)
        print("Total scanned:", total)
        print("BUY candidates:", len(result["buy"]))
        print("Waiting:", len(result["waiting"]))
        print("Risk verification pending")

        for stock in result["buy"]:
            print(
                stock["symbol"],
                stock["close"],
                stock["volume"]
            )

    except Exception as error:
        result["error"] = str(error)
        output.write_text(
            json.dumps(result, indent=2),
            encoding="utf-8"
        )
        raise

    output.write_text(
        json.dumps(result, indent=2),
        encoding="utf-8"
    )


if __name__ == "__main__":
    run_scan()
    
