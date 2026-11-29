
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
from google import genai

import os
import sqlite3
import secrets
import time
import hmac
import hashlib
import base64

from auth import auth
from database import get_connection

# =====================================
# GRAM NOVA AI - MAIN SERVER
# =====================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

app = Flask(__name__)
CORS(app)

app.register_blueprint(auth)

# GEMINI AI CONFIGURATION
api_key = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=api_key) if api_key else None

# ADMIN CONFIGURATION
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "").strip().lower()
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
ADMIN_SECRET = os.getenv("ADMIN_SECRET", "")


# =====================================
# DATABASE HELPER
# =====================================

def close_connection(connection):
    if connection:
        connection.close()


# =====================================
# ADMIN TOKEN SECURITY
# =====================================

def create_admin_token(email):
    timestamp = str(int(time.time()))
    message = f"{email}|{timestamp}"

    signature = hmac.new(
        ADMIN_SECRET.encode(),
        message.encode(),
        hashlib.sha256
    ).hexdigest()

    token_data = f"{message}|{signature}"

    return base64.urlsafe_b64encode(
        token_data.encode()
    ).decode()


def verify_admin_token():
    if not ADMIN_SECRET or not ADMIN_EMAIL:
        return False

    auth_header = request.headers.get("Authorization", "")

    if not auth_header.startswith("Bearer "):
        return False

    token = auth_header.replace("Bearer ", "", 1).strip()

    try:
        decoded = base64.urlsafe_b64decode(
            token.encode()
        ).decode()

        email, timestamp, signature = decoded.split("|")

        message = f"{email}|{timestamp}"

        expected_signature = hmac.new(
            ADMIN_SECRET.encode(),
            message.encode(),
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(
            signature,
            expected_signature
        ):
            return False

        if email != ADMIN_EMAIL:
            return False

        token_age = int(time.time()) - int(timestamp)

        if token_age < 0 or token_age > 28800:
            return False

        return True

    except Exception:
        return False


# =====================================
# SERVER STATUS API
# =====================================

@app.route("/api/status", methods=["GET"])
def status():
    connection = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("SELECT COUNT(*) FROM government_schemes")
        scheme_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM farmer_help")
        farmer_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM health_services")
        health_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM village_directory")
        village_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM complaints")
        complaint_count = cursor.fetchone()[0]

        return jsonify({
            "project": "GRAM NOVA AI",
            "backend": "Running",
            "authentication": "Available",
            "ai_configured": client is not None,
            "government_schemes": scheme_count,
            "farmer_services": farmer_count,
            "health_services": health_count,
            "village_submissions": village_count,
            "complaints": complaint_count,
            "admin_configured": bool(
                ADMIN_EMAIL and ADMIN_PASSWORD and ADMIN_SECRET
            )
        })

    except Exception as error:
        print("Status API Error:", error)

        return jsonify({
            "project": "GRAM NOVA AI",
            "backend": "Running",
            "error": "Database status unavailable."
        }), 500

    finally:
        close_connection(connection)


# =====================================
# GOVERNMENT SCHEMES API
# =====================================

@app.route("/api/schemes", methods=["GET"])
def get_schemes():
    connection = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT id, title, description, eligibility,
                   benefits, official_link
            FROM government_schemes
            ORDER BY id ASC
        """)

        schemes = [
            dict(row) for row in cursor.fetchall()
        ]

        return jsonify({
            "success": True,
            "count": len(schemes),
            "schemes": schemes
        })

    except Exception as error:
        print("Schemes API Error:", error)

        return jsonify({
            "success": False,
            "message": "Unable to load government schemes."
        }), 500

    finally:
        close_connection(connection)


@app.route("/api/schemes/<int:scheme_id>", methods=["GET"])
def get_scheme_details(scheme_id):
    connection = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT id, title, description, eligibility,
                   benefits, official_link
            FROM government_schemes
            WHERE id = ?
        """, (scheme_id,))

        scheme = cursor.fetchone()

        if scheme is None:
            return jsonify({
                "success": False,
                "message": "Scheme not found."
            }), 404

        return jsonify({
            "success": True,
            "scheme": dict(scheme)
        })

    except Exception as error:
        print("Scheme Details API Error:", error)

        return jsonify({
            "success": False,
            "message": "Unable to load scheme details."
        }), 500

    finally:
        close_connection(connection)


