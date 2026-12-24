import os
import json
import base64
from io import BytesIO
from datetime import date, datetime, timedelta
from functools import wraps

from flask import (
    Flask, render_template, request,
    redirect, url_for, session, jsonify, send_file
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from openpyxl import Workbook

from config import Config
from db import get_db, init_db
from face_engine import FaceEngine


app = Flask(__name__)
app.config.from_object(Config)

engine = FaceEngine()

os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)


# LOGIN REQUIRED
def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if "admin_id" not in session:
            return redirect(url_for("login"))
        return func(*args, **kwargs)
    return wrapper


# HOME
@app.route("/")
def home():
    if "admin_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


# ADMIN SETUP
@app.route("/setup-admin", methods=["GET", "POST"])
def setup_admin():

    db = get_db()
    cur = db.cursor(dictionary=True)

    cur.execute("SELECT COUNT(*) AS total FROM admins")
    total = cur.fetchone()["total"]

    if total > 0:
        cur.close()
        db.close()
        return "Admin already exists."

    if request.method == "POST":

        name = request.form["name"]
        username = request.form["username"]
        password = generate_password_hash(
            request.form["password"]
        )

        cur.execute(
            """
            INSERT INTO admins
            (name, username, password_hash)
            VALUES (%s, %s, %s)
            """,
            (name, username, password)
        )

        db.commit()
        cur.close()
        db.close()

        return redirect(url_for("login"))

    cur.close()
    db.close()

    return render_template("setup_admin.html")


# ADMIN LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        db = get_db()
        cur = db.cursor(dictionary=True)

        cur.execute(
            "SELECT * FROM admins WHERE username=%s",
            (request.form["username"],)
        )

        admin = cur.fetchone()

        cur.close()
        db.close()

        if admin and check_password_hash(
            admin["password_hash"],
            request.form["password"]
        ):

            session["admin_id"] = admin["id"]
            session["admin_name"] = admin["name"]

            return redirect(url_for("dashboard"))

        return render_template(
            "login.html",
            error="Invalid username or password"
        )

    return render_template("login.html")


# LOGOUT
@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


# DASHBOARD
@app.route("/dashboard")
@login_required
def dashboard():
    db = get_db()
    cur = db.cursor(dictionary=True)

    cur.execute("SELECT COUNT(*) AS total FROM students")
    students = cur.fetchone()["total"]

    cur.execute(
        "SELECT COUNT(*) AS total FROM attendance WHERE attendance_date=%s",
        (date.today(),)
    )
    present = cur.fetchone()["total"]

    cur.execute("SELECT COUNT(*) AS total FROM attendance")
    total_attendance = cur.fetchone()["total"]

    percentage = round((present / students) * 100, 2) if students else 0

    weekly_labels = []
    weekly_data = []

    for i in range(6, -1, -1):
        day = date.today() - timedelta(days=i)

        cur.execute(
            "SELECT COUNT(*) AS total FROM attendance WHERE attendance_date=%s",
            (day,)
        )

        weekly_labels.append(day.strftime("%d %b"))
        weekly_data.append(cur.fetchone()["total"])

    monthly_labels = []
    monthly_data = []

    for i in range(11, -1, -1):
        month_date = date.today().replace(day=1) - timedelta(days=i * 30)
        month_start = month_date.replace(day=1)

        if month_start.month == 12:
            next_month = month_start.replace(
                year=month_start.year + 1, month=1
            )
        else:
            next_month = month_start.replace(
                month=month_start.month + 1
            )

        cur.execute("""
            SELECT COUNT(*) AS total
            FROM attendance
            WHERE attendance_date >= %s
            AND attendance_date < %s
        """, (month_start, next_month))

        monthly_labels.append(month_start.strftime("%b %Y"))
        monthly_data.append(cur.fetchone()["total"])

    cur.close()
    db.close()

    return render_template(
        "dashboard.html",
        students=students,
        present=present,
        total_attendance=total_attendance,
        percentage=percentage,
        weekly_labels=weekly_labels,
        weekly_data=weekly_data,
        monthly_labels=monthly_labels,
        monthly_data=monthly_data
    )


