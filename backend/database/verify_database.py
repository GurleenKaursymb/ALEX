
#!/usr/bin/env python3
"""
Comprehensive database verification script for Neon PostgreSQL.

Verifies:
- All expected tables exist
- Record counts
- Sample instruments
- Allocation percentages
- Asset class distribution
- Database indexes
- Database triggers
"""

import os
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

sys.stdout.reconfigure(encoding="utf-8")

# Load the project root .env file.
project_root = Path(__file__).resolve().parents[2]
load_dotenv(project_root / ".env")

database_url = os.environ.get("DATABASE_URL")

if not database_url:
    raise ValueError(
        "DATABASE_URL is missing. "
        "Configure your Neon connection string in the project root .env file."
    )


EXPECTED_TABLES = {
    "users",
    "instruments",
    "accounts",
    "positions",
    "jobs",
}


def main():
    """Run all database verification checks."""

    print("DATABASE VERIFICATION REPORT")
    print("=" * 70)

    connection = None
    errors = []

    try:
        connection = psycopg.connect(
            database_url,
            sslmode="require",
            connect_timeout=10,
            row_factory=dict_row,
        )

        print("Connected to Neon PostgreSQL successfully.")

        def execute_query(sql, description):
            """Execute a query and return dictionary rows."""

            print(f"\n{description}")
            print("-" * 50)

            try:
                with connection.cursor() as cursor:
                    cursor.execute(sql)
                    return cursor.fetchall()

            except psycopg.Error as error:
                message = str(error)
                print(f"ERROR: {message[:200]}")
                errors.append(f"{description}: {message}")
                return None

        # 1. Show all tables and verify expected tables.
        rows = execute_query(
            """
            SELECT
                table_name,
                pg_size_pretty(
                    pg_total_relation_size(
                        quote_ident(table_name)::regclass
                    )
                ) AS size
            FROM information_schema.tables
            WHERE table_schema = 'public'
              AND table_type = 'BASE TABLE'
            ORDER BY table_name
            """,
            "1. ALL TABLES IN DATABASE",
        )

        tables_ready = False

        if rows is not None:
            print(f"Found {len(rows)} tables:\n")

            actual_tables = {row["table_name"] for row in rows}

            for row in rows:
                print(
                    f"  {row['table_name']:<20} "
                    f"Size: {row['size']}"
                )

            missing = EXPECTED_TABLES - actual_tables

            if missing:
                errors.append(
                    f"Missing tables: {', '.join(sorted(missing))}"
                )
                print(f"Missing tables: {', '.join(sorted(missing))}")
            else:
                tables_ready = True
                print("All five expected tables exist.")

        if not tables_ready:
            print(
                "\nSkipping table-dependent checks because "
                "the expected tables are not all available."
            )
        else:
            # 2. Count records in each table.
            rows = execute_query(
                """
                SELECT 'users' AS table_name, COUNT(*) AS count FROM users
                UNION ALL
                SELECT 'instruments', COUNT(*) FROM instruments
                UNION ALL
                SELECT 'accounts', COUNT(*) FROM accounts
                UNION ALL
                SELECT 'positions', COUNT(*) FROM positions
                UNION ALL
                SELECT 'jobs', COUNT(*) FROM jobs
                ORDER BY table_name
                """,
                "2. RECORD COUNTS PER TABLE",
            )

            if rows is not None:
                print("\nTable record counts:\n")

                for row in rows:
                    status = (
                        "OK"
                        if row["table_name"] == "instruments"
                        and row["count"] > 0
                        else "INFO"
                    )

                    print(
                        f"  {status:<5} {row['table_name']:<20} "
                        f"{row['count']:,} records"
                    )

                instrument_count = next(
                    row["count"]
                    for row in rows
                    if row["table_name"] == "instruments"
                )

                if instrument_count == 0:
                    errors.append(
                        "No instruments found in the database."
                    )

            # 3. Sample instruments.
            rows = execute_query(
                """
                SELECT
                    symbol,
                    name,
                    instrument_type,
                    allocation_asset_class::text AS asset_class
                FROM instruments
                ORDER BY symbol
                LIMIT 10
                """,
                "3. SAMPLE INSTRUMENTS",
            )

            if rows is not None:
                print("\nSymbol | Name | Type | Asset Class")

                for row in rows:
                    print(
                        f"{row['symbol']:<6} | "
                        f"{row['name'][:35]:<35} | "
                        f"{str(row['instrument_type']):<10} | "
                        f"{row['asset_class']}"
                    )

            # 4. Verify allocation sums.
            rows = execute_query(
                """
                SELECT
                    symbol,
                    (
                        SELECT SUM(value::numeric)
                        FROM jsonb_each_text(allocation_regions)
                    ) AS regions_sum,
                    (
                        SELECT SUM(value::numeric)
                        FROM jsonb_each_text(allocation_sectors)
                    ) AS sectors_sum,
                    (
                        SELECT SUM(value::numeric)
                        FROM jsonb_each_text(allocation_asset_class)
                    ) AS asset_sum
                FROM instruments
                WHERE symbol IN ('SPY', 'QQQ', 'BND', 'VEA', 'GLD')
                ORDER BY symbol
                """,
                "4. ALLOCATION VALIDATION",
            )

            if rows is not None:
                print("\nSymbol | Regions | Sectors | Assets | Status")

                for row in rows:
                    regions = float(row["regions_sum"] or 0)
                    sectors = float(row["sectors_sum"] or 0)
                    assets = float(row["asset_sum"] or 0)

                    valid = (
                        regions == 100
                        and sectors == 100
                        and assets == 100
                    )

                    status = "Valid" if valid else "INVALID"

                    print(
                        f"{row['symbol']:<6} | "
                        f"{regions:>7.1f}% | "
                        f"{sectors:>7.1f}% | "
                        f"{assets:>6.1f}% | {status}"
                    )

                    if not valid:
                        errors.append(
                            f"Invalid allocation percentages for "
                            f"{row['symbol']}."
                        )

            # 5. Asset class distribution.
            rows = execute_query(
                """
                SELECT
                    COUNT(*) FILTER (
                        WHERE (allocation_asset_class->>'equity')::numeric = 100
                    ) AS pure_equity,

                    COUNT(*) FILTER (
                        WHERE (allocation_asset_class->>'fixed_income')::numeric = 100
                    ) AS pure_bonds,

                    COUNT(*) FILTER (
                        WHERE (allocation_asset_class->>'real_estate')::numeric = 100
                    ) AS real_estate,

                    COUNT(*) FILTER (
                        WHERE (allocation_asset_class->>'commodities')::numeric = 100
                    ) AS commodities,

                    COUNT(*) FILTER (
                        WHERE jsonb_typeof(allocation_asset_class) = 'object'
                        AND (
                            SELECT COUNT(*)
                            FROM jsonb_object_keys(allocation_asset_class)
                        ) > 1
                    ) AS mixed,

                    COUNT(*) AS total
                FROM instruments
                """,
                "5. ASSET CLASS DISTRIBUTION",
            )

            if rows is not None:
                row = rows[0]

                print("\nInstrument breakdown:\n")
                print(f"  Pure Equity ETFs:      {row['pure_equity']:>3}")
                print(f"  Pure Bond Funds:       {row['pure_bonds']:>3}")
                print(f"  Real Estate ETFs:      {row['real_estate']:>3}")
                print(f"  Commodity ETFs:        {row['commodities']:>3}")
                print(f"  Mixed Allocation ETFs: {row['mixed']:>3}")
                print(f"  TOTAL INSTRUMENTS:     {row['total']:>3}")

            # 6. Check indexes.
            rows = execute_query(
                """
                SELECT schemaname, tablename, indexname
                FROM pg_indexes
                WHERE schemaname = 'public'
                  AND indexname LIKE 'idx_%'
                ORDER BY tablename, indexname
                """,
                "6. DATABASE INDEXES",
            )

            if rows is not None:
                print(f"Found {len(rows)} custom indexes.")

                for row in rows:
                    print(
                        f"  {row['tablename']}: {row['indexname']}"
                    )

            # 7. Check triggers.
            rows = execute_query(
                """
                SELECT trigger_name, event_object_table
                FROM information_schema.triggers
                WHERE trigger_schema = 'public'
                ORDER BY event_object_table
                """,
                "7. DATABASE TRIGGERS",
            )

            if rows is not None:
                print(f"Found {len(rows)} triggers.")

                for row in rows:
                    print(
                        f"  {row['event_object_table']}: "
                        f"{row['trigger_name']}"
                    )

                if len(rows) < 5:
                    errors.append(
                        "Fewer than five timestamp triggers were found."
                    )

    except psycopg.Error as error:
        print(f"\nDatabase connection or verification error: {error}")
        errors.append(str(error))

    finally:
        if connection is not None:
            connection.close()

    # Final summary.
    print("\n" + "=" * 70)
    print("DATABASE VERIFICATION SUMMARY")
    print("=" * 70)

    if errors:
        print(f"Verification found {len(errors)} issue(s):")

        for error in errors:
            print(f"  - {error}")

        print("\nDatabase verification needs attention.")
        sys.exit(1)

    print("All verification checks passed.")
    print("The database structure and inspected data look correct.")


if __name__ == "__main__":
    main()
