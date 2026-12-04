
import requests
import io
import zipfile
import pandas as pd
import time

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0"
})

def download_bhavcopy(day):
    stamp = day.strftime("%Y%m%d")

    url = (
        "https://nsearchives.nseindia.com/"
        "content/cm/"
        f"BhavCopy_NSE_CM_0_0_0_{stamp}_F_0000.csv.zip"
    )

    response = session.get(url, timeout=30)

    if response.status_code == 404:
        return None

    response.raise_for_status()

    with zipfile.ZipFile(
        io.BytesIO(response.content)
    ) as archive:
        files = [
            n for n in archive.namelist()
            if n.lower().endswith(".csv")
        ]

        if len(files) != 1:
            raise ValueError("Invalid NSE archive")

        with archive.open(files[0]) as file:
            df = pd.read_csv(file)

    required = [
        "TradDt", "TckrSymb", "SctySrs",
        "ISIN", "OpnPric", "HghPric",
        "LwPric", "ClsPric", "TtlTradgVol"
    ]

    df = df[required].copy()

    df = df[
        df["SctySrs"].astype(str).str.strip() == "EQ"
    ]

    df = df.rename(columns={
        "TradDt": "date",
        "TckrSymb": "symbol",
        "ISIN": "isin",
        "OpnPric": "open",
        "HghPric": "high",
        "LwPric": "low",
        "ClsPric": "close",
        "TtlTradgVol": "volume"
    })

    df["date"] = pd.to_datetime(
        df["date"], errors="raise"
    ).dt.strftime("%Y-%m-%d")

    if not df["date"].eq(
        day.strftime("%Y-%m-%d")
    ).all():
        raise ValueError("Incorrect trading date")

    for col in [
        "open", "high", "low",
        "close", "volume"
    ]:
        df[col] = pd.to_numeric(
            df[col], errors="coerce"
        )

    df = df.dropna()

    df = df[
        (df["open"] > 0) &
        (df["close"] > 0) &
        (df["low"] > 0) &
        (df["high"] >= df["low"]) &
        (df["volume"] > 0)
    ]

    return df


def load_history(days=365):
    now = datetime.now(
        ZoneInfo("Asia/Kolkata")
    )

    today = now.date()

    if (now.hour, now.minute) < (16, 30):
        today -= timedelta(days=1)

    frames = []

    for offset in range(days):
        day = today - timedelta(days=offset)

        if day.weekday() >= 5:
            continue

        data = download_bhavcopy(day)

        if data is not None and not data.empty:
            frames.append(data)
            print(day, "Rows:", len(data))

        time.sleep(1)

    if len(frames) < 51:
        raise RuntimeError(
            "Insufficient NSE historical data"
        )

    history = pd.concat(
        frames, ignore_index=True
    )

    history = history.drop_duplicates(
        subset=["isin", "date"]
    )

    return history.sort_values(
        ["isin", "date"]
    )


if __name__ == "__main__":
    history = load_history()

    print("Historical data connection successful")
    print("Trading days:", history["date"].nunique())
    print("Total securities:", history["isin"].nunique())
    print("Latest trading date:", history["date"].max())
    
