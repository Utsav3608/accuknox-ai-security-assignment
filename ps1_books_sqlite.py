"""
ps1_books_sqlite.py
===================
Problem Statement 1 - Task 1: API Data Retrieval and Storage
Author: Candidate (AI Security Engineer Trainee Candidate)

Description:
Fetches book records in JSON format (title, author, publication year) from an
external REST API (Open Library API) with an automatic offline fallback / mock dataset.
Stores retrieved records into a local SQLite database table ('books') using parameterized
SQL to prevent SQL injection, and prints formatted output to the console.
"""

import os
import sqlite3
import json
import logging
from typing import List, Dict, Any

# Attempt to import requests; if unavailable, urllib can be used
try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    import urllib.request
    HAS_REQUESTS = False

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "books.db")

# Public REST API: Open Library Subjects API
PRIMARY_API_URL = "https://openlibrary.org/subjects/cybersecurity.json?limit=10"
BACKUP_API_URL = "https://openlibrary.org/subjects/computer_science.json?limit=10"

# Curated clean fallback dataset conforming strictly to title, author, publication year schema
FALLBACK_BOOKS: List[Dict[str, Any]] = [
    {
        "title": "Threat Modeling: Designing for Security",
        "author": "Adam Shostack",
        "publication_year": 2014,
    },
    {
        "title": "Designing Data-Intensive Applications",
        "author": "Martin Kleppmann",
        "publication_year": 2017,
    },
    {
        "title": "AI and Machine Learning for On-Device Development",
        "author": "Laurence Moroney",
        "publication_year": 2021,
    },
    {
        "title": "Security Engineering: A Guide to Building Dependable Distributed Systems",
        "author": "Ross Anderson",
        "publication_year": 2020,
    },
    {
        "title": "Practical Malware Analysis",
        "author": "Michael Sikorski, Andrew Honig",
        "publication_year": 2012,
    },
    {
        "title": "Deep Learning with Python",
        "author": "François Chollet",
        "publication_year": 2021,
    },
    {
        "title": "The Art of Software Security Assessment",
        "author": "Mark Dowd, John McDonald, Justin Schuh",
        "publication_year": 2006,
    },
    {
        "title": "Building Secure and Reliable Systems",
        "author": "Heather Adkins, Betsy Beyer, Paul Blankinship",
        "publication_year": 2020,
    },
]


def fetch_books_from_api() -> List[Dict[str, Any]]:
    """
    Attempts to fetch book records from REST API with robust timeout handling.
    Gracefully falls back to curated local mock dataset upon network timeout,
    connection refusal, HTTP error, or parsing error.
    """
    endpoints = [PRIMARY_API_URL, BACKUP_API_URL]
    
    for url in endpoints:
        logging.info(f"Attempting to fetch book records from API: {url}")
        try:
            if HAS_REQUESTS:
                resp = requests.get(url, timeout=5, headers={"User-Agent": "AccuKnox-Evaluation/1.0"})
                if resp.status_code == 200:
                    data = resp.json()
                    works = data.get("works", [])
                    if works:
                        parsed_books = []
                        for item in works:
                            title = item.get("title", "Unknown Title")
                            authors = item.get("authors", [])
                            author_name = authors[0].get("name", "Unknown Author") if authors else "Unknown Author"
                            pub_year = item.get("first_publish_year")
                            if not pub_year:
                                pub_year = 2020  # Default fallback year if missing
                            parsed_books.append({
                                "title": title,
                                "author": author_name,
                                "publication_year": int(pub_year),
                            })
                        logging.info(f"Successfully retrieved {len(parsed_books)} books from API.")
                        return parsed_books
            else:
                req = urllib.request.Request(url, headers={"User-Agent": "AccuKnox-Evaluation/1.0"})
                with urllib.request.urlopen(req, timeout=5) as response:
                    if response.status == 200:
                        data = json.loads(response.read().decode())
                        works = data.get("works", [])
                        if works:
                            parsed_books = []
                            for item in works:
                                title = item.get("title", "Unknown Title")
                                authors = item.get("authors", [])
                                author_name = authors[0].get("name", "Unknown Author") if authors else "Unknown Author"
                                pub_year = item.get("first_publish_year") or 2020
                                parsed_books.append({
                                    "title": title,
                                    "author": author_name,
                                    "publication_year": int(pub_year),
                                })
                            logging.info(f"Successfully retrieved {len(parsed_books)} books from API via urllib.")
                            return parsed_books
        except Exception as e:
            logging.warning(f"Could not fetch from {url} due to: {e}")

    logging.info("Using local fallback dataset (offline mode / mock API response).")
    return FALLBACK_BOOKS


def init_db(db_path: str = DB_PATH) -> None:
    """Initializes SQLite database schema with necessary tables and indexes."""
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                publication_year INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(title, author)
            )
        """)
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_books_year ON books(publication_year)")
        conn.commit()


def store_books(books: List[Dict[str, Any]], db_path: str = DB_PATH) -> int:
    """
    Stores book records into SQLite table using parameterized queries
    to guarantee SQL injection safety. Uses INSERT OR REPLACE for idempotence.
    """
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        query = """
            INSERT INTO books (title, author, publication_year)
            VALUES (:title, :author, :publication_year)
            ON CONFLICT(title, author) DO UPDATE SET
                publication_year=excluded.publication_year
        """
        cursor.executemany(query, books)
        conn.commit()
        return len(books)


def display_stored_books(db_path: str = DB_PATH) -> None:
    """Retrieves and prints all stored books in a structured console table."""
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT id, title, author, publication_year, created_at FROM books ORDER BY id ASC")
        rows = cursor.fetchall()
        
        print("\n" + "=" * 90)
        print(f"{'ID':<4} | {'TITLE':<45} | {'AUTHOR':<25} | {'YEAR':<5}")
        print("-" * 90)
        for r in rows:
            title_truncated = (r["title"][:42] + "...") if len(r["title"]) > 45 else r["title"]
            author_truncated = (r["author"][:22] + "...") if len(r["author"]) > 25 else r["author"]
            print(f"{r['id']:<4} | {title_truncated:<45} | {author_truncated:<25} | {r['publication_year']:<5}")
        print("=" * 90)
        print(f"Total Books in Database: {len(rows)}\n")


def main():
    print("\n--- Problem Statement 1.1: API Data Retrieval and Storage ---")
    init_db(DB_PATH)
    books = fetch_books_from_api()
    stored_count = store_books(books, DB_PATH)
    logging.info(f"Successfully synchronized {stored_count} records into SQLite at {DB_PATH}")
    display_stored_books(DB_PATH)


if __name__ == "__main__":
    main()
