
#!/usr/bin/env python3
"""
Database migration runner for Neon PostgreSQL.
Creates ALEX tables, indexes, functions, and triggers.
"""

import os
import sys
import re
from pathlib import Path

import psycopg
from dotenv import load_dotenv

sys.stdout.reconfigure(encoding="utf-8")

# Load the project root .env file.
project_root = Path(__file__).resolve().parents[2]
load_dotenv(project_root / ".env")

database_url = os.environ.get("DATABASE_URL")

if not database_url:
    raise ValueError(
        "DATABASE_URL is missing. "
        "Add your Neon PostgreSQL connection string to the project root .env file."
    )

# Define database statements in execution order.
statements = [
    # Extension
    'CREATE EXTENSION IF NOT EXISTS "uuid-ossp"',

    # Tables
    """CREATE TABLE IF NOT EXISTS users (
        clerk_user_id VARCHAR(255) PRIMARY KEY,
        display_name VARCHAR(255),
        years_until_retirement INTEGER,
        target_retirement_income DECIMAL(12,2),
        asset_class_targets JSONB DEFAULT '{"equity": 70, "fixed_income": 30}',
        region_targets JSONB DEFAULT '{"north_america": 50, "international": 50}',
        created_at TIMESTAMP DEFAULT NOW(),
        updated_at TIMESTAMP DEFAULT NOW()
    )""",

    """CREATE TABLE IF NOT EXISTS instruments (
        symbol VARCHAR(20) PRIMARY KEY,
        name VARCHAR(255) NOT NULL,
        instrument_type VARCHAR(50),
        current_price DECIMAL(12,4),
        allocation_regions JSONB DEFAULT '{}',
        allocation_sectors JSONB DEFAULT '{}',
        allocation_asset_class JSONB DEFAULT '{}',
        created_at TIMESTAMP DEFAULT NOW(),
        updated_at TIMESTAMP DEFAULT NOW()
    )""",

    """CREATE TABLE IF NOT EXISTS accounts (
        id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
        clerk_user_id VARCHAR(255) REFERENCES users(clerk_user_id) ON DELETE CASCADE,
        account_name VARCHAR(255) NOT NULL,
        account_purpose TEXT,
        cash_balance DECIMAL(12,2) DEFAULT 0,
        cash_interest DECIMAL(5,4) DEFAULT 0,
        created_at TIMESTAMP DEFAULT NOW(),
        updated_at TIMESTAMP DEFAULT NOW()
    )""",

    """CREATE TABLE IF NOT EXISTS positions (
        id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
        account_id UUID REFERENCES accounts(id) ON DELETE CASCADE,
        symbol VARCHAR(20) REFERENCES instruments(symbol),
        quantity DECIMAL(20,8) NOT NULL,
        as_of_date DATE DEFAULT CURRENT_DATE,
        created_at TIMESTAMP DEFAULT NOW(),
        updated_at TIMESTAMP DEFAULT NOW(),
        UNIQUE(account_id, symbol)
    )""",

    """CREATE TABLE IF NOT EXISTS jobs (
        id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
        clerk_user_id VARCHAR(255) REFERENCES users(clerk_user_id) ON DELETE CASCADE,
        job_type VARCHAR(50) NOT NULL,
        status VARCHAR(20) DEFAULT 'pending',
        request_payload JSONB,
        report_payload JSONB,
        charts_payload JSONB,
        retirement_payload JSONB,
        summary_payload JSONB,
        error_message TEXT,
        created_at TIMESTAMP DEFAULT NOW(),
        started_at TIMESTAMP,
        completed_at TIMESTAMP,
        updated_at TIMESTAMP DEFAULT NOW()
    )""",

    # Indexes
    "CREATE INDEX IF NOT EXISTS idx_accounts_user ON accounts(clerk_user_id)",
    "CREATE INDEX IF NOT EXISTS idx_positions_account ON positions(account_id)",
    "CREATE INDEX IF NOT EXISTS idx_positions_symbol ON positions(symbol)",
    "CREATE INDEX IF NOT EXISTS idx_jobs_user ON jobs(clerk_user_id)",
    "CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status)",

    # Function for automatic timestamps
    """CREATE OR REPLACE FUNCTION update_updated_at_column()
    RETURNS TRIGGER AS $$
    BEGIN
        NEW.updated_at = NOW();
        RETURN NEW;
    END;
    $$ LANGUAGE plpgsql""",

    # Triggers
    """CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users
        FOR EACH ROW EXECUTE FUNCTION update_updated_at_column()""",

    """CREATE TRIGGER update_instruments_updated_at BEFORE UPDATE ON instruments
        FOR EACH ROW EXECUTE FUNCTION update_updated_at_column()""",

    """CREATE TRIGGER update_accounts_updated_at BEFORE UPDATE ON accounts
        FOR EACH ROW EXECUTE FUNCTION update_updated_at_column()""",

    """CREATE TRIGGER update_positions_updated_at BEFORE UPDATE ON positions
        FOR EACH ROW EXECUTE FUNCTION update_updated_at_column()""",

    """CREATE TRIGGER update_jobs_updated_at BEFORE UPDATE ON jobs
        FOR EACH ROW EXECUTE FUNCTION update_updated_at_column()""",
]


