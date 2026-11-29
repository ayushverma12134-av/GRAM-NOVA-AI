
import sqlite3
from pathlib import Path

# =====================================
# GRAM NOVA AI - DATABASE CONFIGURATION
# =====================================

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "gram_nova.db"


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


# =====================================
# CREATE DATABASE TABLES
# =====================================

def create_tables():

    connection = get_connection()
    cursor = connection.cursor()

    # Government Schemes
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS government_schemes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            eligibility TEXT,
            benefits TEXT,
            official_link TEXT
        )
    """)

    # Farmer Assistance
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS farmer_help (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            category TEXT,
            description TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Health Services
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS health_services (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            category TEXT,
            description TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Village Directory
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS village_directory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            village_name TEXT NOT NULL,
            district TEXT NOT NULL,
            state TEXT NOT NULL,
            category TEXT NOT NULL,
            facility_name TEXT NOT NULL,
            description TEXT,
            address TEXT,
            contact TEXT,
            source TEXT,
            submitted_by TEXT,
            status TEXT NOT NULL DEFAULT 'Pending'
                CHECK(status IN ('Pending', 'Approved', 'Rejected')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # =====================================
    # COMPLAINT MANAGEMENT SYSTEM
    # =====================================

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            complaint_id TEXT UNIQUE,
            name TEXT,
            village TEXT,
            category TEXT,
            description TEXT,
            status TEXT NOT NULL DEFAULT 'Pending',
            admin_remark TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # =====================================
    # MIGRATE OLD COMPLAINT TABLE
    # =====================================

    cursor.execute("PRAGMA table_info(complaints)")

    existing_columns = {
        column["name"] for column in cursor.fetchall()
    }

    required_columns = {
        "complaint_id": "TEXT",
        "name": "TEXT",
        "village": "TEXT",
        "category": "TEXT",
        "description": "TEXT",
        "status": "TEXT DEFAULT 'Pending'",
        "admin_remark": "TEXT DEFAULT ''",
        "created_at": "TIMESTAMP",
        "updated_at": "TIMESTAMP"
    }

    for column_name, column_type in required_columns.items():

        if column_name not in existing_columns:

            cursor.execute(
                f"ALTER TABLE complaints ADD COLUMN {column_name} {column_type}"
            )

    # Complaint Status History
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS complaint_status_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            complaint_id TEXT NOT NULL,
            status TEXT NOT NULL,
            remark TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # =====================================
    # DATABASE INDEXES
    # =====================================

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_village_location
        ON village_directory (village_name, district, state)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_village_status
        ON village_directory (status)
    """)

    # Create complaint ID index only after migration
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_complaint_id
        ON complaints (complaint_id)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_complaint_status
        ON complaints (status)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_complaint_history
        ON complaint_status_history (complaint_id)
    """)

    connection.commit()
    connection.close()


# =====================================
# SEED GOVERNMENT SCHEMES
# =====================================

def seed_government_schemes():

    schemes = [
        (
            "PM-KISAN",
            "A Central Government scheme providing income support to eligible farmer families.",
            "Eligibility depends on the scheme rules and applicable exclusions.",
            "Eligible beneficiaries receive financial assistance as per current scheme guidelines.",
            "https://pmkisan.gov.in/"
        ),
        (
            "Ayushman Bharat PM-JAY",
            "A government health assurance scheme providing eligible families access to covered hospital care.",
            "Eligibility is determined by the official beneficiary database and scheme rules.",
            "Eligible families can receive health coverage as per current PM-JAY guidelines.",
            "https://pmjay.gov.in/"
        ),
        (
            "Pradhan Mantri Awas Yojana - Urban",
            "A government housing initiative supporting eligible beneficiaries in urban areas.",
            "Eligibility depends on the applicable scheme guidelines and beneficiary criteria.",
            "Housing assistance is provided according to the applicable scheme component.",
            "https://pmay-urban.gov.in/"
        ),
        (
            "National Scholarship Portal",
            "A platform providing information and access to various government scholarship schemes.",
            "Eligibility varies according to the individual scholarship.",
            "Eligible students may apply for scholarships under applicable schemes.",
            "https://scholarships.gov.in/"
        )
    ]

    connection = get_connection()
    cursor = connection.cursor()

    for scheme in schemes:

        cursor.execute(
            "SELECT id FROM government_schemes WHERE title = ?",
            (scheme[0],)
        )

        if cursor.fetchone() is None:

            cursor.execute("""
                INSERT INTO government_schemes
                (title, description, eligibility, benefits, official_link)
                VALUES (?, ?, ?, ?, ?)
            """, scheme)

    connection.commit()
    connection.close()


# =====================================
# SEED FARMER ASSISTANCE SERVICES
# =====================================

def seed_farmer_help():

    services = [
        (
            "Crop Information",
            "Agriculture",
            "Get general information about different crops, crop seasons, cultivation practices and crop planning."
        ),
        (
            "Soil Health Guidance",
            "Soil",
            "Learn about soil testing, soil health reports and the importance of balanced soil nutrients. Contact an agriculture expert for crop-specific advice."
        ),
        (
            "Pest and Disease Awareness",
            "Crop Protection",
            "Understand common signs of crop pests and diseases. Seek advice from a qualified agriculture officer before choosing any treatment."
        ),
        (
            "Weather Planning",
            "Weather",
            "Learn how weather conditions can affect farming activities. Check an official weather service for current forecasts and alerts."
        ),
        (
            "Mandi and Market Information",
            "Market",
            "Find information about agricultural markets and crop prices. Check official e-NAM or Agmarknet sources for current market rates."
        ),
        (
            "Agriculture Government Schemes",
            "Government Schemes",
            "Explore government support programmes for farmers and check their latest eligibility conditions on official government portals."
        )
    ]

    connection = get_connection()
    cursor = connection.cursor()

    for service in services:

        cursor.execute(
            "SELECT id FROM farmer_help WHERE title = ?",
            (service[0],)
        )

        if cursor.fetchone() is None:

            cursor.execute("""
                INSERT INTO farmer_help
                (title, category, description)
                VALUES (?, ?, ?)
            """, service)

    connection.commit()
    connection.close()


# =====================================
# SEED HEALTH SERVICES
# =====================================

def seed_health_services():

    services = [
        (
            "Doctor Information",
            "Healthcare",
            "Learn how to access qualified doctors and local health facilities. Contact an authorized health centre for medical advice."
        ),
        (
            "Emergency Assistance",
            "Emergency",
            "For emergencies in India, call 112. Ambulance service 108 is available in supported areas."
        ),
        (
            "Medicine Awareness",
            "Medicines",
            "Learn about medicine safety, reading medicine labels and following instructions from qualified healthcare professionals. Do not start or change medicines without professional advice."
        ),
        (
            "Vaccination Information",
            "Vaccination",
            "Get general information about recommended vaccination programmes for children and adults. Consult a healthcare professional for an appropriate schedule."
        ),
        (
            "Government Hospitals",
            "Hospitals",
            "Learn how to find government hospitals and public health centres in your area. Confirm facility availability directly before visiting."
        ),
        (
            "Government Health Schemes",
            "Health Schemes",
            "Explore government healthcare programmes such as Ayushman Bharat PM-JAY. Check beneficiary eligibility through the official portal."
        )
    ]

    connection = get_connection()
    cursor = connection.cursor()

    for service in services:

        cursor.execute(
            "SELECT id FROM health_services WHERE title = ?",
            (service[0],)
        )

        if cursor.fetchone() is None:

            cursor.execute("""
                INSERT INTO health_services
                (title, category, description)
                VALUES (?, ?, ?)
            """, service)

    connection.commit()
    connection.close()


# =====================================
# INITIALIZE DATABASE
# =====================================

def initialize_database():

    create_tables()

    seed_government_schemes()
    seed_farmer_help()
    seed_health_services()

    print("GRAM NOVA AI Database initialized successfully!")
    print("Government schemes are ready.")
    print("Farmer assistance services are ready.")
    print("Health services are ready.")
    print("Village Directory database is ready.")
    print("Complaint Management System is ready.")


if __name__ == "__main__":
    initialize_database()
