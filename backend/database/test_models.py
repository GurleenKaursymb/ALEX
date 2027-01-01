
#!/usr/bin/env python3
"""Test ALEX's Neon database client and model layer."""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

project_root = Path(__file__).resolve().parents[2]
load_dotenv(project_root / ".env")

from src.models import Database


def main():
    print("ALEX NEON MODEL LAYER TEST")
    print("=" * 45)

    if not os.environ.get("DATABASE_URL"):
        print("ERROR: DATABASE_URL is missing.")
        sys.exit(1)

    database = None

    try:
        print("\n1. Initializing Database...")
        database = Database()
        print("   SUCCESS: Database initialized.")

        print("\n2. Testing instrument lookup...")
        instrument = database.instruments.find_by_symbol("SPY")

        if not instrument:
            print("   ERROR: SPY was not found.")
            sys.exit(1)

        print(f"   SUCCESS: Found {instrument['symbol']}")
        print(f"   Name: {instrument['name']}")

        print("\n3. Testing instrument listing...")
        instruments = database.instruments.find_all()

        print(f"   SUCCESS: Retrieved {len(instruments)} instruments.")

        if len(instruments) != 22:
            print("   WARNING: Expected 22 instruments.")

        print("\n4. Testing portfolio calculation...")
        result = database.positions.get_portfolio_value(
            "00000000-0000-0000-0000-000000000000"
        )

        print(f"   SUCCESS: Query executed.")
        print(f"   Result: {result}")

        print("\n" + "=" * 45)
        print("MODEL LAYER TEST COMPLETED.")

    except Exception as error:
        print(f"\nTEST FAILED: {type(error).__name__}: {error}")
        raise

    finally:
        if database and database.client:
            database.client.close()
            print("\nDatabase connection closed.")


if __name__ == "__main__":
    main()
