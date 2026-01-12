import random
import string
from config.db_config import get_db_connection
from psycopg2 import Error as Psycopg2Error
from psycopg2.extras import RealDictCursor

def generate_otp(length=6):
    return ''.join(random.choices(string.digits, k=length))

def send_otp_email(email, otp):
    print(f"Sending OTP {otp} to {email}")
    return True

def verify_otp(email, otp):
    conn = get_db_connection()
    if conn is None:
        return False

    cursor = conn.cursor(cursor_factory=RealDictCursor)

    try:
        cursor.execute("""
            SELECT reset_otp, reset_otp_expiry
            FROM users
            WHERE email = %s
        """, (email,))
        user = cursor.fetchone()

        if not user:
            return False

        if user["reset_otp"] != otp:
            return False

        cursor.execute("""
            SELECT NOW() < reset_otp_expiry AS is_valid
            FROM users
            WHERE email = %s
        """, (email,))
        result = cursor.fetchone()

        return result["is_valid"] == 1

    except Psycopg2Error as err:
        print(f"Database error: {err}")
        return False

    finally:
        cursor.close()
        conn.close()
