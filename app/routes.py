import uuid
from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, request, flash, jsonify, abort
from flask_login import login_user, logout_user, login_required, current_user
from sqlalchemy import select, func, delete
from sqlalchemy.exc import IntegrityError
from app import db
from app.models import User, Patient, Doctor, Appointment
from app.security import roles_required, home_url_for, STAFF_ROLES, PORTALS

main = Blueprint("main", __name__)
auth = Blueprint("auth", __name__)

MIN_PASSWORD = 10


def _username_taken(username):
    return db.session.scalar(select(User).where(User.username == username)) is not None


def _check_new_login(username, password):
    """Return an error message for a new login, or None if it is acceptable."""
    if len(username) < 3:
        return "Username must be at least 3 characters."
    if len(password) < MIN_PASSWORD:
        return f"Password must be at least {MIN_PASSWORD} characters."
    if _username_taken(username):
        return "That username already exists."
    return None


@main.get("/healthz")
def health():
    return {"status": "ok"}

@main.get("/readyz")
def ready():
    try:
        db.session.execute(select(1))
        return {"status": "ready"}
    except Exception:
        return {"status": "not_ready"}, 503

@main.get("/")
def index():
    """Home page: pick Admin / Doctor / Patient. Signed-in users go straight to their own area."""
    if current_user.is_authenticated:
        target = home_url_for(current_user)
        if target:
            return redirect(target)
    return render_template("home.html", portals=PORTALS)

@main.get("/admin")
@roles_required(*STAFF_ROLES)
def dashboard():
    return render_template("dashboard.html",
        patient_count=db.session.scalar(select(func.count(Patient.id))) or 0,
        doctor_count=db.session.scalar(select(func.count(Doctor.id))) or 0,
        appointment_count=db.session.scalar(select(func.count(Appointment.id))) or 0)

@main.get("/patients")
@roles_required(*STAFF_ROLES)
def patients():
    rows = db.session.scalars(select(Patient).order_by(Patient.id.desc())).all()
    return render_template("patients.html", patients=rows)

@main.route("/patients/new", methods=["GET", "POST"])
@roles_required(*STAFF_ROLES)
def patient_new():
    if request.method == "POST":
        try:
            age = int(request.form["age"])
            if age < 0 or age > 120:
                raise ValueError("Age must be between 0 and 120.")
            row = Patient(patient_code=request.form["patient_code"].strip(),
                full_name=request.form["full_name"].strip(), age=age,
                gender=request.form["gender"], phone=request.form["phone"].strip(),
                email=request.form.get("email", "").strip() or None)
            db.session.add(row); db.session.commit()
            flash("Patient created.", "success")
            return redirect(url_for("main.patients"))
        except Exception as exc:
            db.session.rollback(); flash(f"Unable to save patient: {exc}", "error")
    return render_template("patient_form.html", patient=None)

@main.route("/patients/<int:patient_id>/edit", methods=["GET", "POST"])
@roles_required(*STAFF_ROLES)
def patient_edit(patient_id):
    row = db.get_or_404(Patient, patient_id)
    if request.method == "POST":
        row.full_name = request.form["full_name"].strip()
        row.age = int(request.form["age"])
        row.gender = request.form["gender"]
        row.phone = request.form["phone"].strip()
        row.email = request.form.get("email", "").strip() or None
        db.session.commit(); flash("Patient updated.", "success")
        return redirect(url_for("main.patients"))
    return render_template("patient_form.html", patient=row)

@main.post("/patients/<int:patient_id>/delete")
@roles_required("admin")
def patient_delete(patient_id):
    row = db.get_or_404(Patient, patient_id)
    login = row.user
    db.session.execute(delete(Appointment).where(Appointment.patient_id == row.id))
    db.session.delete(row)
    if login:  # remove the patient's login too, so no orphaned account is left behind
        db.session.delete(login)
    db.session.commit()
    flash("Patient deleted.", "success")
    return redirect(url_for("main.patients"))

@main.post("/patients/<int:patient_id>/login")
@roles_required("admin")
def patient_create_login(patient_id):
    row = db.get_or_404(Patient, patient_id)
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    error = "This patient already has a login." if row.user_id else _check_new_login(username, password)
    if error:
        flash(error, "error")
    else:
        user = User(username=username, role="patient")
        user.set_password(password)
        row.user = user
        db.session.add(user); db.session.commit()
        flash(f"Login '{username}' created for {row.full_name}.", "success")
    return redirect(url_for("main.patients"))

@main.get("/doctors")
@roles_required(*STAFF_ROLES)
def doctors():
    rows = db.session.scalars(select(Doctor).order_by(Doctor.full_name)).all()
    return render_template("doctors.html", doctors=rows)

@main.route("/doctors/new", methods=["GET", "POST"])
@roles_required(*STAFF_ROLES)
def doctor_new():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        # A login is optional: fill in both fields to let the doctor sign in to the Doctor portal.
        if username or password:
            if current_user.role != "admin":
                abort(403)
            error = _check_new_login(username, password)
            if error:
                flash(error, "error")
                return render_template("doctor_form.html")
        row = Doctor(full_name=request.form["full_name"].strip(),
            specialization=request.form["specialization"].strip(),
            phone=request.form.get("phone", "").strip(), email=request.form.get("email", "").strip())
        if username:
            user = User(username=username, role="doctor")
            user.set_password(password)
            row.user = user
            db.session.add(user)
        db.session.add(row); db.session.commit()
        flash("Doctor added." + (f" Login '{username}' created." if username else ""), "success")
        return redirect(url_for("main.doctors"))
    return render_template("doctor_form.html")

