
import requests
import io
import zipfile
import pandas as pd
from datetime import date

def download_bhavcopy(day):
    stamp = day.strftime("%Y%m%d")

    url = (
        "https://nsearchives.nseindia.com/"
        "content/cm/"
        f"BhavCopy_NSE_CM_0_0_0_{stamp}_F_0000.csv.zip"
    )

    response = requests.get(
        url,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )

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
            return pd.read_csv(file)


if __name__ == "__main__":
    data = download_bhavcopy(date(2026, 12, 3))
    print("NSE connection successful")
    print("Total rows:", len(data))
    print("Columns:", list(data.columns))
  
