
#!/usr/bin/env python3
"""
Seed data for ALEX Financial Planner.
Loads popular ETF instruments into Neon PostgreSQL.
"""

import os
import sys
from pathlib import Path

import psycopg
from psycopg.rows import dict_row
from dotenv import load_dotenv
from pydantic import ValidationError

from src.schemas import InstrumentCreate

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

# Connect to Neon PostgreSQL.
client = psycopg.connect(
    database_url,
    sslmode="require",
    autocommit=True,
    connect_timeout=10,
    row_factory=dict_row,
)

# Define popular ETF instruments with realistic allocation data.
# All percentages should sum to 100 for each allocation type.
INSTRUMENTS = [
    # Core US Equity
    {
        "symbol": "SPY",
        "name": "SPDR S&P 500 ETF Trust",
        "instrument_type": "etf",
        "current_price": 450.25,
        "allocation_regions": {"north_america": 100},
        "allocation_sectors": {
            "technology": 28, "healthcare": 13, "financials": 13,
            "consumer_discretionary": 12, "industrials": 9,
            "communication": 9, "consumer_staples": 6, "energy": 4,
            "utilities": 3, "real_estate": 2, "materials": 1,
        },
        "allocation_asset_class": {"equity": 100},
    },
    {
        "symbol": "QQQ",
        "name": "Invesco QQQ Trust",
        "instrument_type": "etf",
        "current_price": 385.50,
        "allocation_regions": {"north_america": 100},
        "allocation_sectors": {
            "technology": 50, "communication": 17,
            "consumer_discretionary": 15, "healthcare": 8,
            "consumer_staples": 5, "industrials": 3, "other": 2,
        },
        "allocation_asset_class": {"equity": 100},
    },
    {
        "symbol": "IWM",
        "name": "iShares Russell 2000 ETF",
        "instrument_type": "etf",
        "current_price": 205.75,
        "allocation_regions": {"north_america": 100},
        "allocation_sectors": {
            "healthcare": 18, "financials": 17, "industrials": 16,
            "technology": 14, "consumer_discretionary": 12,
            "real_estate": 7, "energy": 6, "materials": 4,
            "consumer_staples": 3, "utilities": 2, "communication": 1,
        },
        "allocation_asset_class": {"equity": 100},
    },

    # International Equity
    {
        "symbol": "VEA",
        "name": "Vanguard FTSE Developed Markets ETF",
        "instrument_type": "etf",
        "current_price": 48.30,
        "allocation_regions": {"europe": 60, "asia": 35, "oceania": 5},
        "allocation_sectors": {
            "financials": 18, "industrials": 14, "healthcare": 12,
            "consumer_discretionary": 11, "technology": 10,
            "consumer_staples": 9, "materials": 8, "energy": 6,
            "communication": 5, "utilities": 4, "real_estate": 3,
        },
        "allocation_asset_class": {"equity": 100},
    },
    {
        "symbol": "VWO",
        "name": "Vanguard FTSE Emerging Markets ETF",
        "instrument_type": "etf",
        "current_price": 42.15,
        "allocation_regions": {
            "asia": 75, "latin_america": 10, "africa": 8, "europe": 7,
        },
        "allocation_sectors": {
            "technology": 22, "financials": 20,
            "consumer_discretionary": 15, "communication": 10,
            "energy": 8, "materials": 7, "industrials": 6,
            "consumer_staples": 5, "healthcare": 4,
            "utilities": 2, "real_estate": 1,
        },
        "allocation_asset_class": {"equity": 100},
    },
    {
        "symbol": "EFA",
        "name": "iShares MSCI EAFE ETF",
        "instrument_type": "etf",
        "current_price": 75.80,
        "allocation_regions": {"europe": 65, "asia": 35},
        "allocation_sectors": {
            "financials": 17, "industrials": 15, "healthcare": 13,
            "consumer_discretionary": 12, "consumer_staples": 10,
            "technology": 9, "materials": 8, "energy": 5,
            "communication": 5, "utilities": 3, "real_estate": 3,
        },
        "allocation_asset_class": {"equity": 100},
    },

    # Fixed Income
    {
        "symbol": "AGG",
        "name": "iShares Core U.S. Aggregate Bond ETF",
        "instrument_type": "bond_fund",
        "current_price": 98.20,
        "allocation_regions": {"north_america": 100},
        "allocation_sectors": {
            "treasury": 40, "corporate": 25,
            "mortgage": 28, "government_related": 7,
        },
        "allocation_asset_class": {"fixed_income": 100},
    },
    {
        "symbol": "BND",
        "name": "Vanguard Total Bond Market ETF",
        "instrument_type": "bond_fund",
        "current_price": 72.50,
        "allocation_regions": {"north_america": 100},
        "allocation_sectors": {
            "treasury": 42, "corporate": 24,
            "mortgage": 27, "government_related": 7,
        },
        "allocation_asset_class": {"fixed_income": 100},
    },
    {
        "symbol": "TLT",
        "name": "iShares 20+ Year Treasury Bond ETF",
        "instrument_type": "bond_fund",
        "current_price": 92.30,
        "allocation_regions": {"north_america": 100},
        "allocation_sectors": {"treasury": 100},
        "allocation_asset_class": {"fixed_income": 100},
    },
    {
        "symbol": "HYG",
        "name": "iShares iBoxx High Yield Corporate Bond ETF",
        "instrument_type": "bond_fund",
        "current_price": 76.85,
        "allocation_regions": {
            "north_america": 95, "international": 5,
        },
        "allocation_sectors": {"corporate": 100},
        "allocation_asset_class": {"fixed_income": 100},
    },

    # Sector ETFs
    {
        "symbol": "XLK",
        "name": "Technology Select Sector SPDR Fund",
        "instrument_type": "etf",
        "current_price": 175.40,
        "allocation_regions": {"north_america": 100},
        "allocation_sectors": {"technology": 100},
        "allocation_asset_class": {"equity": 100},
    },
    {
        "symbol": "XLV",
        "name": "Health Care Select Sector SPDR Fund",
        "instrument_type": "etf",
        "current_price": 135.60,
        "allocation_regions": {"north_america": 100},
        "allocation_sectors": {"healthcare": 100},
        "allocation_asset_class": {"equity": 100},
    },
    {
        "symbol": "XLF",
        "name": "Financial Select Sector SPDR Fund",
        "instrument_type": "etf",
        "current_price": 38.25,
        "allocation_regions": {"north_america": 100},
        "allocation_sectors": {"financials": 100},
        "allocation_asset_class": {"equity": 100},
    },
    {
        "symbol": "XLE",
        "name": "Energy Select Sector SPDR Fund",
        "instrument_type": "etf",
        "current_price": 85.90,
        "allocation_regions": {"north_america": 100},
        "allocation_sectors": {"energy": 100},
        "allocation_asset_class": {"equity": 100},
    },

    # Real Estate
    {
        "symbol": "VNQ",
        "name": "Vanguard Real Estate ETF",
        "instrument_type": "etf",
        "current_price": 82.45,
        "allocation_regions": {"north_america": 100},
        "allocation_sectors": {"real_estate": 100},
        "allocation_asset_class": {"real_estate": 100},
    },

    # Commodities
    {
        "symbol": "GLD",
        "name": "SPDR Gold Shares",
        "instrument_type": "etf",
        "current_price": 195.70,
        "allocation_regions": {"global": 100},
        "allocation_sectors": {"commodities": 100},
        "allocation_asset_class": {"commodities": 100},
    },
    {
        "symbol": "SLV",
        "name": "iShares Silver Trust",
        "instrument_type": "etf",
        "current_price": 22.40,
        "allocation_regions": {"global": 100},
        "allocation_sectors": {"commodities": 100},
        "allocation_asset_class": {"commodities": 100},
    },

    # Mixed/Balanced
    {
        "symbol": "AOR",
        "name": "iShares Core Growth Allocation ETF",
        "instrument_type": "etf",
        "current_price": 48.90,
        "allocation_regions": {
            "north_america": 60, "international": 40,
        },
        "allocation_sectors": {"diversified": 100},
        "allocation_asset_class": {"equity": 60, "fixed_income": 40},
    },
    {
        "symbol": "AOA",
        "name": "iShares Core Aggressive Allocation ETF",
        "instrument_type": "etf",
        "current_price": 65.15,
        "allocation_regions": {
            "north_america": 55, "international": 45,
        },
        "allocation_sectors": {"diversified": 100},
        "allocation_asset_class": {"equity": 80, "fixed_income": 20},
    },

    # Growth ETFs
    {
        "symbol": "VUG",
        "name": "Vanguard Growth ETF",
        "instrument_type": "etf",
        "current_price": 312.80,
        "allocation_regions": {"north_america": 100},
        "allocation_sectors": {
            "technology": 45, "consumer_discretionary": 18,
            "healthcare": 12, "industrials": 10,
            "communication": 8, "financials": 4, "other": 3,
        },
        "allocation_asset_class": {"equity": 100},
    },

    # Value ETFs
    {
        "symbol": "VTV",
        "name": "Vanguard Value ETF",
        "instrument_type": "etf",
        "current_price": 152.60,
        "allocation_regions": {"north_america": 100},
        "allocation_sectors": {
            "financials": 20, "healthcare": 18, "industrials": 12,
            "consumer_staples": 11, "energy": 10, "utilities": 8,
            "communication": 7, "materials": 6, "technology": 5,
            "other": 3,
        },
        "allocation_asset_class": {"equity": 100},
    },

    # Dividend ETFs
    {
        "symbol": "VIG",
        "name": "Vanguard Dividend Appreciation ETF",
        "instrument_type": "etf",
        "current_price": 168.90,
        "allocation_regions": {"north_america": 100},
        "allocation_sectors": {
            "technology": 22, "healthcare": 16, "financials": 14,
            "consumer_staples": 13, "industrials": 12,
            "consumer_discretionary": 10, "utilities": 5,
            "materials": 4, "other": 4,
        },
        "allocation_asset_class": {"equity": 100},
    },
]


