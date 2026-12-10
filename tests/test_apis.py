import csv

import pytest
from fastapi.testclient import TestClient

from activity_1 import main as enrollment_api
from activity_2 import main as inventory_api


def write_csv(path, headers, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)


@pytest.fixture
def enrollment_client(tmp_path, monkeypatch):
    csv_path = tmp_path / "enrollments.csv"
    monkeypatch.setattr(enrollment_api, "CSV_PATH", csv_path)
    monkeypatch.setattr(enrollment_api, "COUNTER_PATH", tmp_path / ".enrollment_counter")
    write_csv(
        csv_path,
        enrollment_api.HEADER,
        [
            {
                "enrollment_id": "101",
                "student_name": "Arun",
                "email": "arun@example.com",
                "course": "Python",
                "fee_paid": "12000",
                "status": "Active",
            },
            {
                "enrollment_id": "102",
                "student_name": "Meena",
                "email": "meena@example.com",
                "course": "Playwright",
                "fee_paid": "15000",
                "status": "Active",
            },
        ],
    )
    with TestClient(enrollment_api.app) as client:
        yield client


@pytest.fixture
def inventory_client(tmp_path, monkeypatch):
    csv_path = tmp_path / "inventory.csv"
    monkeypatch.setattr(inventory_api, "CSV_PATH", csv_path)
    monkeypatch.setattr(inventory_api, "COUNTER_PATH", tmp_path / ".inventory_counter")
    write_csv(
        csv_path,
        inventory_api.HEADER,
        [
            {
                "product_id": "201",
                "product_name": "Keyboard",
                "category": "Accessories",
                "unit_price": "800",
                "quantity": "15",
                "reorder_level": "5",
            },
            {
                "product_id": "202",
                "product_name": "Mouse",
                "category": "Accessories",
                "unit_price": "450",
                "quantity": "4",
                "reorder_level": "5",
            },
            {
                "product_id": "203",
                "product_name": "Monitor",
                "category": "Displays",
                "unit_price": "9500",
                "quantity": "8",
                "reorder_level": "2",
            },
        ],
    )
    with TestClient(inventory_api.app) as client:
        yield client


def test_list_enrollments_filters_by_course_and_search(enrollment_client):
    response = enrollment_client.get(
        "/enrollments",
        params={"course": "python", "search": "aru"},
    )

    assert response.status_code == 200
    assert response.json() == [
        {
            "enrollment_id": 101,
            "student_name": "Arun",
            "email": "arun@example.com",
            "course": "Python",
            "fee_paid": 12000,
            "status": "Active",
        }
    ]


def test_create_enrollment_and_reject_duplicate_email(enrollment_client):
    payload = {
        "student_name": "Ravi",
        "email": "ravi@example.com",
        "course": "FastAPI",
        "fee_paid": 5000,
    }

    created = enrollment_client.post("/enrollments", json=payload)

    assert created.status_code == 201
    assert created.json()["enrollment_id"] == 103
    assert created.json()["status"] == "Active"

    duplicate = enrollment_client.post(
        "/enrollments",
        json={**payload, "student_name": "Another Student"},
    )
    assert duplicate.status_code == 409


def test_list_products_filters_by_category_and_low_stock(inventory_client):
    response = inventory_client.get(
        "/products",
        params={"category": "accessories", "low_stock": "true"},
    )

    assert response.status_code == 200
    assert [product["product_id"] for product in response.json()] == [202]


def test_sell_and_restock_product(inventory_client):
    sold = inventory_client.post("/products/202/sell", json={"quantity": 2})

    assert sold.status_code == 200
    assert sold.json() == {
        "product_id": 202,
        "sold_quantity": 2,
        "remaining_quantity": 2,
        "total_amount": 900.0,
    }

    insufficient = inventory_client.post("/products/202/sell", json={"quantity": 3})
    assert insufficient.status_code == 409

    restocked = inventory_client.post("/products/202/restock", json={"quantity": 4})
    assert restocked.status_code == 200
    assert restocked.json()["new_quantity"] == 6
