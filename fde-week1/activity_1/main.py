import csv
import os
import threading
from pathlib import Path
from typing import Dict, List, Literal, Optional

from fastapi import FastAPI, HTTPException, Response, status
from pydantic import BaseModel, Field, field_validator

# All file paths are relative to this file, so the API works from any
# directory instead of depending on the user's current working directory.
BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "enrollments.csv"
COUNTER_PATH = BASE_DIR / ".enrollment_counter"
HEADER = ["enrollment_id", "student_name", "email", "course", "fee_paid", "status"]
COURSE_FEES = {"Python": 12000, "Playwright": 15000, "FastAPI": 10000}
STATUSES = {"Active", "Completed", "Cancelled"}
CourseName = Literal["Python", "Playwright", "FastAPI"]
EnrollmentStatus = Literal["Active", "Completed", "Cancelled"]
CsvRow = Dict[str, str]

app = FastAPI(title="Course Enrollment Management")
write_lock = threading.RLock()


def ensure_csv() -> None:
    """Create the CSV and header the first time the API starts."""
    if not CSV_PATH.exists():
        with CSV_PATH.open("w", newline="", encoding="utf-8") as file:
            csv.DictWriter(file, fieldnames=HEADER).writeheader()


def read_rows() -> List[CsvRow]:
    """Read enrollment records in their CSV order."""
    ensure_csv()
    with CSV_PATH.open("r", newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def write_rows(rows: List[CsvRow]) -> None:
    """Write through a temporary file, then replace the CSV atomically."""
    temp_path = CSV_PATH.with_suffix(".csv.tmp")
    with temp_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=HEADER)
        writer.writeheader()
        writer.writerows(rows)
    os.replace(temp_path, CSV_PATH)


def as_response(row: Dict[str, object]) -> Dict[str, object]:
    """Convert CSV strings into the numeric types exposed by the API."""
    return {
        "enrollment_id": int(row["enrollment_id"]),
        "student_name": row["student_name"],
        "email": row["email"],
        "course": row["course"],
        "fee_paid": int(row["fee_paid"]),
        "status": row["status"],
    }


def next_id() -> int:
    """Return the next unused ID and persist it so IDs are not reused after restart."""
    rows = read_rows()
    highest_row_id = max((int(row["enrollment_id"]) for row in rows), default=100)
    if COUNTER_PATH.exists():
        counter = int(COUNTER_PATH.read_text(encoding="utf-8").strip())
    else:
        counter = highest_row_id
    next_value = max(counter + 1, highest_row_id + 1)
    COUNTER_PATH.write_text(str(next_value), encoding="utf-8")
    return next_value


def validate_student_name(value: str) -> str:
    """Normalize names and reject whitespace-only user input."""
    if not value.strip():
        raise ValueError("student_name cannot be empty")
    return value.strip()


def validate_email(value: str) -> str:
    """Normalize email text and apply a basic format check."""
    value = value.strip()
    if "@" not in value or "." not in value.rsplit("@", 1)[-1]:
        raise ValueError("email must have a valid email format")
    return value


