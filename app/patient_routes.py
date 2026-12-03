"""Patient portal: a patient only ever sees and changes their own data."""
from datetime import datetime
from functools import wraps
from flask import Blueprint, render_template, redirect, url_for, request, flash, abort, g
from flask_login import login_required, current_user
from sqlalchemy import select, func
from app import db
from app.models import Doctor, Appointment

patient_bp = Blueprint("patient", __name__)


def patient_required(fn):
    @wraps(fn)
    @login_required
    def wrapper(*args, **kwargs):
        if current_user.role != "patient":
            abort(403)
        if current_user.patient_profile is None:
            return render_template("unlinked.html", kind="patient"), 403
        g.patient = current_user.patient_profile
        return fn(*args, **kwargs)
    return wrapper


@patient_bp.get("/")
@patient_required
def dashboard():
    now = datetime.now()
    mine = Appointment.patient_id == g.patient.id
    next_appt = db.session.scalar(select(Appointment).where(
        mine, Appointment.status == "Scheduled", Appointment.appointment_at >= now
    ).order_by(Appointment.appointment_at).limit(1))
    recent = db.session.scalars(select(Appointment).where(mine)
        .order_by(Appointment.appointment_at.desc()).limit(5)).all()
    def count(*conditions):
        return db.session.scalar(select(func.count(Appointment.id)).where(mine, *conditions)) or 0
    stats = {
        "upcoming": count(Appointment.status == "Scheduled", Appointment.appointment_at >= now),
        "completed": count(Appointment.status == "Completed"),
        "total": count(),
    }
    return render_template("patient/dashboard.html", patient=g.patient, next_appt=next_appt,
                           recent=recent, stats=stats)


@patient_bp.get("/appointments")
@patient_required
def appointments():
    rows = db.session.scalars(select(Appointment).where(Appointment.patient_id == g.patient.id)
        .order_by(Appointment.appointment_at.desc())).all()
    return render_template("patient/appointments.html", appointments=rows, now=datetime.now())


@patient_bp.post("/appointments/<int:appointment_id>/cancel")
@patient_required
def cancel(appointment_id):
    row = db.session.get(Appointment, appointment_id)
    if row is None or row.patient_id != g.patient.id:  # not this patient's appointment
        abort(404)
    if row.status != "Scheduled":
        flash("Only scheduled appointments can be cancelled.", "error")
    else:
        row.status = "Cancelled"
        db.session.commit()
        flash("Appointment cancelled.", "success")
    return redirect(url_for("patient.appointments"))


@patient_bp.route("/book", methods=["GET", "POST"])
@patient_required
def book():
    doctors = db.session.scalars(select(Doctor).order_by(Doctor.full_name)).all()
    if request.method == "POST":
        error = None
        doctor = None
        when = None
        reason = request.form.get("reason", "").strip()
        try:
            doctor = db.session.get(Doctor, int(request.form.get("doctor_id", "")))
        except ValueError:
            pass
        try:
            when = datetime.fromisoformat(request.form.get("appointment_at", ""))
        except ValueError:
            pass
        if doctor is None:
            error = "Please choose a doctor."
        elif when is None:
            error = "Please choose a valid date and time."
        elif when <= datetime.now():
            error = "Please choose a time in the future."
        elif not reason or len(reason) > 250:
            error = "Please enter a reason (up to 250 characters)."
        elif db.session.scalar(select(Appointment.id).where(
                Appointment.doctor_id == doctor.id, Appointment.appointment_at == when,
                Appointment.status == "Scheduled")):
            error = "That doctor is already booked at that time. Please pick another time."
        if error:
            flash(error, "error")
        else:
            db.session.add(Appointment(patient_id=g.patient.id, doctor_id=doctor.id,
                                       appointment_at=when, reason=reason))
            db.session.commit()
            flash("Appointment booked.", "success")
            return redirect(url_for("patient.appointments"))
    return render_template("patient/book.html", doctors=doctors,
                           min_time=datetime.now().strftime("%Y-%m-%dT%H:%M"))


@patient_bp.route("/profile", methods=["GET", "POST"])
@patient_required
def profile():
    if request.method == "POST":
        phone = request.form.get("phone", "").strip()
        if not phone:
            flash("Phone number is required.", "error")
        else:
            g.patient.phone = phone
            g.patient.email = request.form.get("email", "").strip() or None
            db.session.commit()
            flash("Details updated.", "success")
            return redirect(url_for("patient.profile"))
    return render_template("patient/profile.html", patient=g.patient)
