"""Standalone script to create all PostgreSQL tables and seed default credentials."""

from app.main import initialize_database

if __name__ == "__main__":
    initialize_database()
    print("CampusPulse PostgreSQL tables created and default accounts seeded successfully.")