# =====================================
# FARMER ASSISTANCE API
# =====================================

@app.route("/api/farmer-help", methods=["GET"])
def get_farmer_help():
    connection = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT id, title, category, description
            FROM farmer_help
            ORDER BY id ASC
        """)

        services = [
            dict(row) for row in cursor.fetchall()
        ]

        return jsonify({
            "success": True,
            "count": len(services),
            "services": services
        })

    except Exception as error:
        print("Farmer Help API Error:", error)

        return jsonify({
            "success": False,
            "message": "Unable to load farmer assistance services."
        }), 500

    finally:
        close_connection(connection)


# =====================================
# HEALTH SERVICES API
# =====================================

@app.route("/api/health", methods=["GET"])
def get_health_services():
    connection = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT id, title, category, description
            FROM health_services
            ORDER BY id ASC
        """)

        services = [
            dict(row) for row in cursor.fetchall()
        ]

        return jsonify({
            "success": True,
            "count": len(services),
            "services": services
        })

    except Exception as error:
        print("Health Services API Error:", error)

        return jsonify({
            "success": False,
            "message": "Unable to load health services."
        }), 500

    finally:
        close_connection(connection)


# =====================================
# VILLAGE DIRECTORY - USER SUBMISSION
# =====================================

@app.route("/api/village-directory", methods=["POST"])
def submit_village_information():

    data = request.get_json(silent=True) or {}

    village_name = str(
        data.get("village_name", "")
    ).strip()

    district = str(data.get("district", "")).strip()
    state = str(data.get("state", "")).strip()
    category = str(data.get("category", "")).strip()

    facility_name = str(
        data.get("facility_name", "")
    ).strip()

    description = str(
        data.get("description", "")
    ).strip()

    address = str(data.get("address", "")).strip()
    contact = str(data.get("contact", "")).strip()
    source = str(data.get("source", "")).strip()

    required_fields = [
        village_name,
        district,
        state,
        category,
        facility_name
    ]

    if not all(required_fields):
        return jsonify({
            "success": False,
            "message": (
                "Village, district, state, category "
                "and facility name are required."
            )
        }), 400

    if any(len(value) > 150 for value in [
        village_name, district, state, category, facility_name
    ]):
        return jsonify({
            "success": False,
            "message": "One or more fields are too long."
        }), 400

    if any(len(value) > 1000 for value in [
        description, address, source
    ]) or len(contact) > 100:
        return jsonify({
            "success": False,
            "message": "Additional information is too long."
        }), 400

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO village_directory (
                village_name, district, state, category,
                facility_name, description, address,
                contact, source, status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending')
        """, (
            village_name,
            district,
            state,
            category,
            facility_name,
            description,
            address,
            contact,
            source
        ))

        submission_id = cursor.lastrowid
        connection.commit()

        return jsonify({
            "success": True,
            "message": (
                "Village information submitted "
                "for admin verification."
            ),
            "submission_id": submission_id,
            "status": "Pending"
        }), 201

    except Exception as error:
        connection.rollback()
        print("Village Submission Error:", error)

        return jsonify({
            "success": False,
            "message": "Unable to submit village information."
        }), 500

    finally:
        connection.close()


# =====================================
# VILLAGE DIRECTORY - APPROVED SEARCH
# =====================================

@app.route("/api/village-directory", methods=["GET"])
def search_village_information():

    village_name = request.args.get(
        "village", ""
    ).strip()

    district = request.args.get(
        "district", ""
    ).strip()

    state = request.args.get(
        "state", ""
    ).strip()

    if not village_name or not district or not state:
        return jsonify({
            "success": False,
            "message": "Please provide village, district and state."
        }), 400

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                id, village_name, district, state,
                category, facility_name, description,
                address, contact, source, created_at
            FROM village_directory
            WHERE LOWER(village_name) = LOWER(?)
              AND LOWER(district) = LOWER(?)
              AND LOWER(state) = LOWER(?)
              AND status = 'Approved'
            ORDER BY category, facility_name
        """, (village_name, district, state))

        facilities = [
            dict(row) for row in cursor.fetchall()
        ]

        return jsonify({
            "success": True,
            "count": len(facilities),
            "village": {
                "village_name": village_name,
                "district": district,
                "state": state
            },
            "facilities": facilities,
            "message": (
                "Approved village information found."
                if facilities
                else (
                    "No verified facility information is "
                    "available for this village yet."
                )
            )
        })

    except Exception as error:
        print("Village Search Error:", error)

        return jsonify({
            "success": False,
            "message": "Unable to search village information."
        }), 500

    finally:
        connection.close()


