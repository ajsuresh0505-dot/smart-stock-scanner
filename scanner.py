
import json
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path

SMA_PERIOD = 50
MIN_PRICE = 100
MAX_PRICE = 1000
MIN_VOLUME = 200000

def scan_stock(candles):
    candles = sorted(candles, key=lambda x: x["date"])

    if len(candles) < 51:
        return None

    closes = [float(c["close"]) for c in candles]

    sma = [
        sum(closes[i-49:i+1]) / 50 if i >= 49 else None
        for i in range(len(closes))
    ]

    active = False
    reference_high = None
    signal = "NONE"

    for i in range(50, len(candles)):
        candle = candles[i]
        close = closes[i]
        previous_close = closes[i-1]
        signal = "NONE"

        if active:
            if close < sma[i]:
                active = False
                reference_high = None

            elif close > reference_high and close > sma[i]:
                signal = "BUY"
                active = False
                reference_high = None

            else:
                signal = "WAITING"

        elif (
            previous_close < sma[i-1]
            and close > sma[i]
            and float(candle["open"]) <= sma[i]
        ):
            active = True
            reference_high = float(candle["high"])
            signal = "WAITING"

    latest = candles[-1]

    if float(latest["low"]) < MIN_PRICE:
        return None

    if float(latest["high"]) > MAX_PRICE:
        return None

    if int(latest["volume"]) < MIN_VOLUME:
        return None

    return {
        "close": float(latest["close"]),
        "volume": int(latest["volume"]),
        "sma50": round(sma[-1], 2),
        "reference_high": reference_high,
        "signal": signal
    }


def run_scan():
    result = {
        "date": datetime.now(
            ZoneInfo("Asia/Kolkata")
        ).strftime("%Y-%m-%d"),
        "verified": False,
        "buy": [],
        "waiting": []
    }

    output = Path("stocks.json")

    output.write_text(
        json.dumps(result, indent=2),
        encoding="utf-8"
    )

    print("Scanner engine ready.")
    print("Official NSE data connection required.")
    print("No unverified signals published.")


if __name__ == "__main__":
    run_scan()
  
