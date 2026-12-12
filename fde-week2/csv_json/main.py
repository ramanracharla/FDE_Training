import csv
import json
from copy import deepcopy
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "invoices.csv"
JSON_PATH = BASE_DIR / "invoices.json"

Invoice = dict[str, Any]


def parse_amount(amount_text: str) -> int | float:
    """Convert a CSV amount to an integer or float based on its written format."""
    amount_text = amount_text.strip()
    return float(amount_text) if "." in amount_text else int(amount_text)


def row_to_invoice(row: dict[str, str]) -> Invoice:
    """Transform one CSV row into the JSON record format."""
    return {
        "id": row["id"].strip(),
        "vendor": row["vendor"].strip(),
        "amount": parse_amount(row["amount"]),
    }


def convert_csv_to_json(csv_path: Path, json_path: Path) -> list[Invoice]:
    """Read CSV rows, skip the final row, convert the others, and save JSON."""
    with csv_path.open("r", newline="", encoding="utf-8") as csv_file:
        rows = list(csv.DictReader(csv_file))

    # Slicing with [:-1] omits only the final record, not the CSV header.
    records = [row_to_invoice(row) for row in rows[:-1]]

    with json_path.open("w", encoding="utf-8") as json_file:
        json.dump(records, json_file, indent=2)

    return records


def read_json(json_path: Path) -> list[Invoice]:
    """Load and return the records saved to the JSON file."""
    with json_path.open("r", encoding="utf-8") as json_file:
        return json.load(json_file)


def validate_invoice(record: Invoice) -> list[str]:
    """Return human-readable errors for invoice values that do not match the format."""
    errors = []

    # Exact field checking prevents missing fields and unexpected extra fields.
    if set(record) != {"id", "vendor", "amount"}:
        errors.append("fields must be exactly id, vendor, and amount")

    if not isinstance(record.get("id"), str) or not record["id"]:
        errors.append("id must be a non-empty string")
    if not isinstance(record.get("vendor"), str) or not record["vendor"]:
        errors.append("vendor must be a non-empty string")

    amount = record.get("amount")
    # Booleans are subclasses of integers in Python, so reject them explicitly.
    if isinstance(amount, bool) or not isinstance(amount, (int, float)):
        errors.append("amount must be a number")
    elif amount < 0:
        errors.append("amount must not be negative")

    return errors


def print_records_in_reverse(records: list[Invoice]) -> None:
    """Print records one at a time, starting with the final JSON record."""
    print("JSON records in reverse order:")
    for record in reversed(records):
        print(record)


def build_test_cases(records: list[Invoice]) -> dict[str, Invoice]:
    """Create three examples: valid, text-formatted, and negative amounts."""
    valid_case = deepcopy(records[0])
    text_amount_case = deepcopy(records[0])
    negative_amount_case = deepcopy(records[0])

    # Deliberately changing a value lets us observe the validator finding errors.
    text_amount_case["amount"] = "142500"
    negative_amount_case["amount"] = -1

    return {
        "valid numeric amount": valid_case,
        "amount changed to text": text_amount_case,
        "amount changed to negative": negative_amount_case,
    }


def print_validation_results(test_cases: dict[str, Invoice]) -> None:
    """Validate each changed example and print whether it passes or fails."""
    print("\nChanged-value validation:")
    for label, record in test_cases.items():
        errors = validate_invoice(record)
        print(f"{label}: {'VALID' if not errors else 'INVALID - ' + '; '.join(errors)}")


def main() -> None:
    convert_csv_to_json(CSV_PATH, JSON_PATH)
    records = read_json(JSON_PATH)

    print_records_in_reverse(records)
    print_validation_results(build_test_cases(records))


if __name__ == "__main__":
    main()