def verify_allocations(instrument):
    """Validate instrument allocations using Pydantic."""

    try:
        InstrumentCreate(**instrument)
        return []
    except ValidationError as error:
        errors = []

        for item in error.errors():
            field = ".".join(str(part) for part in item["loc"])
            errors.append(f"{field}: {item['msg']}")

        return errors


def insert_instrument(instrument_data):
    """Validate and insert or update one instrument."""

    try:
        instrument = InstrumentCreate(**instrument_data)
        validated = instrument.model_dump()

        sql = """
            INSERT INTO instruments (
                symbol,
                name,
                instrument_type,
                current_price,
                allocation_regions,
                allocation_sectors,
                allocation_asset_class
            )
            VALUES (
                %(symbol)s,
                %(name)s,
                %(instrument_type)s,
                %(current_price)s,
                %(allocation_regions)s::jsonb,
                %(allocation_sectors)s::jsonb,
                %(allocation_asset_class)s::jsonb
            )
            ON CONFLICT (symbol) DO UPDATE SET
                name = EXCLUDED.name,
                instrument_type = EXCLUDED.instrument_type,
                current_price = EXCLUDED.current_price,
                allocation_regions = EXCLUDED.allocation_regions,
                allocation_sectors = EXCLUDED.allocation_sectors,
                allocation_asset_class = EXCLUDED.allocation_asset_class,
                updated_at = NOW()
        """

        parameters = {
            "symbol": validated["symbol"],
            "name": validated["name"],
            "instrument_type": validated["instrument_type"],
            "current_price": validated.get("current_price", 0),
            "allocation_regions": psycopg.types.json.Jsonb(
                validated["allocation_regions"]
            ),
            "allocation_sectors": psycopg.types.json.Jsonb(
                validated["allocation_sectors"]
            ),
            "allocation_asset_class": psycopg.types.json.Jsonb(
                validated["allocation_asset_class"]
            ),
        }

        client.execute(sql, parameters)
        return True

    except ValidationError as error:
        print(f"    Validation error: {error}")
        return False

    except psycopg.Error as error:
        print(f"    Database error: {str(error)[:200]}")
        return False