# STUDENT REGISTRATION
@app.route("/students", methods=["GET", "POST"])
@login_required
def students():

    if request.method == "POST":

        try:

            photo = request.form["photo"]

            image_bytes = base64.b64decode(
                photo.split(",")[-1]
            )

            embedding = engine.embedding_from_bytes(
                image_bytes
            )

            name = request.form["name"]
            roll = request.form["roll_no"]
            course = request.form["course"]

            filename = (
                f"{roll}_{datetime.now().timestamp()}.jpg"
            )

            path = os.path.join(
                Config.UPLOAD_FOLDER,
                filename
            )

            with open(path, "wb") as file:
                file.write(image_bytes)

            db = get_db()
            cur = db.cursor()

            cur.execute(
                """
                INSERT INTO students
                (name, roll_no, course, photo_path, face_embedding)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    name,
                    roll,
                    course,
                    path,
                    json.dumps(embedding.tolist())
                )
            )

            db.commit()
            cur.close()
            db.close()

            return redirect(url_for("students"))

        except Exception as e:

            return render_template(
                "students.html",
                error=str(e)
            )

    db = get_db()
    cur = db.cursor(dictionary=True)

    cur.execute(
        "SELECT * FROM students ORDER BY id DESC"
    )

    data = cur.fetchall()

    cur.close()
    db.close()

    return render_template(
        "students.html",
        students=data
    )

# EDIT STUDENT
@app.route("/edit-student/<int:student_id>", methods=["GET", "POST"])
@login_required
def edit_student(student_id):

    db = get_db()
    cur = db.cursor(dictionary=True)

    if request.method == "POST":
        name = request.form["name"].strip()
        roll_no = request.form["roll_no"].strip()
        course = request.form["course"].strip()

        cur.execute("""
            UPDATE students
            SET name=%s, roll_no=%s, course=%s
            WHERE id=%s
        """, (name, roll_no, course, student_id))

        db.commit()
        cur.close()
        db.close()

        return redirect(url_for("students"))

    cur.execute(
        "SELECT id, name, roll_no, course, created_at FROM students WHERE id=%s",
        (student_id,)
    )

    student = cur.fetchone()

    cur.close()
    db.close()

    if not student:
        return "Student not found", 404

    return render_template(
        "edit_student.html",
        student=student
    )


# DELETE STUDENT
@app.route("/delete-student/<int:student_id>", methods=["POST"])
@login_required
def delete_student(student_id):

    db = get_db()
    cur = db.cursor(dictionary=True)

    cur.execute(
        "SELECT photo_path FROM students WHERE id=%s",
        (student_id,)
    )

    student = cur.fetchone()

    if not student:
        cur.close()
        db.close()
        return "Student not found", 404

    photo_path = student["photo_path"]

    try:
        cur.execute(
            "DELETE FROM attendance WHERE student_id=%s",
            (student_id,)
        )

        cur.execute(
            "DELETE FROM students WHERE id=%s",
            (student_id,)
        )

        db.commit()

        if photo_path and os.path.isfile(photo_path):
            os.remove(photo_path)

    except Exception:
        db.rollback()
        cur.close()
        db.close()
        raise

    cur.close()
    db.close()

    return redirect(url_for("students"))
# FACE RECOGNITION AND ATTENDANCE
@app.route("/api/recognize", methods=["POST"])
@login_required
def recognize():

    try:

        photo = request.json["photo"]

        image_bytes = base64.b64decode(
            photo.split(",")[-1]
        )

        new_embedding = engine.embedding_from_bytes(
            image_bytes
        )

        db = get_db()
        cur = db.cursor(dictionary=True)

        cur.execute("SELECT * FROM students")
        students = cur.fetchall()

        best_student = None
        best_score = 0

        for student in students:

            old_embedding = json.loads(
                student["face_embedding"]
            )

            score = engine.similarity(
                new_embedding,
                old_embedding
            )

            if score > best_score:

                best_score = score
                best_student = student

        if (
            best_student is None
            or best_score < Config.FACE_MATCH_THRESHOLD
        ):

            cur.close()
            db.close()

            return jsonify({
                "status": "unknown",
                "message": "Face not recognized"
            })

        cur.execute(
            """
            INSERT IGNORE INTO attendance
            (
                student_id,
                attendance_date,
                attendance_time,
                match_score
            )
            VALUES (%s, %s, %s, %s)
            """,
            (
                best_student["id"],
                date.today(),
                datetime.now().time(),
                best_score
            )
        )

        db.commit()

        cur.close()
        db.close()

        return jsonify({
            "status": "success",
            "name": best_student["name"],
            "roll_no": best_student["roll_no"],
            "score": round(best_score, 3)
        })

    except Exception as e:

        return jsonify({
            "status": "error",
            "message": str(e)
        }), 400


# ATTENDANCE RECORDS
@app.route("/attendance")
@login_required
def attendance():
    db = get_db()
    cur = db.cursor(dictionary=True)

    search_query = request.args.get("q", "").strip()
    selected_date = request.args.get("date", "").strip()

    query = """
        SELECT
            attendance.id,
            students.name,
            students.roll_no,
            attendance.attendance_date,
            attendance.attendance_time,
            attendance.match_score
        FROM attendance
        JOIN students
        ON students.id = attendance.student_id
    """

    conditions = []
    params = []

    if search_query:
        conditions.append(
            "(students.name LIKE %s OR students.roll_no LIKE %s)"
        )
        search_value = "%" + search_query + "%"
        params.extend([search_value, search_value])

    if selected_date:
        conditions.append("attendance.attendance_date = %s")
        params.append(selected_date)

    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    query += """
        ORDER BY attendance.attendance_date DESC,
        attendance.attendance_time DESC
    """

    cur.execute(query, tuple(params))
    records = cur.fetchall()

    cur.close()
    db.close()

    return render_template(
        "attendance.html",
        records=records,
        search_query=search_query,
        selected_date=selected_date
    )

# EXPORT ATTENDANCE TO EXCEL
@app.route("/export-attendance")
@login_required
def export_attendance():

    db = get_db()
    cur = db.cursor(dictionary=True)

    cur.execute(
        """
        SELECT
            attendance.attendance_date,
            attendance.attendance_time,
            students.name,
            students.roll_no,
            students.course,
            attendance.match_score
        FROM attendance
        JOIN students
        ON students.id = attendance.student_id
        ORDER BY attendance.id DESC
        """
    )

    records = cur.fetchall()

    cur.close()
    db.close()

    workbook = Workbook()
    sheet = workbook.active

    sheet.title = "Attendance Report"

    sheet.append([
        "Date",
        "Time",
        "Name",
        "Roll Number",
        "Course",
        "Match Score"
    ])

    for record in records:

        sheet.append([
            str(record["attendance_date"]),
            str(record["attendance_time"]),
            record["name"],
            record["roll_no"],
            record["course"],
            record["match_score"]
        ])

    output = BytesIO()

    workbook.save(output)
    output.seek(0)

    return send_file(
        output,
        as_attachment=True,
        download_name="Attendance_Report.xlsx",
        mimetype=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        )
    )


# DATE WISE REPORTS
@app.route("/reports")
@login_required
def reports():

    selected_date = (
        request.args.get("date")
        or str(date.today())
    )

    db = get_db()
    cur = db.cursor(dictionary=True)

    cur.execute(
        """
        SELECT
            attendance.*,
            students.name,
            students.roll_no
        FROM attendance
        JOIN students
        ON students.id = attendance.student_id
        WHERE attendance_date=%s
        ORDER BY attendance_time DESC
        """,
        (selected_date,)
    )

    records = cur.fetchall()

    cur.close()
    db.close()

    return render_template(
        "reports.html",
        records=records,
        selected_date=selected_date
    )


# RUN APPLICATION
if __name__ == "__main__":

    init_db()

    print("DATABASE TABLES READY")

    app.run(debug=True)