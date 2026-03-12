import boto3
from flask import Flask, request, render_template, redirect, session
from models import db, Certificate, User
import hashlib
import qrcode
import os
from flask_mail import Mail, Message
from blockchain import create_block, verify_block, rebuild_blockchain_from_db
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from datetime import datetime


app = Flask(__name__)
app.secret_key = "super_secret_key"

# ================= DATABASE CONFIG =================
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:Chinna%402005@localhost/certificate_db1'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)
# ================= EMAIL CONFIG =================

app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'hemasripolisetty12@gmail.com'
app.config['MAIL_PASSWORD'] = 'lcpowsclqbvwpqkc'

mail = Mail(app)
# ================= AWS S3 CONFIG =================


AWS_ACCESS_KEY = os.getenv("AWS_ACCESS_KEY")
AWS_SECRET_KEY = os.getenv("AWS_SECRET_KEY")
AWS_BUCKET_NAME = "certificate-cloud-project-123"

print("AWS ACCESS:", os.getenv("AWS_ACCESS_KEY"))
print("AWS SECRET:", os.getenv("AWS_SECRET_KEY"))

s3 = boto3.client(
    "s3",
    region_name="ap-south-1",   # important
    aws_access_key_id=AWS_ACCESS_KEY,
    aws_secret_access_key=AWS_SECRET_KEY
)
# ================= WELCOME PAGE =================
@app.route("/")
def welcome():
    return render_template("welcome.html")


# ================= STUDENT LOGIN =================
@app.route("/student_login", methods=["GET", "POST"])
def student_login():

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        student = User.query.filter_by(
            username=username,
            password=password,
            role="student"
        ).first()

        if student:
            session["username"] = username
            session["role"] = "student"
            return redirect("/student")

        return "Invalid Student Login"

    return render_template("student_login.html")


# ================= ADMIN LOGIN =================
@app.route("/admin_login", methods=["GET", "POST"])
def admin_login():

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        admin = User.query.filter_by(
            username=username,
            password=password,
            role="admin"
        ).first()

        if admin:
            session["username"] = username
            session["role"] = "admin"
            return redirect("/admin")

        return "Invalid Admin Login"

    return render_template("admin_login.html")


# ================= LOGOUT =================
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')


# ================= ADMIN DASHBOARD =================
@app.route('/admin')
def admin_dashboard():

    if session.get('role') != 'admin':
        return "Access Denied"

    certificates = Certificate.query.all()
    students = User.query.filter_by(role='student').all()

    return render_template("admin.html", certificates=certificates, students=students)


# ================= STUDENT DASHBOARD =================
@app.route('/student')
def student_dashboard():

    if session.get('role') != 'student':
        return "Access Denied"

    certificates = Certificate.query.filter_by(
        student_name=session.get('username')
    ).all()

    return render_template("student.html", certificates=certificates)


