from flask import (
    Blueprint, jsonify, request, render_template,
    session, redirect, url_for, abort
)
from db_connection import get_db_connection
from werkzeug.security import (
    generate_password_hash, check_password_hash
)
from functools import wraps
from mysql.connector import Error
import secrets
import hmac

users_bp = Blueprint("users", __name__)


# Get the currently logged-in user
def get_current_user():

    if "UserID" not in session:
        return None

    cnx = get_db_connection()
    cursor = cnx.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT * FROM AllUsers WHERE UserID = %s",
            (session["UserID"],)
        )

        return cursor.fetchone()

    finally:
        cursor.close()
        cnx.close()


# Check that the user is logged in
def login_required(function):

    @wraps(function)
    def wrapper(*args, **kwargs):

        user = get_current_user()

        if not user:
            session.clear()
            return redirect(url_for("users.login"))

        return function(*args, **kwargs)

    return wrapper


# Check that the user is an admin
def admin_required(function):

    @wraps(function)
    def wrapper(*args, **kwargs):

        user = get_current_user()

        if not user:
            session.clear()
            return jsonify({
                "error": "Login required"
            }), 401

        if user["Role"] != "Admin":
            return jsonify({
                "error": "Access denied"
            }), 403

        return function(*args, **kwargs)

    return wrapper


# Generate a token to protect forms
@users_bp.app_context_processor
def csrf_context():

    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)

    return {"csrf_token": session["csrf_token"]}


# Validate requests that modify user information
@users_bp.before_request
def check_csrf():

    if request.method in ("POST", "PUT", "DELETE"):

        token = request.headers.get(
            "X-CSRF-Token"
        ) or request.form.get("csrf_token", "")

        expected = session.get("csrf_token", "")

        if not expected or not hmac.compare_digest(
            token, expected
        ):
            abort(403)


# Login page and authentication
@users_bp.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        cnx = get_db_connection()
        cursor = cnx.cursor(dictionary=True)

        try:
            cursor.execute(
                "SELECT * FROM Users WHERE Email = %s",
                (email,)
            )

            user = cursor.fetchone()

            if user and check_password_hash(
                user["PasswordHash"], password
            ):

                session.clear()

                session["UserID"] = user["UserID"]
                session["FirstName"] = user["FirstName"]
                session["Role"] = user["Role"]

                return redirect(url_for("home"))

            return render_template(
                "login.html",
                error="Invalid email or password"
            )

        finally:
            cursor.close()
            cnx.close()

    return render_template("login.html")


# Logout
@users_bp.route("/logout", methods=["POST"])
def logout():

    session.clear()

    return redirect(url_for("users.login"))


# Open the user management page
@users_bp.route("/users-page")
@login_required
@admin_required
def users_page():

    return render_template("users.html")


# GET all users
@users_bp.route("/users", methods=["GET"])
@admin_required
def get_all_users():

    cnx = get_db_connection()
    cursor = cnx.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT * FROM AllUsers ORDER BY UserID"
        )

        rows = cursor.fetchall()

        return jsonify(rows), 200

    finally:
        cursor.close()
        cnx.close()


# GET a specific user
@users_bp.route("/users/<int:user_id>", methods=["GET"])
@admin_required
def get_user(user_id):

    cnx = get_db_connection()
    cursor = cnx.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT * FROM AllUsers WHERE UserID = %s",
            (user_id,)
        )

        user = cursor.fetchone()

        if not user:
            return jsonify({
                "error": "User does not exist"
            }), 404

        return jsonify(user), 200

    finally:
        cursor.close()
        cnx.close()


# POST a new user
@users_bp.route("/users", methods=["POST"])
@admin_required
def create_user():

    data = request.get_json(silent=True) or {}

    first_name = data.get("FirstName", "").strip()
    last_name = data.get("LastName", "").strip()
    email = data.get("Email", "").strip()
    password = data.get("Password", "")
    role = data.get("Role", "Borrower")

    if not first_name or not last_name or not email:
        return jsonify({
            "error": "All fields are required"
        }), 400

    if len(password) < 8:
        return jsonify({
            "error": "Password must be at least 8 characters"
        }), 400

    if role not in ("Borrower", "Admin"):
        return jsonify({
            "error": "Invalid role"
        }), 400

    password_hash = generate_password_hash(password)

    cnx = get_db_connection()
    cursor = cnx.cursor()

    try:
        cursor.callproc(
            "CreateUser",
            (
                first_name,
                last_name,
                email,
                password_hash,
                role
            )
        )

        cnx.commit()

        return jsonify({
            "message": "User created successfully"
        }), 201

    except Error as e:

        cnx.rollback()

        return jsonify({"error": e.msg}), 400

    finally:
        cursor.close()
        cnx.close()


# PUT updated user information
@users_bp.route("/users/<int:user_id>", methods=["PUT"])
@admin_required
def update_user(user_id):

    data = request.get_json(silent=True) or {}

    first_name = data.get("FirstName", "").strip()
    last_name = data.get("LastName", "").strip()
    email = data.get("Email", "").strip()
    role = data.get("Role", "")

    if not first_name or not last_name or not email:
        return jsonify({
            "error": "All fields are required"
        }), 400

    if role not in ("Borrower", "Admin"):
        return jsonify({
            "error": "Invalid role"
        }), 400

    # Prevent admins from removing their own admin role
    if user_id == session["UserID"] and role != "Admin":
        return jsonify({
            "error": "Cannot remove your own admin role"
        }), 400

    cnx = get_db_connection()
    cursor = cnx.cursor()

    try:
        cursor.callproc(
            "UpdateUser",
            (
                user_id,
                first_name,
                last_name,
                email,
                role
            )
        )

        cnx.commit()

        return jsonify({
            "message": "User updated successfully"
        }), 200

    except Error as e:

        cnx.rollback()

        return jsonify({"error": e.msg}), 400

    finally:
        cursor.close()
        cnx.close()


# DELETE a user
@users_bp.route("/users/<int:user_id>", methods=["DELETE"])
@admin_required
def delete_user(user_id):

    # Prevent admins from deleting their own account
    if user_id == session["UserID"]:
        return jsonify({
            "error": "Cannot delete your own account"
        }), 400

    cnx = get_db_connection()
    cursor = cnx.cursor()

    try:
        cursor.callproc("DeleteUser", (user_id,))

        cnx.commit()

        return jsonify({
            "message": "User deleted successfully"
        }), 200

    except Error as e:

        cnx.rollback()

        return jsonify({"error": e.msg}), 400

    finally:
        cursor.close()
        cnx.close()