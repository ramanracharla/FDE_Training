# Day 3 Homework: Finish the Invoice API (no repository needed)

**Time:** about 90 minutes. **Submit:** a zip of your project folder (or a GitHub repo link, optional).
You do not need the class repository. Everything you need is in this file and in `data/invoices.json`.

## The restaurant, one more time

| Room | File | Job |
|---|---|---|
| Store room | `data/invoices.json` | holds the data |
| Order form | `models.py` | defines the shape of an invoice |
| Chef | `service.py` | applies the business rules |
| Storekeeper | `repository.py` | the only file that reads and writes the JSON |
| Waiter | `main.py` | takes the request, delegates, replies |

Today in class you built the store room, the form, the chef and the waiter. **Homework: build the storekeeper, and finish the waiter.**

## Step 0: Set up (10 min)

1. Make a folder `invoice_api/` with a `data/` folder inside it.
2. Save the sample file below as `data/invoices.json` (it is attached as a separate file too).
3. Create a virtual environment and install: `pip install fastapi uvicorn`
4. Final structure:

```
invoice_api/
  data/invoices.json
  models.py
  repository.py
  service.py
  main.py
```

### The sample data (10 synthetic invoices)

Save as `data/invoices.json`.

```json
[
  {"id": 1,  "vendor": "Acme Supplies",      "amount": 5000,     "status": "PENDING"},
  {"id": 2,  "vendor": "Globex Traders",     "amount": 24999.99, "status": "PENDING"},
  {"id": 3,  "vendor": "Initech Services",   "amount": 25000,    "status": "PENDING"},
  {"id": 4,  "vendor": "Umbrella Logistics", "amount": 60000,    "status": "PENDING"},
  {"id": 5,  "vendor": "Stark Fabrication",  "amount": 100000,   "status": "PENDING"},
  {"id": 6,  "vendor": "Wayne Industrial",   "amount": 100001,   "status": "PENDING"},
  {"id": 7,  "vendor": null,                 "amount": 18000,    "status": "PENDING"},
  {"id": 8,  "vendor": "Hooli Cloud",        "amount": 142500,   "status": "PENDING"},
  {"id": 9,  "vendor": "Pied Piper Labs",    "amount": 750,      "status": "PENDING"},
  {"id": 10, "vendor": "Soylent Foods",      "amount": 85000,    "status": "PENDING"}
]
```

## Business rules (the chef's recipe)

Check in this order:

1. No vendor: `INVALID`
2. amount **greater than 100000**: `FINANCE_REVIEW`
3. amount **25000 or more**: `MANAGER_REVIEW`
4. anything else: `STANDARD`

Watch the boundaries: **25000 is MANAGER_REVIEW** and **100000 is still MANAGER_REVIEW**.

## Part A: `models.py` (10 min)

An `Invoice` model with:
- `id: int` (required)
- `vendor: Optional[str] = None`
- `amount: float` greater than 0
- `status: str = "PENDING"`

## Part B: `service.py`, the chef (15 min)

Write these functions. No file access, no FastAPI inside this file.

- `determine_approval(invoice)` returns one of the four approval strings. It must **return** the value, not print it.
- `find_invoice(invoices, invoice_id)` returns the matching invoice or `None`.

## Part C: `repository.py`, the storekeeper (20 min) (the part you missed in class)

Only this file may use `open()` or the `json` module.

- `load_invoices()` reads `data/invoices.json` and returns a list of dicts. If the file does not exist, return an empty list.
- `save_invoices(invoices)` writes the list back to the file with `indent=2`.

Rules for yourself:
- Use `with open(...)` so the file is always closed.
- Do not apply any business rule here. The storekeeper never decides.

## Part D: `main.py`, the thin waiter (25 min)

`main.py` imports from the other three files and never opens a file itself.

| Method and path | What it does | Replies |
|---|---|---|
| `GET /invoices` | returns all invoices, each with an `approval` field added by the chef | 200 |
| `GET /invoices/{id}` | one invoice with its `approval` | 200, or **404** if missing |
| `POST /invoices` | takes an `Invoice` body (with its own id) and saves it | 200 with the new invoice, or **422** (automatic) for a bad body. Bonus: **400** if that id already exists |
| `DELETE /invoices/{id}` | removes one invoice and saves | 200, or **404** if missing |

Run with `uvicorn main:app --reload` and test in Swagger at `/docs`.

## Part E: Prove it works (10 min)

### Expected approvals from `GET /invoices`

| id | vendor | amount | approval |
|---|---|---|---|
| 1 | Acme Supplies | 5000 | STANDARD |
| 2 | Globex Traders | 24999.99 | STANDARD |
| 3 | Initech Services | 25000 | MANAGER_REVIEW |
| 4 | Umbrella Logistics | 60000 | MANAGER_REVIEW |
| 5 | Stark Fabrication | 100000 | MANAGER_REVIEW |
| 6 | Wayne Industrial | 100001 | FINANCE_REVIEW |
| 7 | (missing) | 18000 | INVALID |
| 8 | Hooli Cloud | 142500 | FINANCE_REVIEW |
| 9 | Pied Piper Labs | 750 | STANDARD |
| 10 | Soylent Foods | 85000 | MANAGER_REVIEW |

### Test checklist (tick each one)

- [ ] `GET /invoices` gives all 10 rows, and the approvals match the table
- [ ] `GET /invoices/3` gives MANAGER_REVIEW
- [ ] `GET /invoices/999` gives 404
- [ ] `POST` with `{"id": 11, "vendor": "Test Co", "amount": 30000}` gives the new invoice, and `GET /invoices/11` shows MANAGER_REVIEW
- [ ] `POST` with `{"id": 12, "vendor": "Bad Co", "amount": "abc"}` gives 422 and a clear message
- [ ] `POST` with `{"id": 13, "vendor": "Neg Co", "amount": -5}` gives 422 ("greater than 0")
- [ ] `DELETE /invoices/11` gives 200, and `GET /invoices/11` then gives 404
- [ ] `DELETE /invoices/999` gives 404
- [ ] Stop and restart the server: your POST and DELETE changes are still in `data/invoices.json`

> If you POST the test invoice, remember the file changes. Copy the sample file back to reset your data.

### The three questions (write 2 lines each, in a `ANSWERS.md`)

1. Why does `main.py` not call `open()` directly?
2. If the JSON file became a PostgreSQL database, which file would change? Which files would not?
3. Where did the missing-vendor rule go, in `models.py` or `service.py`? Why?

## Bonus (optional)

- Add type hints to every function (`def determine_approval(invoice: dict) -> str:`).
- Add `GET /invoices?approval=MANAGER_REVIEW` to filter by approval.
- Add `GET /summary` that returns the count of invoices per approval.

## Hints (read only if stuck)

- If `load_invoices()` gives a `FileNotFoundError`, check that you run uvicorn from the `invoice_api/` folder.
- Turn a dict into an `Invoice` with `Invoice(**row)`, and back with `invoice.model_dump()`.
- Raise a 404 with `from fastapi import HTTPException` then `raise HTTPException(status_code=404, detail="Invoice not found")`.
- If your 25000 invoice says STANDARD, you used `>` where you needed `>=`.
- A function that prints but does not return gives you `None` in the response.

## What a good submission looks like

- Four Python files with the jobs split as in the table above.
- `main.py` has no `open()` and no `json` import.
- `repository.py` has no business rules.
- All checklist items pass, and `ANSWERS.md` is there.
