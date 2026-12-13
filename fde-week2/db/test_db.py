import os
from decimal import Decimal
from pathlib import Path

import psycopg
from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))

conn_str = f"host={os.getenv('DB_HOST')} port={os.getenv('DB_PORT')} dbname={os.getenv('DB_NAME')} user={os.getenv('DB_USER')} password={os.getenv('DB_PASSWORD')}"

new_invoices = [
    ("INV-109", "Northwind co", Decimal("68000.00")),
    ("INV-110", "Summit Office co", Decimal("72500.00")),
]

with psycopg.connect(conn_str) as conn:
    with conn.cursor() as cur:
        cur.executemany(
            """
            INSERT INTO public.invoices (invoice_id, vendor, amount)
            VALUES (%s, %s, %s)
            ON CONFLICT (invoice_id) DO NOTHING;
            """,
            new_invoices,
        )
        existing_count = len(new_invoices) - cur.rowcount
        print(
            f"Inserted {cur.rowcount} new invoice(s); "
            f"{existing_count} already existed."
        )

        cur.execute("SELECT * FROM public.invoices;")
        print(cur.fetchall())