def get_statement_type(stmt):
    """Identify the type of database statement."""

    upper_stmt = stmt.upper()

    if "CREATE TABLE" in upper_stmt:
        return "table"
    if "CREATE INDEX" in upper_stmt:
        return "index"
    if "CREATE TRIGGER" in upper_stmt:
        return "trigger"
    if "CREATE FUNCTION" in upper_stmt:
        return "function"
    if "CREATE EXTENSION" in upper_stmt:
        return "extension"

    return "statement"


def run_migrations():
    """Execute all migration statements against Neon PostgreSQL."""

    print("Running Neon database migrations...")
    print("=" * 50)

    success_count = 0
    error_count = 0

    connection = None

    try:
        connection = psycopg.connect(
            database_url,
            sslmode="require",
            autocommit=True,
            connect_timeout=10,
        )

        print("Connected to Neon PostgreSQL successfully.")

        for i, stmt in enumerate(statements, 1):
            stmt_type = get_statement_type(stmt)

            first_line = next(
                line for line in stmt.split("\n") if line.strip()
            )[:60]

            print(
                f"\n[{i}/{len(statements)}] Creating {stmt_type}..."
            )
            print(f"    {first_line}...")

            try:
                # Recreate existing triggers safely.
                if stmt_type == "trigger":
                    match = re.search(
                        r"CREATE\s+TRIGGER\s+(\w+).*?\bON\s+(\w+)",
                        stmt,
                        re.IGNORECASE | re.DOTALL,
                    )

                    if not match:
                        raise ValueError(
                            f"Could not parse trigger statement: {stmt}"
                        )

                    trigger_name, table_name = match.groups()

                    connection.execute(
                        f"DROP TRIGGER IF EXISTS {trigger_name} "
                        f"ON {table_name}"
                    )

                connection.execute(stmt)

                print("    Success")
                success_count += 1

            except (psycopg.Error, ValueError) as error:
                print(f"    ERROR: {str(error)[:200]}")
                error_count += 1

    except psycopg.Error as error:
        print(f"\nDatabase connection failed: {error}")
        error_count += 1

    finally:
        if connection is not None:
            connection.close()
            print("\nDatabase connection closed.")

    print("\n" + "=" * 50)
    print(
        f"Migration complete: {success_count} successful, "
        f"{error_count} errors"
    )

    if error_count == 0:
        print("\nAll migrations completed successfully!")
        print("\nNext steps:")
        print("1. Load seed data using seed_data.py")
        print("2. Verify the database.")
    else:
        print("\nSome migrations failed. Review the errors above.")
        sys.exit(1)


if __name__ == "__main__":
    run_migrations()
