# FDE - FastAPI CSV Homework

## Setup

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run the course enrollment API

```powershell
cd activity_1
uvicorn main:app --reload
```

Open http://127.0.0.1:8000/docs.

Endpoints:

- `GET /enrollments`
- `GET /enrollments/{enrollment_id}`
- `POST /enrollments`
- `PUT /enrollments/{enrollment_id}`
- `PATCH /enrollments/{enrollment_id}`
- `DELETE /enrollments/{enrollment_id}`

The endpoint supports `course`, `status`, and `search` query filters. CSV data
is stored in `activity_1/enrollments.csv`.

## Run the inventory API

```powershell
cd activity_2
uvicorn main:app --reload
```

To run it at the same time, use another port:

```powershell
uvicorn main:app --reload --port 8001
```

Endpoints:

- `GET /products`
- `GET /products/{product_id}`
- `POST /products`
- `PUT /products/{product_id}`
- `PATCH /products/{product_id}`
- `DELETE /products/{product_id}`
- `POST /products/{product_id}/sell`
- `POST /products/{product_id}/restock`

The endpoint supports `category` and `low_stock` query filters. CSV data is
stored in `activity_2/inventory.csv`.

## CSV design and limitation

Both applications use `csv.DictReader` and `csv.DictWriter`, preserve exact
header order, and atomically replace a temporary CSV file after updates.
Durable counter files prevent deleted numeric IDs from being reused after a
restart. CSV storage is simple but not safe for concurrent multi-process
writes. A production implementation would use a database or a locked
transaction/service around CSV reads and writes.
