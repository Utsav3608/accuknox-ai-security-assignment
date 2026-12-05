"""
ps1_csv_to_sqlite.py
====================
Problem Statement 1 - Task 3: CSV Data Import to a Database
Author: Candidate (AI Security Engineer Trainee Candidate)

Description:
Reads user information (e.g. name, email, role) from a CSV file with thorough input
validation, data cleansing, and email format verification. Safely inserts records into
a local SQLite database ('users.db') using parameterized SQL statements to defend
against SQL injection vulnerabilities.
"""

import os
import csv
import re
import sqlite3
import logging
from typing import List, Dict, Tuple, Optional

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CSV_PATH = os.path.join(BASE_DIR, "sample_users.csv")
DB_PATH = os.path.join(BASE_DIR, "users.db")

# Strict regex pattern for email format validation
EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")


def init_user_db(db_path: str = DB_PATH) -> None:
    """Creates the users table and necessary indexes if they do not exist."""
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                role TEXT DEFAULT 'User',
                imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email ON users(email)")
        conn.commit()


def parse_and_validate_csv(csv_path: str) -> Tuple[List[Dict[str, str]], List[str]]:
    """
    Parses CSV and validates each record.
    Returns a tuple of (valid_records, validation_errors).
    """
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"CSV file not found at path: {csv_path}")

    valid_records: List[Dict[str, str]] = []
    errors: List[str] = []

    with open(csv_path, mode="r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        headers = [h.strip().lower() for h in (reader.fieldnames or [])]
        
        if "name" not in headers or "email" not in headers:
            raise ValueError(f"CSV missing mandatory headers ('name', 'email'). Found: {reader.fieldnames}")

        for line_num, row in enumerate(reader, start=2):
            raw_name = row.get("name", "").strip()
            raw_email = row.get("email", "").strip().lower()
            raw_role = row.get("role", "User").strip() or "User"

            if not raw_name:
                errors.append(f"Row {line_num}: Empty name field.")
                continue

            if not raw_email or not EMAIL_REGEX.match(raw_email):
                errors.append(f"Row {line_num}: Invalid or missing email address '{raw_email}'.")
                continue

            valid_records.append({
                "name": raw_name,
                "email": raw_email,
                "role": raw_role,
            })

    return valid_records, errors


def insert_users_to_db(records: List[Dict[str, str]], db_path: str = DB_PATH) -> Tuple[int, int]:
    """
    Inserts validated user records into SQLite using parameterized queries
    to guarantee resilience against SQL injection.
    Returns (inserted_or_updated_count, total_records).
    """
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        query = """
            INSERT INTO users (name, email, role)
            VALUES (:name, :email, :role)
            ON CONFLICT(email) DO UPDATE SET
                name=excluded.name,
                role=excluded.role,
                imported_at=CURRENT_TIMESTAMP
        """
        cursor.executemany(query, records)
        conn.commit()
        return cursor.rowcount, len(records)


def display_imported_users(db_path: str = DB_PATH) -> None:
    """Retrieves and displays all user records stored in SQLite."""
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, email, role, imported_at FROM users ORDER BY id ASC")
        rows = cursor.fetchall()

        print("\n" + "=" * 85)
        print(f"{'ID':<4} | {'NAME':<24} | {'EMAIL':<32} | {'ROLE':<15}")
        print("-" * 85)
        for r in rows:
            print(f"{r['id']:<4} | {r['name']:<24} | {r['email']:<32} | {r['role']:<15}")
        print("=" * 85)
        print(f"Total Users in Database: {len(rows)}\n")


def import_csv_to_sqlite(csv_path: str = DEFAULT_CSV_PATH, db_path: str = DB_PATH) -> None:
    """Orchestrates CSV parsing, validation, database initialization, and insertion."""
    print("\n--- Problem Statement 1.3: CSV Data Import to SQLite ---")
    logging.info(f"Target CSV file: {csv_path}")
    logging.info(f"Target SQLite Database: {db_path}")

    init_user_db(db_path)
    records, errors = parse_and_validate_csv(csv_path)

    if errors:
        logging.warning(f"Validation warnings encountered ({len(errors)} issues):")
        for err in errors:
            logging.warning(f"  - {err}")

    inserted, total = insert_users_to_db(records, db_path)
    logging.info(f"Successfully processed {total} records ({inserted} rows affected/synchronized) into {db_path}")

    display_imported_users(db_path)


def main():
    import_csv_to_sqlite(DEFAULT_CSV_PATH, DB_PATH)


if __name__ == "__main__":
    main()
