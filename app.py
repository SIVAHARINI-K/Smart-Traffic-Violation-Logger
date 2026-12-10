from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
    send_file
)

from config import Config
from models import db, Violation

import os
import uuid
import qrcode
from datetime import datetime

from werkzeug.utils import secure_filename

# PDF
from reportlab.pdfgen import canvas

# Excel
from openpyxl import Workbook

# -----------------------------
# Flask App
# -----------------------------
app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)

# -----------------------------
# Upload Folders
# -----------------------------
UPLOAD_FOLDER = os.path.join("static", "uploads")
QR_FOLDER = os.path.join("static", "qr_codes")

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(QR_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# -----------------------------
# Create Database
# -----------------------------
with app.app_context():
    db.create_all()

# -----------------------------
# Demo Login Credentials
# -----------------------------
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"

# -----------------------------
# Login Required Decorator
# -----------------------------
from functools import wraps

def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):

        if not session.get("logged_in"):

            flash("Please login first.", "warning")

            return redirect(url_for("login"))

        return func(*args, **kwargs)

    return wrapper

# -----------------------------
# Login
# -----------------------------
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:

            session["logged_in"] = True

            flash("Login Successful!", "success")

            return redirect(url_for("dashboard"))

        else:

            flash("Invalid Username or Password", "danger")

    return render_template("login.html")

# -----------------------------
# Logout
# -----------------------------
@app.route("/logout")
def logout():

    session.clear()

    flash("Logged out successfully.", "info")

    return redirect(url_for("login"))

# -----------------------------
# Dashboard
# -----------------------------
@app.route("/")
@login_required
def dashboard():

    total = Violation.query.count()

    paid = Violation.query.filter_by(
        status="Paid"
    ).count()

    unpaid = Violation.query.filter_by(
        status="Unpaid"
    ).count()

    today = datetime.now().strftime("%Y-%m-%d")

    today_cases = Violation.query.filter_by(
        date=today
    ).count()

    recent = Violation.query.order_by(
        Violation.id.desc()
    ).limit(5).all()

    return render_template(
        "dashboard.html",
        total=total,
        paid=paid,
        unpaid=unpaid,
        today_cases=today_cases,
        recent=recent
    )
# -----------------------------------------
# Add Violation
# -----------------------------------------
@app.route("/add", methods=["GET", "POST"])
@login_required
def add_violation():

    if request.method == "POST":

        vehicle_number = request.form["vehicle_number"]

        violation_type = request.form["violation_type"]

        location = request.form["location"]

        date = request.form["date"]

        fine_amount = request.form["fine_amount"]

        evidence = request.files.get("evidence")

        image_name = ""

        if evidence and evidence.filename != "":

            filename = secure_filename(evidence.filename)

            extension = filename.split(".")[-1]

            image_name = f"{uuid.uuid4()}.{extension}"

            evidence.save(
                os.path.join(
                    app.config["UPLOAD_FOLDER"],
                    image_name
                )
            )

        violation = Violation(

            vehicle_number=vehicle_number,

            violation_type=violation_type,

            location=location,

            date=date,

            fine_amount=int(fine_amount),

            status="Unpaid",

            evidence_image=image_name

        )

        db.session.add(violation)

        db.session.commit()

        # -----------------------
        # Generate QR Code
        # -----------------------

        qr_url = url_for(
            "status",
            violation_id=violation.id,
            _external=True
        )

        qr = qrcode.make(qr_url)

        qr_name = f"QR_{violation.id}.png"

        qr.save(
            os.path.join(
                QR_FOLDER,
                qr_name
            )
        )

        violation.qr_image = qr_name

        db.session.commit()

        flash(
            "Violation Added Successfully!",
            "success"
        )

        return redirect(
            url_for("history")
        )

    return render_template(
        "add_violation.html"
    )


# -----------------------------------------
# QR Download
# -----------------------------------------
@app.route("/download_qr/<int:violation_id>")
@login_required
def download_qr(violation_id):

    violation = Violation.query.get_or_404(
        violation_id
    )

    file_path = os.path.join(
        QR_FOLDER,
        violation.qr_image
    )

    return send_file(
        file_path,
        as_attachment=True
    )
# -----------------------------------------
# View History with Search & Filters
# -----------------------------------------
@app.route("/history")
@login_required
def history():

    vehicle = request.args.get("vehicle")
    status = request.args.get("status")
    violation_type = request.args.get("type")

    query = Violation.query

    if vehicle:
        query = query.filter(
            Violation.vehicle_number.contains(vehicle)
        )

    if status:
        query = query.filter(
            Violation.status == status
        )

    if violation_type:
        query = query.filter(
            Violation.violation_type == violation_type
        )

    violations = query.order_by(
        Violation.id.desc()
    ).all()

    return render_template(
        "history.html",
        violations=violations
    )


