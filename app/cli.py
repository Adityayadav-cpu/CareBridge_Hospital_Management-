import os
from datetime import datetime, timedelta
import click
from sqlalchemy import select
from app import db
from app.models import User, Patient, Doctor, Appointment


def _ensure_user(username, role, password):
    """Create the login if missing; otherwise reset its role and password."""
    if not username or not password:
        raise click.ClickException("Demo usernames and passwords must not be empty.")
    user = db.session.scalar(select(User).where(User.username == username))
    if user is None:
        user = User(username=username)
        db.session.add(user)
    user.role = role
    user.set_password(password)
    return user


def register_cli(app):
    @app.cli.command("seed-demo")
    def seed_demo():
        # Convenient accounts for the academic demo. Override these values
        # through .env before any non-local use; never use these passwords in production.
        demo_admins = [
            (os.getenv("DEMO_ADMIN_1_USERNAME", "jaideep"),
             os.getenv("DEMO_ADMIN_1_PASSWORD", "2026")),
            (os.getenv("DEMO_ADMIN_2_USERNAME", "aditya"),
             os.getenv("DEMO_ADMIN_2_PASSWORD", "2026")),
        ]
        for username, password in demo_admins:
            _ensure_user(username, "admin", password)

        user_password = os.getenv("DEMO_USER_PASSWORD", "2026")

        # Sample doctors, each with a login for the Doctor portal
        sample_doctors = [
            ("Dr. Asha Mehta", "Cardiology", "0000000001", "drmehta"),
            ("Dr. Kabir Rao", "Orthopedics", "0000000002", "drrao"),
        ]
        doctors = []
        for full_name, specialization, phone, username in sample_doctors:
            doctor = db.session.scalar(select(Doctor).where(Doctor.full_name == full_name))
            if doctor is None:
                doctor = Doctor(full_name=full_name, specialization=specialization, phone=phone)
                db.session.add(doctor)
            doctor.user = _ensure_user(username, "doctor", user_password)
            doctors.append(doctor)

        # Sample patients, each with a login for the Patient portal
        sample_patients = [
            ("DEMO-2001", "Sample Patient Alpha", 34, "Female", "0000000101", "patient1"),
            ("DEMO-2002", "Sample Patient Beta", 57, "Male", "0000000102", "patient2"),
        ]
        patients = []
        for code, full_name, age, gender, phone, username in sample_patients:
            patient = db.session.scalar(select(Patient).where(Patient.patient_code == code))
            if patient is None:
                patient = Patient(patient_code=code, full_name=full_name, age=age,
                                  gender=gender, phone=phone)
                db.session.add(patient)
            patient.user = _ensure_user(username, "patient", user_password)
            patients.append(patient)
        db.session.flush()

        # A few appointments so every portal has something to show
        if not db.session.scalar(select(Appointment).limit(1)):
            today = datetime.now().replace(minute=0, second=0, microsecond=0)
            db.session.add_all([
                Appointment(patient_id=patients[0].id, doctor_id=doctors[0].id,
                            appointment_at=today.replace(hour=16), reason="Routine check-up"),
                Appointment(patient_id=patients[1].id, doctor_id=doctors[0].id,
                            appointment_at=(today + timedelta(days=1)).replace(hour=10),
                            reason="Follow-up visit"),
                Appointment(patient_id=patients[0].id, doctor_id=doctors[1].id,
                            appointment_at=(today - timedelta(days=3)).replace(hour=11),
                            reason="Knee pain", status="Completed"),
                Appointment(patient_id=patients[1].id, doctor_id=doctors[1].id,
                            appointment_at=(today + timedelta(days=2)).replace(hour=9),
                            reason="X-ray review"),
            ])
        db.session.commit()
        click.echo("Demo data ready.\n"
                   "  Admin:   jaideep / aditya\n"
                   "  Doctor:  drmehta / drrao\n"
                   "  Patient: patient1 / patient2\n"
                   "  (passwords come from .env; default 2026)")
