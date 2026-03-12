from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'user'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50))
    password = db.Column(db.String(50))
    email = db.Column(db.String(120))
    role = db.Column(db.String(20))

    certificates = db.relationship('Certificate', backref='student', lazy=True)


class Certificate(db.Model):
    __tablename__ = 'certificate'

    id = db.Column(db.Integer, primary_key=True)

    student_id = db.Column(db.Integer, db.ForeignKey('user.id'))

    student_name = db.Column(db.String(100))
    course = db.Column(db.String(100))
    certificate_hash = db.Column(db.String(256))
    issued_by = db.Column(db.String(100))
