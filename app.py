import os

from flask import Flask, render_template, jsonify
from db_connection import get_db_connection

from routes.users import users_bp
from routes.items import items_bp
from routes.loans import loans_bp
from routes.reservations import reservations_bp

app = Flask(__name__)
app.secret_key = os.environ["FLASK_SECRET_KEY"]

# Register individual team members' routes
app.register_blueprint(users_bp)
app.register_blueprint(items_bp)
app.register_blueprint(loans_bp)
app.register_blueprint(reservations_bp)


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/test-db")
def test_db():
    try:
        cnx = get_db_connection()
        cursor = cnx.cursor()

        cursor.execute("SELECT DATABASE()")
        result = cursor.fetchone()

        return jsonify({
            "message": "Database connection successful",
            "database": result[0]
        }), 200

    except Exception as e:
        print(e)

        return jsonify({
            "error": "Database connection failed"
        }), 500

    finally:
        if "cursor" in locals():
            cursor.close()

        if "cnx" in locals():
            cnx.close()


if __name__ == "__main__":
    app.run(port=8080, debug=True)