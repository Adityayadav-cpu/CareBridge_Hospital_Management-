from datetime import datetime, timezone
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    # admin | receptionist | doctor | patient
    role = db.Column(db.String(20), nullable=False, default="receptionist")
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Patient(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    # Login account for this patient (None for patients registered by staff without a login)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), unique=True)
    patient_code = db.Column(db.String(24), unique=True, nullable=False)
    full_name = db.Column(db.String(120), nullable=False)
    age = db.Column(db.Integer, nullable=False)
    gender = db.Column(db.String(30), nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    email = db.Column(db.String(120))
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    user = db.relationship("User", backref=db.backref("patient_profile", uselist=False))

class Doctor(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    # Login account for this doctor (None until an admin creates one)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), unique=True)
    full_name = db.Column(db.String(120), nullable=False)
    specialization = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(30))
    email = db.Column(db.String(120))
    user = db.relationship("User", backref=db.backref("doctor_profile", uselist=False))

class Appointment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patient.id"), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctor.id"), nullable=False)
    appointment_at = db.Column(db.DateTime, nullable=False)
    reason = db.Column(db.String(250), nullable=False)
    status = db.Column(db.String(20), default="Scheduled", nullable=False)
    patient = db.relationship("Patient")
    doctor = db.relationship("Doctor")
