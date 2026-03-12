from flask import Blueprint, render_template, request, redirect, url_for, flash
from models import db, Certificate, User
from datetime import date

admin_bp = Blueprint("admin", __name__)
@admin_bp.route("/admin_dashboard")
def admin_dashboard():

    total_users = User.query.count()
    total_certificates = Certificate.query.count()

    today_certificates = Certificate.query.filter(
        Certificate.issue_date == date.today()
    ).count()

    return render_template(
        "admin_dashboard.html",
        total_users=total_users,
        total_certificates=total_certificates,
        today_certificates=today_certificates
    )
@admin_bp.route("/delete_certificate/<int:id>")
def delete_certificate(id):

    cert = Certificate.query.get(id)

    if cert:
        db.session.delete(cert)
        db.session.commit()
        flash("Certificate deleted successfully")

    return redirect(url_for("admin.admin_dashboard"))
@admin_bp.route("/edit_certificate/<int:id>", methods=["GET", "POST"])
def edit_certificate(id):

    cert = Certificate.query.get(id)

    if request.method == "POST":
        cert.student_name = request.form["student_name"]
        cert.course = request.form["course"]

        db.session.commit()
        flash("Certificate updated")

        return redirect(url_for("admin.admin_dashboard"))

    return render_template("edit_certificate.html", cert=cert)
@admin_bp.route("/manage_users")
def manage_users():

    users = User.query.all()

    return render_template("manage_users.html", users=users)
@admin_bp.route("/delete_user/<int:id>")
def delete_user(id):

    user = User.query.get(id)

    if user:
        db.session.delete(user)
        db.session.commit()

    return redirect(url_for("admin.manage_users"))
