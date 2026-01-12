import random
import smtplib
from datetime import datetime, timedelta

from psycopg2 import Error as Psycopg2Error
from psycopg2.extras import RealDictCursor
from flask import Blueprint, request, jsonify

from config.db_config import get_db_connection

forget_password_bp = Blueprint("forget_password_bp", __name__)

# -------------------------
# Gmail SMTP Credentials
# -------------------------

EMAIL_ADDRESS = "kinza.ali009988@gmail.com"
EMAIL_PASSWORD = "bmllvbeknxlxdzjo"

SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587


def generate_otp() -> str:
    """Generate a 6-digit numeric OTP."""
    return str(random.randint(100000, 999999))


@forget_password_bp.route("/send-otp", methods=["POST"])
def send_otp():
    """Step 1: Generate OTP, save to DB, send via email."""
    data = request.get_json(silent=True) or {}
    email = data.get("email")

    if not email:
        return jsonify({"success": False, "message": "Email is required"}), 400

    otp = generate_otp()
    expiry = datetime.now() + timedelta(minutes=5)

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Save OTP & expiry against this user
        cursor.execute(
            """
            UPDATE users
            SET reset_otp = %s, reset_otp_expiry = %s
            WHERE email = %s
            """,
            (otp, expiry, email),
        )

        if cursor.rowcount == 0:
            return jsonify({"success": False, "message": "Email not registered"}), 404

        conn.commit()

        # Send OTP email
        message = f"Subject: YumBot OTP Verification\n\nYour OTP code is: {otp}"
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
        server.sendmail(EMAIL_ADDRESS, email, message)
        server.quit()

        return jsonify({"success": True, "message": "OTP sent successfully"}), 200

    except Psycopg2Error as err:
        print(f"[DB ERROR] send_otp: {err}")
        return jsonify({"success": False, "message": "Database error"}), 500
    except smtplib.SMTPException as err:
        print(f"[SMTP ERROR] send_otp: {err}")
        return jsonify({"success": False, "message": "Failed to send email"}), 500
    except Exception as err:
        print(f"[GENERAL ERROR] send_otp: {err}")
        return jsonify({"success": False, "message": "Internal server error"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@forget_password_bp.route("/verify-otp", methods=["POST"])
def verify_otp():
    """Step 2: Verify OTP for the given email."""
    data = request.get_json(silent=True) or {}
    email = data.get("email")
    otp = data.get("otp")

    if not email or not otp:
        return jsonify({"success": False, "message": "Email and OTP are required"}), 400

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        cursor.execute(
            """
            SELECT reset_otp, reset_otp_expiry
            FROM users
            WHERE email = %s
            """,
            (email,),
        )
        user = cursor.fetchone()

        if not user:
            return jsonify({"success": False, "message": "Email not found"}), 404

        if user["reset_otp"] != otp:
            return jsonify({"success": False, "message": "Invalid OTP"}), 400

        if user["reset_otp_expiry"] is None or datetime.now() > user["reset_otp_expiry"]:
            return jsonify({"success": False, "message": "OTP expired"}), 400

        return jsonify({"success": True, "message": "OTP verified"}), 200

    except Psycopg2Error as err:
        print(f"[DB ERROR] verify_otp: {err}")
        return jsonify({"success": False, "message": "Database error"}), 500
    except Exception as err:
        print(f"[GENERAL ERROR] verify_otp: {err}")
        return jsonify({"success": False, "message": "Internal server error"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@forget_password_bp.route("/reset-password", methods=["POST"])
def reset_password():
    data = request.get_json(silent=True) or {}
    email = data.get("email")
    new_password = data.get("password")

    if not email or not new_password:
        return jsonify({"success": False, "message": "Email and new password are required"}), 400

    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        sql = """
        UPDATE users
        SET password = %s,
            reset_otp = NULL,
            reset_otp_expiry = NULL
        WHERE email = %s
        """

        cursor.execute(sql, (new_password, email))
        conn.commit()

        if cursor.rowcount == 0:
            return jsonify({"success": False, "message": "Email not found"}), 404

        return jsonify({"success": True, "message": "Password reset successfully"}), 200

    except Exception as e:
        print("RESET ERROR --->", e)
        return jsonify({"success": False, "message": "Database error"}), 500

    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass