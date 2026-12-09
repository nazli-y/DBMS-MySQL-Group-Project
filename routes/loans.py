from hmac import compare_digest

from flask import Blueprint, abort, jsonify, request, render_template, session
from db_connection import get_db_connection
from routes.users import admin_required

loans_bp = Blueprint("loans", __name__)

@loans_bp.before_request
def check_login():
    if not session.get("UserID"):
        return jsonify({"error": "Login required"}), 401

@loans_bp.before_request
def check_csrf():
    if request.method in ("POST", "PUT"):
        expected = session.get("csrf_token", "")
        token = request.headers.get("X-CSRF-Token", "")
        if not expected or not compare_digest(expected, token):
            abort(403)


# Open the loans page
@loans_bp.route('/loans-page')
def loans_page():
    return render_template('loans.html')


# GET all loans
@loans_bp.route('/loans', methods=['GET'])
def get_all_loans():
    try:
        cnx = get_db_connection()
        cursor = cnx.cursor()
        if session.get("Role") == "Admin":
            cursor.execute(
                "SELECT * FROM AllLoans ORDER BY CheckoutDate DESC"
            )
        else:
            cursor.execute(
                "SELECT * FROM AllLoans WHERE UserID = %s "
                "ORDER BY CheckoutDate DESC",
                (session["UserID"],)
            )
        rows = cursor.fetchall()
        return jsonify(rows), 200
    except Exception as e:
        print(f"Database error: {e}")
        return jsonify({"error": "Internal Server Error",
                        "message": str(e)}), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'cnx' in locals():
            cnx.close()


# GET active loans
@loans_bp.route('/loans/active', methods=['GET'])
def get_active_loans():
    try:
        cnx = get_db_connection()
        cursor = cnx.cursor()
        if session.get("Role") == "Admin":
            cursor.execute(
                "SELECT * FROM ActiveLoans ORDER BY DueDate ASC"
            )
        else:
            cursor.execute(
                "SELECT * FROM ActiveLoans WHERE UserID = %s "
                "ORDER BY DueDate ASC",
                (session["UserID"],)
            )
        rows = cursor.fetchall()
        return jsonify(rows), 200
    except Exception as e:
        print(f"Database error: {e}")
        return jsonify({"error": "Internal Server Error",
                        "message": str(e)}), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'cnx' in locals():
            cnx.close()


# GET overdue loans
@loans_bp.route('/loans/overdue', methods=['GET'])
def get_overdue_loans():
    try:
        cnx = get_db_connection()
        cursor = cnx.cursor()
        if session.get("Role") == "Admin":
            cursor.execute(
                "SELECT * FROM OverdueLoans ORDER BY DueDate ASC"
            )
        else:
            cursor.execute(
                "SELECT * FROM OverdueLoans WHERE UserID = %s "
                "ORDER BY DueDate ASC",
                (session["UserID"],)
            )
        rows = cursor.fetchall()
        return jsonify(rows), 200
    except Exception as e:
        print(f"Database error: {e}")
        return jsonify({"error": "Internal Server Error",
                        "message": str(e)}), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'cnx' in locals():
            cnx.close()


# GET borrowing history
@loans_bp.route('/loans/history', methods=['GET'])
def get_borrowing_history():
    try:
        cnx = get_db_connection()
        cursor = cnx.cursor()
        if session.get("Role") == "Admin":
            cursor.execute(
                "SELECT * FROM BorrowingHistory ORDER BY ReturnDate DESC"
            )
        else:
            cursor.execute(
                "SELECT * FROM BorrowingHistory WHERE UserID = %s "
                "ORDER BY ReturnDate DESC",
                (session["UserID"],)
            )
        rows = cursor.fetchall()
        return jsonify(rows), 200
    except Exception as e:
        print(f"Database error: {e}")
        return jsonify({"error": "Internal Server Error",
                        "message": str(e)}), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'cnx' in locals():
            cnx.close()


# GET loans for one user
@loans_bp.route('/loans/user/<int:id>', methods=['GET'])
def get_user_loans(id):
    if session.get("Role") != "Admin":
        if id != session.get("UserID"):
            return jsonify({"error": "Access denied"}), 403
    try:
        cnx = get_db_connection()

        # Prepared statement to safely use the user ID
        cursor = cnx.cursor(prepared=True)
        query = ("SELECT * FROM AllLoans "
                 "WHERE UserID = %s "
                 "ORDER BY CheckoutDate DESC")
        cursor.execute(query, (id,))
        rows = cursor.fetchall()
        return jsonify(rows), 200
    except Exception as e:
        print(f"Database error: {e}")
        return jsonify({"error": "Internal Server Error",
                        "message": str(e)}), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'cnx' in locals():
            cnx.close()


# POST a new loan
@loans_bp.route('/loans', methods=['POST'])
@admin_required
def checkout_item():
    try:
        data = request.get_json()

        # Check that information was provided
        if not data:
            return jsonify({"error": "No data provided"}), 400

        # Get information sent by the client
        user_id = int(data['UserID'])
        item_id = int(data['ItemID'])
        due_date = data['DueDate'].replace("T", " ")

        # Basic validation
        if user_id <= 0 or item_id <= 0:
            return jsonify({"error": "Invalid User ID or Item ID"}), 400
        cnx = get_db_connection()

        # Prepared statement to safely use the input values
        cursor = cnx.cursor(prepared=True)
        cursor.execute("SET @audit_actor_user_id = %s", (session["UserID"],))
        query = "CALL CheckoutItem(%s, %s, %s)"
        values = (user_id, item_id, due_date)
        cursor.execute(query, values)
        return jsonify({"message": "Item checked out successfully"}), 201
    except Exception as e:
        print(f"Database error: {e}")
        return jsonify({"error": "Checkout failed",
                        "message": str(e)}), 400
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'cnx' in locals():
            cnx.close()


# PUT to return an item
@loans_bp.route('/loans/<int:id>/return', methods=['PUT'])
@admin_required
def return_item(id):
    try:
        cnx = get_db_connection()
        cursor = cnx.cursor(prepared=True)
        cursor.execute("SET @audit_actor_user_id = %s", (session["UserID"],))
        query = "CALL ReturnItem(%s)"
        cursor.execute(query, (id,))
        return jsonify({"message": "Item returned successfully"}), 200
    except Exception as e:
        print(f"Database error: {e}")
        return jsonify({"error": "Return failed",
                        "message": str(e)}), 400
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'cnx' in locals():
            cnx.close()
