from flask_cors import CORS
import random
import string
from flask import Flask, request, jsonify
from config.db_config import get_db_connection, init_db
from auth.routes import auth_bp
from auth.forget_password import forget_password_bp
from psycopg2.extras import RealDictCursor

app = Flask(__name__)
CORS(app)
app.register_blueprint(auth_bp, url_prefix='/auth')
app.register_blueprint(forget_password_bp, url_prefix='/auth')

@app.route("/", methods=["GET"])
def home():
    return "Backend is active"

# Agent Webhook Dialogflow
@app.route("/webhook", methods=["POST"])
def webhook():
    req = request.get_json()
    intent = req["queryResult"]["intent"]["displayName"]

    if intent == "TRACKING":
        return handle_order_tracking(req)
    elif intent == "ORDER":
        return handle_order(req)
    elif intent == "FEEDBACK_USER":
        return handle_feedback(req) # type: ignore
    elif intent == "CANCEL_ORDER":
        return handle_cancel_order(req)
    elif intent == "RESERVATION":
        return handle_table_reservation(req)
    else:
        return jsonify({"fulfillmentText": "Try again"})

def generate_order_id():
    return "ORD" + "".join(random.choices(string.digits, k=6))

# Order
def handle_order(req):
    params = req["queryResult"]["parameters"]

    food_list = params.get("items", [])
    food_item = food_list[0] if isinstance(food_list, list) and food_list else str(food_list)

    quantity_raw = params.get("quantity", 0)
    # Extract first element if it's a list
    quantity_raw = quantity_raw[0] if isinstance(quantity_raw, list) and quantity_raw else quantity_raw
    quantity = int(float(quantity_raw)) if str(quantity_raw).strip() != "" else 0

    location_list = params.get("delivery_location", [])
    location = location_list[0] if isinstance(location_list, list) and location_list else str(location_list)

    email_list = params.get("email", [])
    email = email_list[0] if isinstance(email_list, list) and email_list else str(email_list)

    order_id = generate_order_id()

    if not food_item or quantity <= 0:
        return jsonify({"fulfillmentText": "Provide food item and quantity fpr order placement"})
    try:
        conn = get_db_connection()
        if conn is None:
            return jsonify({"fulfillmentText": "Database connection failed. Please try again later."})
        cursor = conn.cursor()

        # fetch price from menu table
       # Fetch price using case-insensitive & partial matching
        cursor.execute(
            "SELECT name, price FROM menu WHERE LOWER(name) LIKE %s",
            ("%" + food_item.lower() + "%",)
        )

        result = cursor.fetchone()

        if result is None:
            return jsonify({
                "fulfillmentText": f"Menu item '{food_item}' not found in the database."
            })

        items = result[0]
        price_per_unit = float(result[1])
        total_price = price_per_unit * quantity


        cursor.execute(
            """
            INSERT INTO orders (order_id, food_name, quantity, location, user_email, status)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (order_id, items, quantity, location, email, "Pending")
        )
        conn.commit()

        return jsonify({
            "fulfillmentText": (
                f"Your food order has been placed!\n"
                f"Order ID: {order_id}\n"
                f"{quantity} x {items} @ Rs. {price_per_unit:.2f} each.\n"
                f"Total: Rs. {total_price:.2f}\n" # type: ignore
                f"Delivery: {location} in max 10–15 minutes.\n"
                "Would you like to add anything else to your order?"
            )
        })

    except Exception as e:
        print(f"[ORDER ERROR]: {e}")
        return jsonify({"fulfillmentText": f"Failed to place order: {str(e)}"})
    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass

# Order Cancel
def handle_cancel_order(req):
    params = req["queryResult"]["parameters"]

    order_list = params.get("order_id", [])
    order_id = order_list[0] if isinstance(order_list, list) and order_list else str(order_list)

    if not order_id:
        return jsonify({"fulfillmentText": "Please provide a valid Order ID for order cancellation."})

    try:
        conn = get_db_connection()
        if conn is None:
            return jsonify({"fulfillmentText": "Database connection failed. Please try again later."})
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM orders WHERE order_id = %s", (order_id,))
        order = cursor.fetchone()

        if not order:
            return jsonify({"fulfillmentText": "No order found with the provided Order ID."})

        cursor.execute("DELETE FROM orders WHERE order_id = %s", (order_id,))
        conn.commit()

        return jsonify({"fulfillmentText": f"Your restaurant order with ID {order_id} has been successfully cancelled."})

    except Exception as e:
        return jsonify({"fulfillmentText": f"Failed to cancel order: {str(e)}"})
    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass


# Tracking
def handle_order_tracking(req):
    parameters = req["queryResult"]["parameters"]
    order_id = parameters.get("order_id", "N/A")

    try:
        conn = get_db_connection()
        if conn is None:
            return jsonify({"fulfillmentText": "Database connection failed. Please try again later."})
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        cursor.execute("SELECT status FROM orders WHERE order_id = %s", (order_id,))
        result = cursor.fetchone()

        if result:
            status = result["status"]
            return jsonify({
                "fulfillmentText": (
                    f"Order ID: {order_id}.\n"
                    f"Status: {status}.\n"
                    "Your food is being prepared and will be delivered shortly. "
                    "Thank you for ordering with RestoBot!"
                )
            })
        else:
            return jsonify({"fulfillmentText": "No order with that Order ID."})

    except Exception as e:
        return jsonify({"fulfillmentText": f"Error while checking order status: {str(e)}"})
    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass


def handle_table_reservation(req):
    params = req["queryResult"]["parameters"]

    people_raw = params.get("people", 0)
    # Extract first element if it's a list
    people_raw = people_raw[0] if isinstance(people_raw, list) and people_raw else people_raw
    people = int(float(people_raw)) if str(people_raw).strip() != "" else 0

    date_val = params.get("reservation_date", "")
    # Extract first element if it's a list
    date_val = date_val[0] if isinstance(date_val, list) and date_val else str(date_val)
    
    time_val = params.get("reservation_time", "")
    # Extract first element if it's a list
    time_val = time_val[0] if isinstance(time_val, list) and time_val else str(time_val)
    
    name_val = params.get("customer_name", "")
    # Extract first element if it's a list
    name_val = name_val[0] if isinstance(name_val, list) and name_val else str(name_val)
    
    phone_val = params.get("phone_number", "")
    # Extract first element if it's a list
    phone_val = phone_val[0] if isinstance(phone_val, list) and phone_val else str(phone_val)
    
    seating_val = params.get("seating_preference", "")
    # Extract first element if it's a list
    seating_val = seating_val[0] if isinstance(seating_val, list) and seating_val else str(seating_val)
    
    reservation_action = params.get("reservation_action", "")

    if people <= 0 or not date_val or not time_val or not name_val or not phone_val:
        return jsonify({
            "fulfillmentText": (
                "For Table Reservation, we need no of people, desire date, time, your name and phone number."
            )
        })

    seating_str = f" (Seating: {seating_val})" if seating_val else ""
    action_str = "Reservation"
    if isinstance(reservation_action, list) and reservation_action:
        action_str = reservation_action[0].replace("_", " ").title()
    elif isinstance(reservation_action, str) and reservation_action:
        action_str = reservation_action.replace("_", " ").title()

    return jsonify({
        "fulfillmentText": (
            f"{action_str} confirmed!\n"
            f"Name: {name_val}\n"
            f"Contact: {phone_val}\n"
            f"People: {people}\n"
            f"Date: {date_val}\n"
            f"Time: {time_val}{seating_str}\n\n"
            "Please arrive 5 minutes early."
        )
    })



def handle_feedback(req):
    """Handle feedback from user via chatbot."""
    params = req["queryResult"]["parameters"]
    feedback_text = params.get("feedback", "")
    rating = params.get("rating", "Not provided")

    return jsonify({
        "fulfillmentText": (
            f"Thank you for your feedback!\n"
            f"Rating: {rating}\n"
            f"Feedback: {feedback_text}\n"
            "We appreciate your valuable input!"
        )
    })


def main():
    # Ensure DB schema is present (creates tables if missing)
    init_db()

    conn = get_db_connection()

    if conn:
        print("Ready to use the database")
        conn.close()


    






if __name__ == "__main__":
    main()
    app.run(debug=True)
