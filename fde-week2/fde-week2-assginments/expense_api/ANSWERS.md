# Expense Claims API Answers

1. Pydantic and the chef have different responsibilities. Pydantic validates the
   shape and types of a request, but it deliberately allows `employee=None`
   because an empty name must reach the business layer. The chef then applies
   the company rule and converts that missing name into `INVALID`.

2. PostgreSQL-specific code would change mainly in `database.py` and
   `repository.py`, including connection details and SQL syntax. `models.py`,
   `service.py`, `main.py`, and the CSV/JSON loader would remain the same
   because they do not depend on the database implementation.

3. Parameterizing `WHERE id = %s` sends the ID separately from the SQL text.
   This prevents SQL injection and lets PostgreSQL safely escape and type the
   value. An f-string would combine untrusted input with SQL code and could
   allow malicious text to change or destroy the query.
