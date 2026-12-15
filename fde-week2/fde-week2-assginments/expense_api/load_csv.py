"""Load the expense CSV and convert it to clean JSON data."""

import csv
import json
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "data" / "expenses.csv"
JSON_PATH = BASE_DIR / "data" / "expenses.json"


def load_expenses(
    csv_path: Path = CSV_PATH,
    skipped_ids: list[int] | None = None,
) -> list[dict[str, Any]]:
    """Read valid, unique expense rows; bad rows are reported to the caller."""

    loaded: list[dict[str, Any]] = []
    seen_ids: set[int] = set()
    if skipped_ids is None:
        skipped_ids = []

    with csv_path.open("r", encoding="utf-8", newline="") as csv_file:
        for row in csv.DictReader(csv_file):
            try:
                expense_id = int(row["id"])
                amount = float(row["amount"])
            except (TypeError, ValueError):
                # The row has no usable ID/amount, so record its ID when possible.
                try:
                    skipped_ids.append(int(row["id"]))
                except (TypeError, ValueError):
                    pass
                continue

            if amount <= 0:
                skipped_ids.append(expense_id)
                continue

            if expense_id in seen_ids:
                skipped_ids.append(expense_id)
                continue

            seen_ids.add(expense_id)
            employee = row["employee"].strip()
            loaded.append(
                {
                    "id": expense_id,
                    "employee": employee if employee else None,
                    "category": row["category"].strip(),
                    "amount": amount,
                    "status": "PENDING",
                }
            )

    return loaded


def main() -> None:
    """Load the CSV, save JSON, and print the required summary."""

    skipped_ids: list[int] = []
    expenses = load_expenses(skipped_ids=skipped_ids)
    JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    with JSON_PATH.open("w", encoding="utf-8") as json_file:
        json.dump(expenses, json_file, indent=2)

    skipped_ids_text = ", ".join(str(expense_id) for expense_id in skipped_ids)
    print(
        f"Loaded {len(expenses)}, skipped {len(skipped_ids)} "
        f"(ids {skipped_ids_text})"
    )


if __name__ == "__main__":
    main()
