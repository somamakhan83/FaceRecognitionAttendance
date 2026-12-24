import mysql.connector
from config import Config

def get_db():
    return mysql.connector.connect(
        host=Config.DB_HOST,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        database=Config.DB_NAME
    )

try:
    db = get_db()
    print("DATABASE CONNECTED SUCCESSFULLY")
    db.close()
except Exception as e:
    print("DATABASE ERROR:", e)