# ================= ISSUE CERTIFICATE =================
@app.route('/issue', methods=['POST'])
def issue():

    if session.get('role') != 'admin':
        return redirect('/')

    username = request.form['student']
    course = request.form['course']

    student_obj = User.query.filter_by(username=username, role='student').first()

    if not student_obj:
        return "Student not found"

    # HASH
    h = hashlib.sha256((username + course).encode()).hexdigest()

    # STORE IN DATABASE
    new_cert = Certificate(
        student_id=student_obj.id,
        student_name=username,
        course=course,
        certificate_hash=h,
        issued_by=session.get('username')
    )

    db.session.add(new_cert)
    db.session.commit()

    # BLOCKCHAIN
    create_block(h)

    # ================= QR CODE =================
    qr_folder = "static/qrcodes"
    os.makedirs(qr_folder, exist_ok=True)

    qr_path = f"{qr_folder}/{h}.png"
    qrcode.make(h).save(qr_path)

    # ================= PDF =================
    pdf_folder = "static/certificates"
    os.makedirs(pdf_folder, exist_ok=True)

    pdf_path = f"{pdf_folder}/{h}.pdf"

    c = canvas.Canvas(pdf_path, pagesize=A4)
    width, height = A4

    # Background
    c.setFillColor(HexColor("#f5f7fa"))
    c.rect(0, 0, width, height, fill=1)

    # Border
    c.setStrokeColor(HexColor("#2c3e50"))
    c.setLineWidth(6)
    c.rect(20, 20, width-40, height-40)

    c.setStrokeColor(HexColor("#3498db"))
    c.setLineWidth(2)
    c.rect(35, 35, width-70, height-70)

    # Logo
    if os.path.exists("static/logo.jpg"):
        c.drawImage("static/logo.jpg", 60, height-120, width=80, height=80)

    # Title
    c.setFont("Helvetica-Bold", 30)
    c.setFillColor(HexColor("#2c3e50"))
    c.drawCentredString(width/2, height-100, "CERTIFICATE OF COMPLETION")

    # Subtitle
    c.setFont("Helvetica", 16)
    c.drawCentredString(width/2, height-150, "This is proudly presented to")

    # Student Name
    c.setFont("Helvetica-Bold", 28)
    c.setFillColor(HexColor("#2980b9"))
    c.drawCentredString(width/2, height-220, username.upper())

    # Course
    c.setFont("Helvetica", 16)
    c.setFillColor(HexColor("#000"))
    c.drawCentredString(width/2, height-280, "For successfully completing the course")

    c.setFont("Helvetica-Bold", 22)
    c.setFillColor(HexColor("#27ae60"))
    c.drawCentredString(width/2, height-320, course)

    # Date
    today = datetime.today().strftime("%d %B %Y")

    c.setFont("Helvetica", 12)
    c.setFillColor(HexColor("#555"))
    c.drawString(80, 150, f"Issue Date : {today}")
    c.drawString(80, 120, "Issued By : Cloud Certificate Authority")

    

    # Signature
    if os.path.exists("static/signature.png"):
        c.drawImage("static/signature.png", width-220, 110, width=120, height=50)

    c.drawString(width-210, 95, "Authorized Signature")

    # QR Code
    c.drawImage(qr_path, width-150, height-260, width=100, height=100)

    c.setFont("Helvetica", 10)
    c.drawCentredString(width-100, height-275, "Scan to Verify")

    # Footer
    c.setFont("Helvetica-Oblique", 10)
    c.setFillColor(HexColor("#888"))
    c.drawCentredString(width/2, 60, "Verified using Blockchain Technology")
    c.save()
    # ================= UPLOAD TO AWS S3 =================

    try:
        s3.upload_file(
            pdf_path,
            AWS_BUCKET_NAME,
            f"certificates/{h}.pdf"
        )

        print("Uploaded to AWS S3 successfully")

    except Exception as e:
        print("S3 Upload Failed:", e)
    s3_link = f"https://{AWS_BUCKET_NAME}.s3.amazonaws.com/certificates/{h}.pdf"
    print("S3 Link:", s3_link)

    # ================= SEND EMAIL =================
    try:
        student_email = student_obj.email
        print("Student Email:", student_email)

        if not student_email:
            print("No email found for this student")
        else:
            msg = Message(
                subject="Your Certificate",
                sender=app.config['MAIL_USERNAME'],
                recipients=[student_email]
            )

            msg.body = f"""
Hello {username},

Congratulations!

Your certificate for the course "{course}" has been issued.

Download your certificate here:
{s3_link}

Regards,
Cloud Certificate Authority
"""

            with app.open_resource(pdf_path) as fp:
                msg.attach(f"{username}_certificate.pdf", "application/pdf", fp.read())

            mail.send(msg)
            print("Email sent successfully")

    except Exception as e:
        print("Email sending failed:", e)

    return redirect('/admin')

# ================= DELETE CERTIFICATE =================
@app.route('/delete/<cert_hash>')
def delete_certificate(cert_hash):

    if session.get('role') != 'admin':
        return redirect('/')

    cert = Certificate.query.filter_by(certificate_hash=cert_hash).first()

    if cert:
        db.session.delete(cert)
        db.session.commit()

    return redirect('/admin')


# ================= VERIFY CERTIFICATE =================
@app.route('/verify', methods=['GET', 'POST'])
def verify():

    if request.method == 'POST':
        h = request.form['hash'].strip()

        cert = Certificate.query.filter_by(certificate_hash=h).first()

        if cert and verify_block(h):
            return render_template("verify_result.html", valid=True, cert=cert)

        return render_template("verify_result.html", valid=False)

    return render_template('verify.html')


# ================= SEARCH =================
@app.route('/search', methods=['POST'])
def search():

    if session.get('role') != 'admin':
        return redirect('/')

    keyword = request.form['keyword']

    results = Certificate.query.filter(
        Certificate.student_name.like(f"%{keyword}%")
    ).all()

    students = User.query.filter_by(role='student').all()

    return render_template("admin.html", certificates=results, students=students)


# ================= RUN APP =================
if __name__ == '__main__':

    with app.app_context():
        db.create_all()
        rebuild_blockchain_from_db(Certificate.query.all())

    app.run(debug=True)