# -----------------------------------------
# Edit Violation
# -----------------------------------------
@app.route("/edit/<int:violation_id>", methods=["GET", "POST"])
@login_required
def edit_violation(violation_id):

    violation = Violation.query.get_or_404(
        violation_id
    )

    if request.method == "POST":

        violation.vehicle_number = request.form["vehicle_number"]

        violation.violation_type = request.form["violation_type"]

        violation.location = request.form["location"]

        violation.date = request.form["date"]

        violation.fine_amount = int(
            request.form["fine_amount"]
        )

        evidence = request.files.get("evidence")

        if evidence and evidence.filename != "":

            filename = secure_filename(
                evidence.filename
            )

            extension = filename.split(".")[-1]

            image_name = f"{uuid.uuid4()}.{extension}"

            evidence.save(
                os.path.join(
                    app.config["UPLOAD_FOLDER"],
                    image_name
                )
            )

            violation.evidence_image = image_name

        db.session.commit()

        flash(
            "Violation Updated Successfully!",
            "success"
        )

        return redirect(
            url_for("history")
        )

    return render_template(
        "edit_violation.html",
        violation=violation
    )


# -----------------------------------------
# Update Payment Status
# -----------------------------------------
@app.route("/update/<int:violation_id>", methods=["GET", "POST"])
@login_required
def update_status(violation_id):

    violation = Violation.query.get_or_404(
        violation_id
    )

    if request.method == "POST":

        violation.status = "Paid"

        db.session.commit()

        flash(
            "Payment Status Updated!",
            "success"
        )

        return redirect(
            url_for("history")
        )

    return render_template(
        "update_status.html",
        violation=violation
    )


# -----------------------------------------
# Delete Violation
# -----------------------------------------
@app.route("/delete/<int:violation_id>")
@login_required
def delete_violation(violation_id):

    violation = Violation.query.get_or_404(
        violation_id
    )

    # Delete QR Image
    if violation.qr_image:

        qr_path = os.path.join(
            QR_FOLDER,
            violation.qr_image
        )

        if os.path.exists(qr_path):
            os.remove(qr_path)

    # Delete Evidence Image
    if violation.evidence_image:

        image_path = os.path.join(
            UPLOAD_FOLDER,
            violation.evidence_image
        )

        if os.path.exists(image_path):
            os.remove(image_path)

    db.session.delete(
        violation
    )

    db.session.commit()

    flash(
        "Violation Deleted Successfully!",
        "danger"
    )

    return redirect(
        url_for("history")
    )


# -----------------------------------------
# Public QR Status Page
# -----------------------------------------
@app.route("/status/<int:violation_id>")
def status(violation_id):

    violation = Violation.query.get_or_404(
        violation_id
    )

    return render_template(
        "status.html",
        violation=violation
    )
# -----------------------------------------
# Export PDF Report
# -----------------------------------------
@app.route("/export/pdf")
@login_required
def export_pdf():

    pdf_file = "Traffic_Violation_Report.pdf"

    c = canvas.Canvas(pdf_file)

    c.setFont("Helvetica-Bold", 16)
    c.drawString(150, 800, "Traffic Violation Report")

    c.setFont("Helvetica", 11)

    y = 760

    violations = Violation.query.all()

    c.drawString(30, y, "ID")
    c.drawString(60, y, "Vehicle")
    c.drawString(170, y, "Violation")
    c.drawString(300, y, "Fine")
    c.drawString(360, y, "Status")
    c.drawString(430, y, "Date")

    y -= 20

    for v in violations:

        c.drawString(30, y, str(v.id))
        c.drawString(60, y, v.vehicle_number)
        c.drawString(170, y, v.violation_type)
        c.drawString(300, y, str(v.fine_amount))
        c.drawString(360, y, v.status)
        c.drawString(430, y, v.date)

        y -= 20

        if y < 50:
            c.showPage()
            y = 780

    c.save()

    return send_file(
        pdf_file,
        as_attachment=True
    )


# -----------------------------------------
# Export Excel
# -----------------------------------------
@app.route("/export/excel")
@login_required
def export_excel():

    workbook = Workbook()

    sheet = workbook.active

    sheet.title = "Violations"

    sheet.append([
        "ID",
        "Vehicle Number",
        "Violation",
        "Location",
        "Date",
        "Fine",
        "Status"
    ])

    violations = Violation.query.all()

    for v in violations:

        sheet.append([
            v.id,
            v.vehicle_number,
            v.violation_type,
            v.location,
            v.date,
            v.fine_amount,
            v.status
        ])

    excel_file = "Traffic_Violation_Report.xlsx"

    workbook.save(excel_file)

    return send_file(
        excel_file,
        as_attachment=True
    )


# -----------------------------------------
# Dashboard Chart Data
# -----------------------------------------
@app.route("/chart-data")
@login_required
def chart_data():

    paid = Violation.query.filter_by(
        status="Paid"
    ).count()

    unpaid = Violation.query.filter_by(
        status="Unpaid"
    ).count()

    return {
        "labels": [
            "Paid",
            "Unpaid"
        ],
        "values": [
            paid,
            unpaid
        ]
    }


# -----------------------------------------
# Violation Statistics
# -----------------------------------------
@app.route("/statistics")
@login_required
def statistics():

    total = Violation.query.count()

    paid = Violation.query.filter_by(
        status="Paid"
    ).count()

    unpaid = Violation.query.filter_by(
        status="Unpaid"
    ).count()

    return {
        "total": total,
        "paid": paid,
        "unpaid": unpaid
    }


# -----------------------------------------
# Error Pages
# -----------------------------------------
@app.errorhandler(404)
def page_not_found(error):

    return render_template(
        "404.html"
    ), 404


@app.errorhandler(500)
def internal_server_error(error):

    return render_template(
        "500.html"
    ), 500


# -----------------------------------------
# Run Flask
# -----------------------------------------
if __name__ == "__main__":

    app.run(
        debug=True
    )