# =====================================
# COMPLAINT SUBMISSION API
# =====================================

@app.route("/api/complaints", methods=["POST"])
def submit_complaint():

    data = request.get_json(silent=True) or {}

    name = str(data.get("name", "")).strip()
    village = str(data.get("village", "")).strip()
    category = str(data.get("category", "")).strip()
    description = str(data.get("description", "")).strip()

    if not all([name, village, category, description]):
        return jsonify({
            "success": False,
            "message": "Please fill in all required fields."
        }), 400

    if (
        len(name) > 100
        or len(village) > 100
        or len(category) > 50
        or len(description) > 1000
    ):
        return jsonify({
            "success": False,
            "message": "One or more fields exceed the allowed length."
        }), 400

    complaint_id = "GNA-" + secrets.token_hex(4).upper()
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO complaints (
                complaint_id, name, village, category,
                description, status, admin_remark
            )
            VALUES (?, ?, ?, ?, ?, 'Pending', '')
        """, (
            complaint_id,
            name,
            village,
            category,
            description
        ))

        cursor.execute("""
            INSERT INTO complaint_status_history (
                complaint_id, status, remark
            )
            VALUES (?, 'Pending', ?)
        """, (
            complaint_id,
            "Complaint submitted successfully."
        ))

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Complaint submitted successfully.",
            "complaint_id": complaint_id,
            "status": "Pending"
        }), 201

    except Exception as error:
        connection.rollback()
        print("Complaint Submit Error:", error)

        return jsonify({
            "success": False,
            "message": "Unable to save complaint. Please try again."
        }), 500

    finally:
        connection.close()


# =====================================
# COMPLAINT TRACKING API
# =====================================

@app.route("/api/complaints/<string:complaint_id>", methods=["GET"])
def track_complaint(complaint_id):

    complaint_id = complaint_id.strip().upper()
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT complaint_id, name, village, category,
                   description, status, admin_remark,
                   created_at, updated_at
            FROM complaints
            WHERE complaint_id = ?
        """, (complaint_id,))

        row = cursor.fetchone()

        if not row:
            return jsonify({
                "success": False,
                "message": "Complaint ID not found."
            }), 404

        complaint = dict(row)

        cursor.execute("""
            SELECT status, remark, created_at
            FROM complaint_status_history
            WHERE complaint_id = ?
            ORDER BY id ASC
        """, (complaint_id,))

        complaint["history"] = [
            dict(item) for item in cursor.fetchall()
        ]

        return jsonify({
            "success": True,
            "complaint": complaint
        })

    except Exception as error:
        print("Complaint Tracking Error:", error)

        return jsonify({
            "success": False,
            "message": "Unable to track complaint."
        }), 500

    finally:
        connection.close()


# =====================================
# ADMIN LOGIN API
# =====================================

@app.route("/api/admin/login", methods=["POST"])
def admin_login():

    data = request.get_json(silent=True) or {}

    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if not ADMIN_EMAIL or not ADMIN_PASSWORD or not ADMIN_SECRET:
        return jsonify({
            "success": False,
            "message": "Admin configuration is missing in .env."
        }), 503

    if (
        hmac.compare_digest(email, ADMIN_EMAIL)
        and hmac.compare_digest(password, ADMIN_PASSWORD)
    ):
        return jsonify({
            "success": True,
            "message": "Admin login successful.",
            "token": create_admin_token(email)
        }), 200

    return jsonify({
        "success": False,
        "message": "Invalid admin email or password."
    }), 401


# =====================================
# ADMIN - VIEW ALL COMPLAINTS
# =====================================

