
import requests
import pandas as pd
import json
import io
from pathlib import Path

BASE = "https://nsearchives.nseindia.com/content/equities/"

SOURCES = {
    "ASM": BASE + "List_of_securities_shortlisted_under_ASM.csv",
    "GSM": BASE + "gsm-latest.csv",
    "ESM": BASE + "esm-latest.csv"
}

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0",
    "Accept": "*/*"
})


def download_symbols(url):
    response = session.get(url, timeout=30)
    response.raise_for_status()

    df = pd.read_csv(io.BytesIO(response.content))
    df.columns = df.columns.str.strip().str.upper()

    if "SYMBOL" not in df.columns:
        raise ValueError("Invalid NSE surveillance file")

    symbols = set(
        df["SYMBOL"]
        .dropna()
        .astype(str)
        .str.strip()
        .str.upper()
    )

    if not symbols:
        raise ValueError("Empty surveillance list")

    return symbols


def apply_risk_filter():
    path = Path("stocks.json")
    data = json.loads(path.read_text())

    data["risk_screened"] = False
    data["risk_sources"] = {}
    data["risk_excluded"] = []

    blocked = set()
    failed = []

    for name, url in SOURCES.items():
        try:
            symbols = download_symbols(url)
            blocked.update(symbols)

            data["risk_sources"][name] = {
                "status": "downloaded",
                "count": len(symbols)
            }

            print(name, "Downloaded:", len(symbols))

        except Exception as error:
            failed.append(name)

            data["risk_sources"][name] = {
                "status": "failed",
                "error": str(error)
            }

            print(name, "FAILED:", error)

    for category in ["buy", "waiting"]:
        allowed = []

        for stock in data.get(category, []):
            symbol = stock["symbol"].strip().upper()

            if symbol in blocked:
                data["risk_excluded"].append(stock)
                print("Excluded:", symbol)
            else:
                allowed.append(stock)

        data[category] = allowed

    data["risk_screened"] = False
    data["surveillance_downloaded"] = not failed

    path.write_text(
        json.dumps(data, indent=2),
        encoding="utf-8"
    )

    print("Excluded:", len(data["risk_excluded"]))
    print("BUY:", len(data["buy"]))
    print("WAITING:", len(data["waiting"]))
    print("Failed sources:", failed)


if __name__ == "__main__":
    apply_risk_filter()
      
