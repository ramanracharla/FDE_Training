"""PostgreSQL connection setup."""

import os
from pathlib import Path
from typing import Any

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row


PROJECT_ENV = Path(__file__).resolve().parent / ".env"
SHARED_ENV = Path(__file__).resolve().parent.parent.parent / "db" / ".env"
load_dotenv(PROJECT_ENV)
load_dotenv(SHARED_ENV)


def get_connection() -> psycopg.Connection[Any]:
    """Return a PostgreSQL connection with dictionary rows."""

    database_url = os.getenv("DATABASE_URL")
    if database_url:
        return psycopg.connect(
            database_url,
            options="-c search_path=fde_week2_day4,public",
            row_factory=dict_row,
        )

    setting_names = ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD")
    missing = [name for name in setting_names if not os.getenv(name)]
    if missing:
        raise RuntimeError(
            "Missing database configuration: " + ", ".join(missing)
        )

    try:
        port = int(os.environ["DB_PORT"])
    except ValueError as error:
        raise RuntimeError("DB_PORT must be an integer") from error

    return psycopg.connect(
        host=os.environ["DB_HOST"],
        port=port,
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        options="-c search_path=fde_week2_day4,public",
        row_factory=dict_row,
    )
