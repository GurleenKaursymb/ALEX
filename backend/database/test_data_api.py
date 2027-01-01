
#!/usr/bin/env python3
"""
Test Neon PostgreSQL connection.

Checks:
- Database connection
- PostgreSQL server response
- Current database
- Existing tables
"""

import os
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv

sys.stdout.reconfigure(encoding="utf-8")

# Load the project root .env file.
project_root = Path(__file__).resolve().parents[2]
load_dotenv(project_root / ".env")

database_url = os.environ.get("DATABASE_URL")


def main():
    print("ALEX NEON DATABASE CONNECTION TEST")
    print("=" * 50)

    if not database_url:
        print("ERROR: DATABASE_URL is missing from the project root .env.")
        sys.exit(1)

    connection = None

    try:
        print("\n1. Connecting to Neon PostgreSQL...")

        connection = psycopg.connect(
            database_url,
            sslmode="require",
            connect_timeout=15,
            row_factory=psycopg.rows.dict_row,
        )

        print("   SUCCESS: Connected to Neon!")

        # Test PostgreSQL response and identify the database.
        print("\n2. Testing PostgreSQL server...")

        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    1 AS test_connection,
                    current_database() AS database_name,
                    current_timestamp AS server_time,
                    version() AS server_version
                """
            )

            result = cursor.fetchone()

        print("   SUCCESS: PostgreSQL responded.")
        print(f"   Database: {result['database_name']}")
        print(f"   Server time: {result['server_time']}")
        print(f"   PostgreSQL: {result['server_version'].split(',')[0]}")

        # Check existing tables.
        print("\n3. Checking existing tables...")

        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public'
                  AND table_type = 'BASE TABLE'
                ORDER BY table_name
                """
            )

            tables = cursor.fetchall()

        if tables:
            print(f"   Found {len(tables)} existing tables:")

            for table in tables:
                print(f"      - {table['table_name']}")
        else:
            print("   No tables found yet.")
            print("   This is normal before running migrations.")

        # Check database size.
        print("\n4. Checking database information...")

        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT pg_size_pretty(
                    pg_database_size(current_database())
                ) AS database_size
                """
            )

            result = cursor.fetchone()

        print(f"   Database size: {result['database_size']}")

        print("\n" + "=" * 50)
        print("SUCCESS: Neon connection test passed!")

        if tables:
            print("Existing database tables are accessible.")
        else:
            print("Next step: Run the database migrations.")

        return True

    except psycopg.Error as error:
        print("\nDATABASE CONNECTION FAILED")
        print(f"Error: {error}")
        return False

    finally:
        if connection is not None:
            connection.close()
            print("\nDatabase connection closed.")


if __name__ == "__main__":
    success = main()

    if not success:
        sys.exit(1)
