"""Doctor portal: a doctor only ever sees their own schedule and their own patients."""
from datetime import datetime, time, timedelta
from functools import wraps
from flask import Blueprint, render_template, redirect, url_for, request, flash, abort, g
from flask_login import login_required, current_user
from sqlalchemy import select, func
from app import db
from app.models import Patient, Appointment

doctor_bp = Blueprint("doctor", __name__)

STATUSES = ("Scheduled", "Completed", "Cancelled")


def doctor_required(fn):
    @wraps(fn)
    @login_required
    def wrapper(*args, **kwargs):
        if current_user.role != "doctor":
            abort(403)
        if current_user.doctor_profile is None:
            return render_template("unlinked.html", kind="doctor"), 403
        g.doctor = current_user.doctor_profile
        return fn(*args, **kwargs)
    return wrapper


@doctor_bp.get("/")
@doctor_required
def dashboard():
    now = datetime.now()
    day_start = datetime.combine(now.date(), time.min)
    day_end = day_start + timedelta(days=1)
    mine = Appointment.doctor_id == g.doctor.id
    today = db.session.scalars(select(Appointment).where(
        mine, Appointment.appointment_at >= day_start, Appointment.appointment_at < day_end
    ).order_by(Appointment.appointment_at)).all()
    upcoming = db.session.scalars(select(Appointment).where(
        mine, Appointment.status == "Scheduled", Appointment.appointment_at >= day_end
    ).order_by(Appointment.appointment_at).limit(5)).all()
    def count(*conditions):
        return db.session.scalar(select(func.count(Appointment.id)).where(mine, *conditions)) or 0
    stats = {
        "today": len(today),
        "upcoming": count(Appointment.status == "Scheduled", Appointment.appointment_at >= now),
        "completed": count(Appointment.status == "Completed"),
        "patients": db.session.scalar(select(func.count(func.distinct(Appointment.patient_id))).where(mine)) or 0,
    }
    return render_template("doctor/dashboard.html", doctor=g.doctor, today=today, upcoming=upcoming, stats=stats)


@doctor_bp.get("/appointments")
@doctor_required
def appointments():
    status = request.args.get("status", "")
    query = select(Appointment).where(Appointment.doctor_id == g.doctor.id)
    if status in STATUSES:
        query = query.where(Appointment.status == status)
    rows = db.session.scalars(query.order_by(Appointment.appointment_at.desc())).all()
    return render_template("doctor/appointments.html", appointments=rows, status=status, statuses=STATUSES)


@doctor_bp.post("/appointments/<int:appointment_id>/status")
@doctor_required
def appointment_status(appointment_id):
    row = db.session.get(Appointment, appointment_id)
    if row is None or row.doctor_id != g.doctor.id:  # not this doctor's appointment
        abort(404)
    status = request.form.get("status")
    if status not in STATUSES:
        abort(400)
    row.status = status
    db.session.commit()
    flash(f"Appointment marked {status}.", "success")
    return redirect(request.referrer or url_for("doctor.appointments"))


@doctor_bp.get("/patients")
@doctor_required
def patients():
    rows = db.session.execute(
        select(Patient, func.count(Appointment.id), func.max(Appointment.appointment_at))
        .join(Appointment, Appointment.patient_id == Patient.id)
        .where(Appointment.doctor_id == g.doctor.id)
        .group_by(Patient.id).order_by(Patient.full_name)
    ).all()
    return render_template("doctor/patients.html", rows=rows)


@doctor_bp.route("/profile", methods=["GET", "POST"])
@doctor_required
def profile():
    if request.method == "POST":
        g.doctor.phone = request.form.get("phone", "").strip()
        g.doctor.email = request.form.get("email", "").strip()
        db.session.commit()
        flash("Profile updated.", "success")
        return redirect(url_for("doctor.profile"))
    return render_template("doctor/profile.html", doctor=g.doctor)
