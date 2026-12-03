import mysql.connector
import json
from pathlib import Path

# Load database credentials
config_path = Path(__file__).parent / "db.json"

with open(config_path) as config_file:
    credentials = json.load(config_file)

credentials = credentials["localhost"]


# Connect to MySQL
def get_db_connection():
    return mysql.connector.connect(
        host=credentials["host"],
        user=credentials["user"],
        password=credentials["password"],
        database=credentials["database"]
    )