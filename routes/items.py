from hmac import compare_digest

from flask import Blueprint, abort, jsonify, request, render_template, session
from db_connection import get_db_connection
from routes.users import admin_required

items_bp = Blueprint("items", __name__)

VALID_CONDITIONS = ("Excellent", "Good", "Fair", "Poor")


@items_bp.before_request
def check_csrf():
    if request.method in ("POST", "PUT"):
        expected = session.get("csrf_token", "")
        token = request.headers.get("X-CSRF-Token", "")
        if not expected or not compare_digest(expected, token):
            abort(403)


# Turn cursor rows into a list of dicts so the page can use column names
def rows_to_dicts(cursor, rows):
    columns = cursor.column_names
    return [dict(zip(columns, row)) for row in rows]


# Check the fields sent for a new or edited item
def validate_item(data):
    name = (data.get("ItemName") or "").strip()
    category = (data.get("Category") or "").strip()
    description = (data.get("Description") or "").strip() or None
    condition = data.get("ItemCondition") or "Good"

    if not name or len(name) > 100:
        return None, "Item name is required (max 100 characters)"
    if not category or len(category) > 50:
        return None, "Category is required (max 50 characters)"
    if description and len(description) > 255:
        return None, "Description is too long (max 255 characters)"
    if condition not in VALID_CONDITIONS:
        return None, "Condition must be Excellent, Good, Fair or Poor"

    return (name, category, description, condition), None


# Open the items page
@items_bp.route('/items-page')
def items_page():
    return render_template('items.html')


# GET all items (optional ?q=search&category=X&include_inactive=1)
@items_bp.route('/items', methods=['GET'])
def get_all_items():
    try:
        search = request.args.get("q", "").strip()
        category = request.args.get("category", "").strip()
        include_inactive = request.args.get("include_inactive") == "1"

        query = "SELECT * FROM ItemCatalog WHERE 1 = 1"
        values = []

        if not include_inactive:
            query += " AND IsActive = TRUE"
        if search:
            query += " AND (ItemName LIKE %s OR Description LIKE %s)"
            values += [f"%{search}%", f"%{search}%"]
        if category:
            query += " AND Category = %s"
            values.append(category)

        query += " ORDER BY ItemName ASC"

        cnx = get_db_connection()
        cursor = cnx.cursor(prepared=True)
        cursor.execute(query, tuple(values))
        rows = cursor.fetchall()
        return jsonify(rows_to_dicts(cursor, rows)), 200
    except Exception as e:
        print(f"Database error: {e}")
        return jsonify({"error": "Internal Server Error",
                        "message": str(e)}), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'cnx' in locals():
            cnx.close()


# GET items that can be checked out right now
@items_bp.route('/items/available', methods=['GET'])
def get_available_items():
    try:
        cnx = get_db_connection()
        cursor = cnx.cursor()
        cursor.execute("SELECT * FROM AvailableItems ORDER BY ItemName ASC")
        rows = cursor.fetchall()
        return jsonify(rows_to_dicts(cursor, rows)), 200
    except Exception as e:
        print(f"Database error: {e}")
        return jsonify({"error": "Internal Server Error",
                        "message": str(e)}), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'cnx' in locals():
            cnx.close()


# GET list of categories (for the filter dropdown)
@items_bp.route('/items/categories', methods=['GET'])
def get_categories():
    try:
        cnx = get_db_connection()
        cursor = cnx.cursor()
        cursor.execute("SELECT DISTINCT Category FROM Items ORDER BY Category")
        rows = cursor.fetchall()
        return jsonify([row[0] for row in rows]), 200
    except Exception as e:
        print(f"Database error: {e}")
        return jsonify({"error": "Internal Server Error",
                        "message": str(e)}), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'cnx' in locals():
            cnx.close()


# GET one item
@items_bp.route('/items/<int:id>', methods=['GET'])
def get_item(id):
    try:
        cnx = get_db_connection()
        cursor = cnx.cursor(prepared=True)
        cursor.execute("SELECT * FROM ItemCatalog WHERE ItemID = %s", (id,))
        rows = cursor.fetchall()
        if not rows:
            return jsonify({"error": "Item not found"}), 404
        return jsonify(rows_to_dicts(cursor, rows)[0]), 200
    except Exception as e:
        print(f"Database error: {e}")
        return jsonify({"error": "Internal Server Error",
                        "message": str(e)}), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'cnx' in locals():
            cnx.close()


# POST a new item
@items_bp.route('/items', methods=['POST'])
@admin_required
def add_item():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "No data provided"}), 400

        values, error = validate_item(data)
        if error:
            return jsonify({"error": error}), 400

        cnx = get_db_connection()
        cursor = cnx.cursor(prepared=True)
        cursor.execute("SET @audit_actor_user_id = %s", (session["UserID"],))
        query = ("INSERT INTO Items (ItemName, Category, Description, ItemCondition) "
                 "VALUES (%s, %s, %s, %s)")
        cursor.execute(query, values)
        cnx.commit()   # plain INSERT needs a commit (procedures commit themselves)
        return jsonify({"message": "Item added successfully",
                        "ItemID": cursor.lastrowid}), 201
    except Exception as e:
        print(f"Database error: {e}")
        return jsonify({"error": "Add item failed",
                        "message": str(e)}), 400
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'cnx' in locals():
            cnx.close()


# PUT to edit an item
@items_bp.route('/items/<int:id>', methods=['PUT'])
@admin_required
def update_item(id):
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "No data provided"}), 400

        values, error = validate_item(data)
        if error:
            return jsonify({"error": error}), 400

        cnx = get_db_connection()
        cursor = cnx.cursor(prepared=True)
        cursor.execute("SET @audit_actor_user_id = %s", (session["UserID"],))
        query = ("UPDATE Items "
                 "SET ItemName = %s, Category = %s, Description = %s, ItemCondition = %s "
                 "WHERE ItemID = %s")
        cursor.execute(query, values + (id,))
        if cursor.rowcount == 0:
            cnx.rollback()
            return jsonify({"error": "Item not found or nothing changed"}), 404
        cnx.commit()
        return jsonify({"message": "Item updated successfully"}), 200
    except Exception as e:
        print(f"Database error: {e}")
        return jsonify({"error": "Update failed",
                        "message": str(e)}), 400
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'cnx' in locals():
            cnx.close()


# PUT to deactivate (retire) or reactivate an item
# items are never deleted because loans/reservations point to them
def set_item_active(id, active):
    try:
        cnx = get_db_connection()
        cursor = cnx.cursor(prepared=True)
        cursor.execute("SET @audit_actor_user_id = %s", (session["UserID"],))
        cursor.execute("UPDATE Items SET IsActive = %s WHERE ItemID = %s",
                       (active, id))
        if cursor.rowcount == 0:
            cnx.rollback()
            return jsonify({"error": "Item not found or already in that state"}), 404
        cnx.commit()
        word = "reactivated" if active else "deactivated"
        return jsonify({"message": f"Item {word} successfully"}), 200
    except Exception as e:
        print(f"Database error: {e}")
        return jsonify({"error": "Status change failed",
                        "message": str(e)}), 400
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'cnx' in locals():
            cnx.close()


@items_bp.route('/items/<int:id>/deactivate', methods=['PUT'])
@admin_required
def deactivate_item(id):
    return set_item_active(id, False)


@items_bp.route('/items/<int:id>/activate', methods=['PUT'])
@admin_required
def activate_item(id):
    return set_item_active(id, True)