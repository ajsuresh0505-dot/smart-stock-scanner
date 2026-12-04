
import json
from pathlib import Path
from nse_data import load_history


def analyze_stock(df):
    df = df.sort_values("date").tail(60)

    if len(df) < 30:
        return {
            "risk_status": "UNVERIFIED",
            "risk_score": None,
            "risk_reasons": ["Insufficient history"]
        }

    close = df["close"]
    volume = df["volume"]

    score = 0
    reasons = []

    change_5d = (
        close.iloc[-1] / close.iloc[-6] - 1
    ) * 100

    change_20d = (
        close.iloc[-1] / close.iloc[-21] - 1
    ) * 100

    avg_volume = volume.iloc[-21:-1].mean()

    volume_ratio = (
        volume.iloc[-1] / avg_volume
        if avg_volume > 0 else 0
    )

    avg_turnover = (
        close.iloc[-20:] *
        volume.iloc[-20:]
    ).mean()

    if change_5d > 25:
        score += 25
        reasons.append("Rapid 5-day price rise")

    if change_20d > 60:
        score += 25
        reasons.append("Rapid 20-day price rise")

    if volume_ratio > 5:
        score += 20
        reasons.append("Abnormal volume spike")

    if avg_turnover < 50000000:
        score += 20
        reasons.append("Low average traded value")

    if change_5d < -20:
        score += 20
        reasons.append("Sharp price decline")

    score = min(score, 100)

    if score >= 50:
        status = "HIGH ALERT"
    elif score >= 20:
        status = "CAUTION"
    else:
        status = "NO TECHNICAL ALERT"

    return {
        "risk_status": status,
        "risk_score": score,
        "risk_reasons": reasons,
        "change_5d": round(float(change_5d), 2),
        "change_20d": round(float(change_20d), 2),
        "volume_ratio": round(float(volume_ratio), 2),
        "avg_turnover_cr": round(
            float(avg_turnover) / 10000000, 2
        ),
        "fundamental_verified": False
    }


def run_analysis():
    path = Path("stocks.json")
    data = json.loads(path.read_text())

    history = load_history(100)

    groups = {
        str(isin): df
        for isin, df in history.groupby("isin")
    }

    for category in ["buy", "waiting"]:
        for stock in data.get(category, []):
            df = groups.get(str(stock["isin"]))

            if df is None or str(df["date"].max()) != str(data["date"]):
                stock["risk_status"] = "UNVERIFIED"
                stock["risk_score"] = None
                stock["risk_reasons"] = [
                    "Matching history unavailable"
                ]
                continue

            stock.update(analyze_stock(df))

            print(
                stock["symbol"],
                stock["risk_status"],
                stock["risk_score"]
            )

    data["risk_analysis_version"] = "2.0"
    data["fundamental_verified"] = False

    path.write_text(
        json.dumps(data, indent=2, allow_nan=False),
        encoding="utf-8"
    )

    print("Technical risk analysis completed")


if __name__ == "__main__":
    run_analysis()
  
