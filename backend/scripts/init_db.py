"""Standalone script to create all PostgreSQL tables and seed default credentials."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import initialize_database  # noqa: E402

if __name__ == "__main__":
    initialize_database()
    print("CampusPulse PostgreSQL tables created and default accounts seeded successfully.")