class EnrollmentFields(BaseModel):
    """Shared request fields for the create and replace enrollment shapes."""
    student_name: str
    email: str
    course: CourseName
    fee_paid: int = Field(ge=0)

    @field_validator("student_name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return validate_student_name(value)

    @field_validator("email")
    @classmethod
    def validate_email_field(cls, value: str) -> str:
        return validate_email(value)


class EnrollmentCreate(EnrollmentFields):
    """Data supplied by the user when enrolling in a course."""


class EnrollmentPut(EnrollmentFields):
    """Complete replacement data; PUT requires every editable field."""
    status: EnrollmentStatus


class EnrollmentPatch(BaseModel):
    """Optional fields for PATCH; omitted fields keep their current values."""
    student_name: Optional[str] = None
    email: Optional[str] = None
    course: Optional[CourseName] = None
    fee_paid: Optional[int] = Field(default=None, ge=0)
    status: Optional[EnrollmentStatus] = None

    @field_validator("student_name")
    @classmethod
    def validate_name(cls, value: Optional[str]) -> Optional[str]:
        return validate_student_name(value) if value is not None else value

    @field_validator("email")
    @classmethod
    def validate_email_field(cls, value: Optional[str]) -> Optional[str]:
        return validate_email(value) if value is not None else value


def find_row(rows: List[CsvRow], enrollment_id: int) -> Optional[tuple[int, CsvRow]]:
    """Locate an enrollment and its index for update and delete operations."""
    for index, row in enumerate(rows):
        if int(row["enrollment_id"]) == enrollment_id:
            return index, row
    return None


def validate_business(
    current: Optional[Dict[str, object]],
    candidate: Dict[str, object],
    exclude_id: Optional[int] = None,
) -> None:
    """Enforce rules that depend on multiple fields or existing enrollments."""
    for row in read_rows():
        if exclude_id is not None and int(row["enrollment_id"]) == exclude_id:
            continue
        if row["email"].strip().lower() == str(candidate["email"]).strip().lower():
            raise HTTPException(status_code=409, detail="Email already exists")

    course = str(candidate["course"])
    status_value = str(candidate["status"])
    fee_paid = int(candidate["fee_paid"])
    total_fee = COURSE_FEES[course]
    if fee_paid > total_fee:
        raise HTTPException(status_code=422, detail="fee_paid exceeds the course fee")
    if status_value == "Completed" and fee_paid != total_fee:
        raise HTTPException(status_code=422, detail="A Completed enrollment requires full payment")
    if current is not None and current["status"] == "Cancelled":
        if status_value in ("Active", "Completed"):
            raise HTTPException(status_code=409, detail="A Cancelled enrollment cannot become Active or Completed")


ensure_csv()


@app.get("/enrollments")
def list_enrollments(course: Optional[str] = None, status: Optional[str] = None, search: Optional[str] = None):
    """Filter the enrollment list by course, status, or student-name text."""
    rows = read_rows()
    result = []
    for row in rows:
        if course is not None and row["course"].lower() != course.lower():
            continue
        if status is not None and row["status"].lower() != status.lower():
            continue
        if search is not None and search.lower() not in row["student_name"].lower():
            continue
        result.append(as_response(row))
    return result


@app.get("/enrollments/{enrollment_id}")
def get_enrollment(enrollment_id: int):
    """Get one enrollment; return 404 when it is not in the CSV."""
    found = find_row(read_rows(), enrollment_id)
    if found is not None:
        return as_response(found[1])
    raise HTTPException(status_code=404, detail="Enrollment not found")


@app.post("/enrollments", status_code=201)
def create_enrollment(payload: EnrollmentCreate):
    """Create an Active enrollment after validating business rules."""
    with write_lock:
        candidate = {**payload.model_dump(), "status": "Active"}
        validate_business(None, candidate)
        enrollment_id = next_id()
        row = {"enrollment_id": enrollment_id, **candidate}
        rows = read_rows()
        rows.append(row)
        write_rows([{key: str(value) for key, value in r.items()} for r in rows])
        return as_response(row)


@app.put("/enrollments/{enrollment_id}")
def replace_enrollment(enrollment_id: int, payload: EnrollmentPut):
    """Replace all editable fields for an existing enrollment."""
    with write_lock:
        rows = read_rows()
        found = find_row(rows, enrollment_id)
        if found is not None:
            index, row = found
            candidate = payload.model_dump()
            validate_business(as_response(row), candidate, enrollment_id)
            candidate_row = {"enrollment_id": str(enrollment_id), **candidate}
            rows[index] = {key: str(value) for key, value in candidate_row.items()}
            write_rows(rows)
            return as_response(rows[index])
        raise HTTPException(status_code=404, detail="Enrollment not found")


@app.patch("/enrollments/{enrollment_id}")
def update_enrollment(enrollment_id: int, payload: EnrollmentPatch):
    """Update only fields explicitly sent by the user."""
    with write_lock:
        rows = read_rows()
        found = find_row(rows, enrollment_id)
        if found is not None:
            index, row = found
            candidate = as_response(row)
            candidate.update({key: value for key, value in payload.model_dump(exclude_unset=True).items() if value is not None})
            candidate.pop("enrollment_id")
            validate_business(as_response(row), candidate, enrollment_id)
            updated = {"enrollment_id": str(enrollment_id), **candidate}
            rows[index] = {key: str(value) for key, value in updated.items()}
            write_rows(rows)
            return as_response(rows[index])
        raise HTTPException(status_code=404, detail="Enrollment not found")


@app.delete("/enrollments/{enrollment_id}", status_code=204)
def delete_enrollment(enrollment_id: int):
    """Delete an enrollment and return an empty 204 response."""
    with write_lock:
        rows = read_rows()
        remaining = [row for row in rows if int(row["enrollment_id"]) != enrollment_id]
        if len(remaining) == len(rows):
            raise HTTPException(status_code=404, detail="Enrollment not found")
        write_rows(remaining)
        return Response(status_code=status.HTTP_204_NO_CONTENT)
