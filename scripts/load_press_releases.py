import csv
import sys
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sqlalchemy import select

from app.db import SessionLocal
from app.models.press_release import PressRelease


CSV_PATH = ROOT / "rosstat/parser/input/cbr_releases.csv"


def parse_date(value: str) -> date | None:
    if not value:
        return None
    return date.fromisoformat(value)


def parse_datetime(value: str) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value)


def parse_int(value: str) -> int | None:
    if value == "":
        return None
    return int(float(value))


def parse_float(value: str) -> float | None:
    if value == "":
        return None
    return float(value)


def load() -> int:
    created = 0
    with SessionLocal() as db, CSV_PATH.open(encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            meeting_date = parse_date(row["date"])
            exists = db.scalar(
                select(PressRelease).where(PressRelease.meeting_date == meeting_date)
            )
            if exists is not None:
                continue

            db.add(
                PressRelease(
                    meeting_date=meeting_date,
                    published_at=parse_datetime(row["published_at"]),
                    next_meeting_date=parse_date(row["next_date"]),
                    url=row["url"],
                    title=row["title_norm"],
                    text_clean=row["text_clean"],
                    year=int(row["year"]),
                    month=int(row["month"]),
                    weekday=int(row["weekday"]),
                    len_chars=int(row["len_chars"]),
                    len_words=int(row["len_words"]),
                    days_since_prev=parse_int(row["days_since_prev"]),
                    rate_current=float(row["rate_current"]),
                    rate_next=parse_float(row["rate_next"]),
                    target_next=parse_int(row["target_next"]),
                )
            )
            created += 1
        db.commit()
    return created


if __name__ == "__main__":
    print(f"loaded {load()} press releases")
