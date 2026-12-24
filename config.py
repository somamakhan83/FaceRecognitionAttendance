import os

class Config:
    SECRET_KEY = "face_attendance_secret_2026"

    DB_HOST = "localhost"
    DB_USER = "root"
    DB_PASSWORD = ""
    DB_NAME = "face_attendance"

    UPLOAD_FOLDER = os.path.join(
        os.getcwd(), "uploads"
    )

    FACE_MATCH_THRESHOLD = 0.45