def main():
    """Validate and load all ETF instruments."""

    try:
        print("Seeding ALEX instrument data")
        print("=" * 50)
        print(f"Loading {len(INSTRUMENTS)} instruments...")

        # Validate all instruments before inserting anything.
        print("\nVerifying allocation data...")

        all_valid = True

        for instrument in INSTRUMENTS:
            errors = verify_allocations(instrument)

            if errors:
                print(
                    f"  {instrument['symbol']}: "
                    f"{', '.join(errors)}"
                )
                all_valid = False

        if not all_valid:
            print("\nSome instruments have invalid allocations.")
            sys.exit(1)

        print("All allocations are valid!")

        # Insert instruments.
        print("\nInserting instruments...")
        success_count = 0

        for index, instrument in enumerate(INSTRUMENTS, 1):
            print(
                f"  [{index}/{len(INSTRUMENTS)}] "
                f"{instrument['symbol']}: {instrument['name'][:40]}..."
            )

            if insert_instrument(instrument):
                print("    Success")
                success_count += 1
            else:
                print("    Failed")

        print("\n" + "=" * 50)
        print(
            f"Seeding complete: {success_count}/"
            f"{len(INSTRUMENTS)} instruments loaded"
        )

        # Verify the database contents.
        print("\nVerifying database data...")

        with client.cursor() as cursor:
            cursor.execute(
                "SELECT COUNT(*) AS count FROM instruments"
            )
            count = cursor.fetchone()["count"]

            print(f"Database contains {count} instruments.")

            cursor.execute(
                """
                SELECT symbol, name
                FROM instruments
                ORDER BY symbol
                LIMIT 5
                """
            )

            print("\nSample instruments:")

            for record in cursor.fetchall():
                print(f"  - {record['symbol']}: {record['name']}")

        if success_count == len(INSTRUMENTS):
            print("\nAll seed data loaded successfully!")
        else:
            print("\nSome instruments failed to load.")
            sys.exit(1)

    finally:
        client.close()


if __name__ == "__main__":
    main()