@main.post("/doctors/<int:doctor_id>/login")
@roles_required("admin")
def doctor_create_login(doctor_id):
    row = db.get_or_404(Doctor, doctor_id)
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    error = "This doctor already has a login." if row.user_id else _check_new_login(username, password)
    if error:
        flash(error, "error")
    else:
        user = User(username=username, role="doctor")
        user.set_password(password)
        row.user = user
        db.session.add(user); db.session.commit()
        flash(f"Login '{username}' created for {row.full_name}.", "success")
    return redirect(url_for("main.doctors"))

@main.get("/appointments")
@roles_required(*STAFF_ROLES)
def appointments():
    rows = db.session.scalars(select(Appointment).order_by(Appointment.appointment_at.desc())).all()
    patients = db.session.scalars(select(Patient)).all()
    doctors = db.session.scalars(select(Doctor)).all()
    return render_template("appointments.html", appointments=rows, patients=patients, doctors=doctors)

@main.post("/appointments")
@roles_required(*STAFF_ROLES)
def appointment_new():
    try:
        row = Appointment(patient_id=int(request.form["patient_id"]),
            doctor_id=int(request.form["doctor_id"]),
            appointment_at=datetime.fromisoformat(request.form["appointment_at"]),
            reason=request.form["reason"].strip())
        db.session.add(row); db.session.commit()
        flash("Appointment scheduled.", "success")
    except Exception as exc:
        db.session.rollback(); flash(f"Unable to schedule: {exc}", "error")
    return redirect(url_for("main.appointments"))

@main.post("/appointments/<int:appointment_id>/status")
@roles_required(*STAFF_ROLES)
def appointment_status(appointment_id):
    row = db.get_or_404(Appointment, appointment_id)
    status = request.form.get("status")
    if status not in {"Scheduled", "Completed", "Cancelled"}:
        abort(400)
    row.status = status; db.session.commit()
    return redirect(url_for("main.appointments"))

@main.get("/api/patients")
@roles_required(*STAFF_ROLES)
def api_patients():
    rows = db.session.scalars(select(Patient)).all()
    return jsonify([{"id":p.id,"patient_code":p.patient_code,"full_name":p.full_name,
        "age":p.age,"gender":p.gender,"phone":p.phone,"email":p.email} for p in rows])

@main.get("/api/doctors")
@login_required
def api_doctors():
    rows = db.session.scalars(select(Doctor)).all()
    return jsonify([{"id":d.id,"full_name":d.full_name,"specialization":d.specialization} for d in rows])

# --------------------------------------------------------------------------- auth

@auth.route("/register", methods=["GET", "POST"])
def register():
    """Self-registration is for PATIENTS only. Doctor and admin accounts are
    created by an administrator, so nobody can sign themselves up with staff access."""
    if current_user.is_authenticated:
        return redirect(home_url_for(current_user) or url_for("main.index"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        full_name = request.form.get("full_name", "").strip()
        phone = request.form.get("phone", "").strip()
        gender = request.form.get("gender", "")
        email = request.form.get("email", "").strip() or None
        error = _check_new_login(username, password)
        try:
            age = int(request.form.get("age", ""))
            if not 0 <= age <= 120:
                raise ValueError
        except ValueError:
            age = None
            error = error or "Age must be a number between 0 and 120."
        if not error and (not full_name or not phone):
            error = "Full name and phone are required."
        if not error and gender not in {"Female", "Male", "Other"}:
            error = "Please choose a gender."
        if error:
            flash(error, "error")
        else:
            user = User(username=username, role="patient")
            user.set_password(password)
            patient = Patient(patient_code=f"PT-{uuid.uuid4().hex[:8].upper()}",
                full_name=full_name, age=age, gender=gender, phone=phone, email=email, user=user)
            try:
                db.session.add_all([user, patient]); db.session.commit()
            except IntegrityError:
                db.session.rollback()
                flash("Could not create the account. Please try again.", "error")
            else:
                login_user(user)
                flash("Welcome to CareBridge! Your patient account is ready.", "success")
                return redirect(url_for("patient.dashboard"))
    return render_template("register.html")

@auth.route("/login", methods=["GET", "POST"])
def login():
    portal_key = request.values.get("role", "")
    portal = PORTALS.get(portal_key)
    if portal is None:  # no portal chosen -> go and choose one
        return redirect(url_for("main.index"))
    if current_user.is_authenticated:
        return redirect(home_url_for(current_user) or url_for("main.index"))
    if request.method == "POST":
        user = db.session.scalar(select(User).where(User.username == request.form.get("username", "").strip()))
        if not user or not user.check_password(request.form.get("password", "")):
            flash("Invalid username or password.", "error")
        elif user.role not in portal["roles"]:
            flash(f"This account is not a {portal['label']} account. "
                  "Go back and choose the option that matches your account.", "error")
        else:
            login_user(user)
            return redirect(home_url_for(user) or url_for("main.index"))
    return render_template("auth.html", portal=portal, portal_key=portal_key)

@auth.get("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("main.index"))