@app.route("/api/admin/complaints", methods=["GET"])
def admin_get_complaints():

    if not verify_admin_token():
        return jsonify({
            "success": False,
            "message": "Admin login required."
        }), 401

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT complaint_id, name, village, category,
                   description, status, admin_remark,
                   created_at, updated_at
            FROM complaints
            ORDER BY id DESC
        """)

        complaints = [
            dict(row) for row in cursor.fetchall()
        ]

        cursor.execute("""
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END) AS pending,
                SUM(CASE WHEN status = 'In Progress' THEN 1 ELSE 0 END) AS in_progress,
                SUM(CASE WHEN status = 'Resolved' THEN 1 ELSE 0 END) AS resolved,
                SUM(CASE WHEN status = 'Rejected' THEN 1 ELSE 0 END) AS rejected
            FROM complaints
        """)

        stats = dict(cursor.fetchone())

        for key in [
            "total", "pending", "in_progress",
            "resolved", "rejected"
        ]:
            stats[key] = stats[key] or 0

        return jsonify({
            "success": True,
            "stats": stats,
            "complaints": complaints
        })

    except Exception as error:
        print("Admin Complaints Error:", error)

        return jsonify({
            "success": False,
            "message": "Unable to load complaints."
        }), 500

    finally:
        connection.close()


# =====================================
# ADMIN - UPDATE COMPLAINT
# =====================================

@app.route(
    "/api/admin/complaints/<string:complaint_id>",
    methods=["PUT"]
)
def admin_update_complaint(complaint_id):

    if not verify_admin_token():
        return jsonify({
            "success": False,
            "message": "Admin login required."
        }), 401

    data = request.get_json(silent=True) or {}

    status_value = str(
        data.get("status", "")
    ).strip()

    remark = str(
        data.get("admin_remark", "")
    ).strip()

    allowed_statuses = [
        "Pending",
        "In Progress",
        "Resolved",
        "Rejected"
    ]

    if status_value not in allowed_statuses:
        return jsonify({
            "success": False,
            "message": "Invalid complaint status."
        }), 400

    if len(remark) > 1000:
        return jsonify({
            "success": False,
            "message": "Admin remark is too long."
        }), 400

    complaint_id = complaint_id.strip().upper()
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT id FROM complaints
            WHERE complaint_id = ?
        """, (complaint_id,))

        if not cursor.fetchone():
            return jsonify({
                "success": False,
                "message": "Complaint not found."
            }), 404

        cursor.execute("""
            UPDATE complaints
            SET status = ?,
                admin_remark = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE complaint_id = ?
        """, (
            status_value,
            remark,
            complaint_id
        ))

        cursor.execute("""
            INSERT INTO complaint_status_history (
                complaint_id, status, remark
            )
            VALUES (?, ?, ?)
        """, (
            complaint_id,
            status_value,
            remark
        ))

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Complaint updated successfully."
        })

    except Exception as error:
        connection.rollback()
        print("Admin Complaint Update Error:", error)

        return jsonify({
            "success": False,
            "message": "Unable to update complaint."
        }), 500

    finally:
        connection.close()


# =====================================
# AI CHAT API
# =====================================

@app.route("/chat", methods=["POST"])
def chat():

    try:
        if client is None:
            return jsonify({
                "success": False,
                "reply": (
                    "AI service is not configured. "
                    "Please check the server configuration."
                )
            }), 503

        data = request.get_json(silent=True) or {}
        message = str(data.get("message", "")).strip()

        if not message:
            return jsonify({
                "success": False,
                "reply": "Please enter a message."
            }), 400

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=(
                "You are GRAM NOVA AI, a helpful digital assistant "
                "for village communities in India. Give clear, simple "
                "and responsible answers. For government schemes, "
                "always advise users to verify current eligibility "
                "on the official government portal.\n\n"
                + message
            )
        )

        return jsonify({
            "success": True,
            "reply": response.text
        })

    except Exception as error:
        print("AI Chat Error:", error)

        return jsonify({
            "success": False,
            "reply": (
                "Unable to process your request right now. "
                "Please try again."
            )
        }), 500


# =====================================
# HOME ROUTE
# =====================================

@app.route("/", methods=["GET"])
def home():

    return jsonify({
        "project": "GRAM NOVA AI",
        "message": "GRAM NOVA AI backend is running successfully."
    })


# =====================================
# RUN SERVER
# =====================================

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
