from flask import Blueprint, request, jsonify, current_app
from config.db_config import get_db_connection
from .utils import send_otp_email, generate_otp, verify_otp
from psycopg2.extras import RealDictCursor
import os
from werkzeug.utils import secure_filename

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), '..', 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/signup', methods=['POST'])
def signup():
    # Support both JSON and multipart/form-data (for file upload)
    if request.content_type and request.content_type.startswith('multipart/form-data'):
        full_name = request.form.get('fullName') or request.form.get('full_name')
        email = request.form.get('email')
        password = request.form.get('password')
        file = request.files.get('dp')
    else:
        data = request.get_json(silent=True) or {}
        full_name = data.get('fullName') or data.get('full_name')
        email = data.get('email')
        password = data.get('password')
        file = None

    if not full_name or not email or not password:
        return jsonify({"success": False, "message": "All fields are required"}), 400

    conn = get_db_connection()
    if conn is None:
        return jsonify({"success": False, "message": "Database connection error"}), 500

    cursor = conn.cursor()

    try:
        cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
        if cursor.fetchone():
            return jsonify({"success": False, "message": "Email already exists"}), 400

        dp_path = None
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            # make filename unique
            unique_name = f"{int(__import__('time').time())}_{filename}"
            save_path = os.path.join(UPLOAD_FOLDER, unique_name)
            file.save(save_path)
            # store relative path
            dp_path = os.path.relpath(save_path, os.path.dirname(__file__))

        if dp_path:
            cursor.execute(
                """
                INSERT INTO users (full_name, email, password, dp)
                VALUES (%s, %s, %s, %s)
                """,
                (full_name, email, password, dp_path)
            )
        else:
            cursor.execute(
                """
                INSERT INTO users (full_name, email, password)
                VALUES (%s, %s, %s)
                """,
                (full_name, email, password)
            )

        conn.commit()
        return jsonify({"success": True, "message": "Account created successfully"}), 201

    except Exception as e:
        print(f"Error during signup: {e}")
        return jsonify({"success": False, "message": "An error occurred"}), 500

    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass


@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json(silent=True) or {}
    email = data.get("email")
    password = data.get("password")  # correct key

    if not email or not password:
        return jsonify({"success": False, "message": "Email and password are required"}), 400

    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
        user = cursor.fetchone()

        if not user:
            return jsonify({"success": False, "message": "User not found"}), 404

        if user["password"] != password:
            return jsonify({"success": False, "message": "Invalid credentials"}), 401

        return jsonify({
            "success": True,
            "message": "Login successful",
            "user": {
                "id": user["id"],
                "email": user["email"],
                "full_name": user["full_name"]
            }
        }), 200

    except Exception as e:
        print("[LOGIN ERROR] --->", e)
        return jsonify({"success": False, "message": "Database error"}), 500

    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass


@auth_bp.route('/checkout', methods=['POST'])
def checkout():
    """Accepts an order payload and stores it in the `orders` table.

    Expected JSON:
    {
      "order_id": "optional-string",
      "user_email": "user@example.com",
      "items": [{"name": "Chicken Biryani", "qty": 2, "price": 350}],
      "location": "somewhere",
      "status": "Pending"
    }
    """
    data = request.get_json(silent=True) or {}
    user_email = data.get('user_email')
    items = data.get('items', [])
    location = data.get('location')
    status = data.get('status', 'Pending')
    order_id = data.get('order_id')

    if not user_email or not items:
        return jsonify({"success": False, "message": "user_email and items are required"}), 400

    # Flatten first item name for backward compatibility with some clients
    try:
        conn = get_db_connection()
        if conn is None:
            return jsonify({"success": False, "message": "DB connection error"}), 500

        cursor = conn.cursor()

        # If client didn't pass order_id, generate a simple one
        if not order_id:
            import time
            order_id = f"ORD{int(time.time())}"

        # Use first item name for the `food_name` column and total quantity
        food_name = ', '.join([str(i.get('name', '')) for i in items])[:255]
        total_qty = sum(int(i.get('qty', 0)) for i in items)

        cursor.execute(
            """
            INSERT INTO orders (order_id, food_name, quantity, location, user_email, status)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (order_id, food_name, total_qty, location, user_email, status)
        )
        conn.commit()

        return jsonify({"success": True, "message": "Order placed", "order_id": order_id}), 201

    except Exception as e:
        print("[CHECKOUT ERROR]", e)
        return jsonify({"success": False, "message": str(e)}), 500

    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass