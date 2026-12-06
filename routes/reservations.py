from contextlib import contextmanager
from hmac import compare_digest

from flask import Blueprint, abort, current_app, flash, jsonify, redirect
from flask import render_template, request, session, url_for
from mysql.connector import Error, IntegrityError

from db_connection import get_db_connection
from routes.users import get_current_user


reservations_bp = Blueprint("reservations", __name__)


class ReservationError(Exception):
    def __init__(self, message, status=409):
        super().__init__(message)
        self.status = status


@contextmanager
def database(actor=None):
    connection = get_db_connection()
    try:
        if actor is not None:
            connection.start_transaction()
        cursor = connection.cursor(dictionary=True, buffered=True)
        try:
            if actor is not None:
                cursor.execute("SET @audit_actor_user_id = %s", (actor,))
            yield cursor
            if actor is not None:
                connection.commit()
        finally:
            cursor.close()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def current_user():
    user = get_current_user()
    if user is None:
        abort(401)
    return user


@reservations_bp.before_request
def check_csrf():
    if request.method in ("POST", "PUT"):
        expected = session.get("csrf_token", "")
        provided = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token", "")
        if not expected or not compare_digest(expected, provided):
            abort(403)


def json_response():
    return request.is_json or request.accept_mimetypes.best == "application/json"


def result(message, status, **data):
    if json_response():
        return jsonify(message=message, **data), status
    flash(message, "error" if status >= 400 else "success")
    return redirect(url_for("reservations.list_reservations"), code=303)


@reservations_bp.get("/reservations-page")
@reservations_bp.get("/reservations")
def list_reservations():
    if not session.get("UserID") and not json_response():
        return redirect(url_for("users.login"))
    user = current_user()
    admin = user["Role"] == "Admin"
    query = """
        SELECT r.ReservationID, r.UserID, r.ItemID, i.ItemName,
               r.ReservationDate, r.Status
        FROM Reservations AS r JOIN Items AS i ON i.ItemID = r.ItemID
    """
    with database() as cursor:
        if admin:
            cursor.execute(query + " ORDER BY r.ReservationID DESC")
        else:
            cursor.execute(
                query + " WHERE r.UserID = %s ORDER BY r.ReservationID DESC",
                (user["UserID"],),
            )
        reservations = cursor.fetchall()
        items = []
        if not admin:
            cursor.execute("""
                SELECT ItemID, ItemName, Category
                FROM Items WHERE IsActive = TRUE ORDER BY ItemName, ItemID
            """)
            items = cursor.fetchall()
    if json_response():
        return jsonify(reservations=reservations, items=items)
    return render_template(
        "reservations.html", reservations=reservations, items=items,
        admin=admin,
    )


@reservations_bp.post("/reservations")
def create_reservation():
    user = current_user()
    if user["Role"] != "Borrower":
        abort(403)
    payload = request.get_json(silent=True) if request.is_json else request.form
    item_id = str(payload.get("ItemID", "")) if hasattr(payload, "get") else ""
    if not item_id.isascii() or not item_id.isdigit() or len(item_id) > 10:
        return result("Choose a valid item.", 400)
    item_id = int(item_id)
    if not 0 < item_id <= 2147483647:
        return result("Choose a valid item.", 400)
    try:
        with database(user["UserID"]) as cursor:
            cursor.execute("SELECT IsActive FROM Items WHERE ItemID = %s FOR UPDATE", (item_id,))
            item = cursor.fetchone()
            if item is None or not item["IsActive"]:
                raise ReservationError("This item is unavailable for reservations.")
            cursor.execute("""
                SELECT LoanID FROM Loans
                WHERE ItemID = %s AND UserID = %s AND ReturnDate IS NULL
                LIMIT 1 FOR UPDATE
            """, (item_id, user["UserID"]))
            if cursor.fetchone():
                raise ReservationError("You already have this item checked out.")
            cursor.execute("""
                INSERT INTO Reservations (UserID, ItemID) VALUES (%s, %s)
            """, (user["UserID"], item_id))
            reservation_id = cursor.lastrowid
    except ReservationError as error:
        return result(str(error), error.status)
    except IntegrityError as error:
        if error.errno == 1062:
            return result("You already have a pending reservation for this item.", 409)
        current_app.logger.exception("Could not create reservation")
        return result("Could not create the reservation.", 500)
    except Error:
        current_app.logger.exception("Could not create reservation")
        return result("Could not create the reservation.", 500)
    return result("Reservation created.", 201, ReservationID=reservation_id)


@reservations_bp.route("/reservations/<int:reservation_id>/cancel", methods=["POST", "PUT"])
def cancel_reservation(reservation_id):
    user = current_user()
    try:
        with database(user["UserID"]) as cursor:
            cursor.execute(
                "SELECT UserID, ItemID FROM Reservations WHERE ReservationID = %s",
                (reservation_id,),
            )
            reservation = cursor.fetchone()
            if reservation is None or (
                user["Role"] != "Admin" and reservation["UserID"] != user["UserID"]
            ):
                raise ReservationError("Reservation not found.", 404)
            cursor.execute("SELECT ItemID FROM Items WHERE ItemID = %s FOR UPDATE", (reservation["ItemID"],))
            cursor.execute("""
                UPDATE Reservations SET Status = 'Canceled'
                WHERE ReservationID = %s AND ItemID = %s AND UserID = %s
                  AND Status = 'Pending'
            """, (reservation_id, reservation["ItemID"], reservation["UserID"]))
            if cursor.rowcount != 1:
                raise ReservationError("Only pending reservations can be canceled.")
    except ReservationError as error:
        return result(str(error), error.status)
    except Error:
        current_app.logger.exception("Could not cancel reservation")
        return result("Could not cancel the reservation.", 500)
    return result("Reservation canceled.", 200)


@reservations_bp.get("/audit")
def view_audit():
    user = current_user()
    if user["Role"] != "Admin":
        abort(403)
    with database() as cursor:
        cursor.execute("""
            SELECT AuditID, UserID, TableName, RecordID, ActionType, OldValue,
                   NewValue, ActionDate
            FROM AuditLog ORDER BY AuditID DESC LIMIT 100
        """)
        audit_rows = cursor.fetchall()
    if json_response():
        return jsonify(audit_rows=audit_rows)
    return render_template("reservations.html", audit_rows=audit_rows, admin=True)
