1. `main.py` does not call `open()` directly because file access is handled by the repository layer. This keeps the waiter thin and ensures there is one place responsible for reading and writing the JSON file.

2. If the JSON file became a PostgreSQL database, only `repository.py` would need to change. `models.py`, `service.py`, and `main.py` would remain unchanged because they use the repository abstraction and do not know about the storage implementation.

3. The missing-vendor rule is in `service.py`. Vendor presence is a business rule for invoice approval, not part of the invoice's structural shape, so it belongs in the chef rather than the Pydantic form.
