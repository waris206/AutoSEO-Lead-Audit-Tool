import csv
from datetime import datetime, timezone
from pathlib import Path


FIELDNAMES = ["email", "url", "timestamp", "score"]


def save_lead(csv_path: Path, email: str, url: str, score: int) -> None:
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    file_exists = csv_path.exists()

    with csv_path.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDNAMES)
        if not file_exists:
            writer.writeheader()
        writer.writerow(
            {
                "email": email,
                "url": url,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "score": score,
            }
        )

