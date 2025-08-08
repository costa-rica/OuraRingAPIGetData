import os
import requests
from collections import defaultdict
from datetime import date, timedelta
from dotenv import load_dotenv
import csv
load_dotenv()
BASE = "https://api.ouraring.com/v2/usercollection"
TOKEN = os.environ.get("OURA_PAT")

if not TOKEN:
    raise SystemExit("Set OURA_PAT env var first.")

HEADERS = {"Authorization": f"Bearer {TOKEN}"}

def get_daily_sleep_scores(start_date, end_date):
    """Return dict: day -> score (int 0..100)"""
    url = f"{BASE}/daily_sleep"
    params = {"start_date": start_date, "end_date": end_date}
    r = requests.get(url, headers=HEADERS, params=params, timeout=30)
    r.raise_for_status()
    scores = {}
    for item in r.json().get("data", r.json()):  # some libs return top-level list
        day = item.get("day")
        score = item.get("score")
        if day is not None and score is not None:
            scores[day] = score
    return scores

def get_sleep_hours_by_day(start_date, end_date):
    """Return dict: day -> total sleep hours (float)"""
    url = f"{BASE}/sleep"
    params = {"start_date": start_date, "end_date": end_date}
    r = requests.get(url, headers=HEADERS, params=params, timeout=30)
    r.raise_for_status()
    by_day_seconds = defaultdict(int)
    payload = r.json().get("data", r.json())

    for period in payload:
        day = period.get("day")
        # Prefer total_sleep_duration if present; otherwise sum phase durations (seconds)
        total = period.get("total_sleep_duration")
        if total is None:
            total = sum(
                x for x in [
                    period.get("deep_sleep_duration"),
                    period.get("light_sleep_duration"),
                    period.get("rem_sleep_duration"),
                ] if isinstance(x, (int, float))
            )
        if day and isinstance(total, (int, float)):
            by_day_seconds[day] += total

    # seconds -> hours (round to 2 decimals)
    return {d: round(s / 3600.0, 2) for d, s in by_day_seconds.items()}

def daterange(days_back=30):
    end = date.today()
    start = end - timedelta(days=days_back)
    return start.isoformat(), end.isoformat()

if __name__ == "__main__":
    start, end = daterange(100)  # last 100 days
    scores = get_daily_sleep_scores(start, end)
    hours = get_sleep_hours_by_day(start, end)

    # Merge and print
    days = sorted(set(scores.keys()) | set(hours.keys()))
    # print("day,score,total_sleep_hours")
    # for d in days:
    #     print(f"{d},{scores.get(d, '')},{hours.get(d, '')}")

    output_dir = os.environ.get("PATH_TO_OUTPUT_DIR")
    if output_dir:
        output_path = os.path.join(output_dir, "daily_sleep.csv")
        with open(output_path, mode="w", newline="") as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(["day", "score", "total_sleep_hours"])
            for d in days:
                writer.writerow([d, scores.get(d, ""), hours.get(d, "")])
        
        print(f"Wrote {len(days)} rows to {output_path}")