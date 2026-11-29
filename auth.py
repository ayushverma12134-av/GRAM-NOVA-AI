
import sqlite3
import hashlib
import secrets
from pathlib import Path
from flask import Blueprint, request, jsonify

# =====================================
# GRAM NOVA AI - AUTHENTICATION SYSTEM
# =====================================

auth = Blueprint("auth", __name__)

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "gram_nova.db"


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


# ADD PROFILE COLUMNS TO EXISTING DATABASE
def ensure_profile_columns():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        existing_columns = {
            row["name"]
            for row in cursor.execute("PRAGMA table_info(users)").fetchall()
        }

        new_columns = {
            "phone": "TEXT",
            "village": "TEXT",
            "district": "TEXT",
            "state": "TEXT"
        }

        for column, data_type in new_columns.items():
            if column not in existing_columns:
                cursor.execute(
                    f"ALTER TABLE users ADD COLUMN {column} {data_type}"
                )

        connection.commit()

    finally:
        connection.close()


ensure_profile_columns()


def hash_password(password):
    salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        200000
    ).hex()

    return salt + ":" + password_hash


def verify_password(password, stored_hash):
    try:
        salt, original_hash = stored_hash.split(":")

        new_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            200000
        ).hex()

        return secrets.compare_digest(new_hash, original_hash)

    except ValueError:
        return False


# USER REGISTRATION
@auth.route("/api/register", methods=["POST"])
def register():

    data = request.get_json(silent=True) or {}

    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not name or not email or not password:
        return jsonify({"message": "All fields are required."}), 400

    if "@" not in email:
        return jsonify({"message": "Please enter a valid email."}), 400

    if len(password) < 8:
        return jsonify({
            "message": "Password must be at least 8 characters."
        }), 400

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO users (name, email, password_hash)
            VALUES (?, ?, ?)
        """, (name, email, hash_password(password)))

        connection.commit()

        return jsonify({
            "message": "GRAM NOVA AI account created successfully!",
            "user_id": cursor.lastrowid
        }), 201

    except sqlite3.IntegrityError:
        return jsonify({
            "message": "This email is already registered."
        }), 409

    finally:
        connection.close()


# USER LOGIN
@auth.route("/api/login", methods=["POST"])
def login():

    data = request.get_json(silent=True) or {}

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({
            "message": "Email and password are required."
        }), 400

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT id, name, email, password_hash
            FROM users
            WHERE email = ?
        """, (email,))

        user = cursor.fetchone()

        if not user or not verify_password(
            password, user["password_hash"]
        ):
            return jsonify({
                "message": "Invalid email or password."
            }), 401

        return jsonify({
            "message": "Login successful!",
            "user": {
                "id": user["id"],
                "name": user["name"],
                "email": user["email"]
            }
        }), 200

    finally:
        connection.close()


# GET USER PROFILE
@auth.route("/api/profile/<int:user_id>", methods=["GET"])
def profile(user_id):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT id, name, email, phone, village,
                   district, state, created_at
            FROM users
            WHERE id = ?
        """, (user_id,))

        user = cursor.fetchone()

        if not user:
            return jsonify({"message": "User not found."}), 404

        return jsonify({"user": dict(user)}), 200

    finally:
        connection.close()


# UPDATE USER PROFILE
@auth.route("/api/profile/<int:user_id>", methods=["PUT"])
def update_profile(user_id):

    data = request.get_json(silent=True) or {}

    name = data.get("name", "").strip()
    phone = data.get("phone", "").strip()
    village = data.get("village", "").strip()
    district = data.get("district", "").strip()
    state = data.get("state", "").strip()

    if not name:
        return jsonify({"message": "Name is required."}), 400

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE users
            SET name = ?,
                phone = ?,
                village = ?,
                district = ?,
                state = ?
            WHERE id = ?
        """, (name, phone, village, district, state, user_id))

        if cursor.rowcount == 0:
            return jsonify({"message": "User not found."}), 404

        connection.commit()

        return jsonify({
            "message": "Profile updated successfully!",
            "user_id": user_id
        }), 200

    finally:
        connection.close()
