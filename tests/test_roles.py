"""Tests for the Admin / Doctor / Patient portals and the access rules between them."""
from datetime import datetime, timedelta
from sqlalchemy import select, inspect, text
from app import create_app, db
from app.models import User, Doctor, Patient, Appointment
from helpers import make_user, sign_in, login_register, PASSWORD

FUTURE = (datetime.now() + timedelta(days=3)).replace(second=0, microsecond=0)

def add_doctor(client, name="Dr Demo", username=None):
    with client.application.app_context():
        doctor = Doctor(full_name=name, specialization="Cardiology")
        if username:
            user = User(username=username, role="doctor"); user.set_password(PASSWORD)
            doctor.user = user
        db.session.add(doctor); db.session.commit()
        return doctor.id

def add_patient(client, name="Pat One", username=None, code=None):
    with client.application.app_context():
        patient = Patient(patient_code=code or f"T-{name[:3]}{name[-1]}", full_name=name, age=30,
                          gender="Female", phone="0000000000")
        if username:
            user = User(username=username, role="patient"); user.set_password(PASSWORD)
            patient.user = user
        db.session.add(patient); db.session.commit()
        return patient.id

def add_appointment(client, patient_id, doctor_id, reason, when=FUTURE, status="Scheduled"):
    with client.application.app_context():
        row = Appointment(patient_id=patient_id, doctor_id=doctor_id, appointment_at=when,
                          reason=reason, status=status)
        db.session.add(row); db.session.commit()
        return row.id

# ---------------------------------------------------------------- home page & sign-in

def test_home_page_offers_three_options(client):
    html = client.get("/").data
    for label in (b"Admin / Staff", b"Doctor", b"Patient"):
        assert label in html
    assert b"/auth/login?role=doctor" in html

def test_login_without_choosing_a_portal_goes_home(client):
    response = client.get("/auth/login")
    assert response.status_code == 302 and response.headers["Location"].endswith("/")

def test_protected_pages_send_visitors_to_home(client):
    response = client.get("/patients")
    assert response.status_code == 302 and response.headers["Location"].split("?")[0].endswith("/")

def test_each_role_lands_on_its_own_dashboard(client):
    make_user(client, "boss", "admin")
    add_doctor(client, username="doc1"); add_patient(client, username="pat1")
    assert b"Care, coordinated" in sign_in(client, "boss", "admin").data
    client.get("/auth/logout")
    assert b"DOCTOR PORTAL" in sign_in(client, "doc1", "doctor").data
    client.get("/auth/logout")
    assert b"PATIENT PORTAL" in sign_in(client, "pat1", "patient").data

def test_account_cannot_sign_in_through_the_wrong_portal(client):
    add_patient(client, username="pat1")
    response = sign_in(client, "pat1", "doctor")
    assert b"not a Doctor account" in response.data
    assert client.get("/patient/").status_code == 302  # still signed out

def test_wrong_password_rejected(client):
    make_user(client, "boss", "admin")
    assert b"Invalid username or password" in sign_in(client, "boss", "admin", password="nope-nope").data

# ---------------------------------------------------------------- registration

def test_patient_self_registration_creates_linked_patient(client):
    response = client.post("/auth/register", data={"username": "newpat", "password": PASSWORD,
        "full_name": "New Patient", "age": "41", "gender": "Male", "phone": "123"}, follow_redirects=True)
    assert b"PATIENT PORTAL" in response.data and b"New Patient" in response.data
    with client.application.app_context():
        user = db.session.scalar(select(User).where(User.username == "newpat"))
        assert user.role == "patient" and user.patient_profile.full_name == "New Patient"

def test_registration_cannot_create_staff_accounts(client):
    client.post("/auth/register", data={"username": "sneaky", "password": PASSWORD, "role": "admin",
        "full_name": "S", "age": "20", "gender": "Male", "phone": "1"})
    with client.application.app_context():
        assert db.session.scalar(select(User).where(User.username == "sneaky")).role == "patient"

def test_registration_validation(client):
    response = client.post("/auth/register", data={"username": "ab", "password": "short",
        "full_name": "X", "age": "20", "gender": "Male", "phone": "1"})
    assert b"at least 3 characters" in response.data
    response = client.post("/auth/register", data={"username": "okname", "password": PASSWORD,
        "full_name": "X", "age": "500", "gender": "Male", "phone": "1"})
    assert b"Age must be" in response.data

# ---------------------------------------------------------------- access control

def test_patient_cannot_reach_staff_or_doctor_areas(client):
    add_patient(client, username="pat1")
    sign_in(client, "pat1", "patient")
    for url in ("/admin", "/patients", "/doctors", "/appointments", "/api/patients",
                "/patients/new", "/doctor/", "/doctor/patients"):
        assert client.get(url).status_code == 403, url
    assert client.post("/appointments", data={}).status_code == 403

def test_doctor_cannot_reach_admin_or_patient_areas(client):
    add_doctor(client, username="doc1")
    sign_in(client, "doc1", "doctor")
    for url in ("/admin", "/patients", "/doctors", "/appointments", "/api/patients", "/patient/"):
        assert client.get(url).status_code == 403, url

def test_staff_cannot_reach_doctor_or_patient_portals(client):
    login_register(client)
    assert client.get("/doctor/").status_code == 403
    assert client.get("/patient/").status_code == 403

def test_admin_pages_still_work_for_staff(client):
    login_register(client)
    for url in ("/admin", "/patients", "/doctors", "/appointments", "/api/patients", "/api/doctors"):
        assert client.get(url).status_code == 200, url

def test_portal_account_without_record_gets_friendly_page(client):
    make_user(client, "orphan", "doctor")
    sign_in(client, "orphan", "doctor")
    response = client.get("/doctor/")
    assert response.status_code == 403 and b"not linked" in response.data

# ---------------------------------------------------------------- patient portal

def test_patient_sees_only_their_own_appointments(client):
    d = add_doctor(client)
    a = add_patient(client, "Alice A", username="alice"); b = add_patient(client, "Bobby B", username="bobby")
    add_appointment(client, a, d, "alice-reason"); add_appointment(client, b, d, "bobby-reason")
    sign_in(client, "alice", "patient")
    page = client.get("/patient/appointments").data
    assert b"alice-reason" in page and b"bobby-reason" not in page
    assert b"bobby-reason" not in client.get("/patient/").data

def test_patient_can_book_an_appointment(client):
    d = add_doctor(client); add_patient(client, username="pat1"); sign_in(client, "pat1", "patient")
    response = client.post("/patient/book", data={"doctor_id": d,
        "appointment_at": FUTURE.strftime("%Y-%m-%dT%H:%M"), "reason": "Headache"}, follow_redirects=True)
    assert b"Appointment booked" in response.data and b"Headache" in response.data

def test_booking_rejects_past_times_and_double_booking(client):
    d = add_doctor(client); add_patient(client, username="pat1"); sign_in(client, "pat1", "patient")
    past = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
    assert b"in the future" in client.post("/patient/book", data={"doctor_id": d,
        "appointment_at": past, "reason": "Old"}).data
    slot = FUTURE.strftime("%Y-%m-%dT%H:%M")
    client.post("/patient/book", data={"doctor_id": d, "appointment_at": slot, "reason": "First"})
    assert b"already booked" in client.post("/patient/book", data={"doctor_id": d,
        "appointment_at": slot, "reason": "Second"}).data
    assert b"choose a doctor" in client.post("/patient/book", data={"doctor_id": "999",
        "appointment_at": slot, "reason": "X"}).data

def test_patient_can_cancel_own_but_not_others(client):
    d = add_doctor(client)
    a = add_patient(client, "Alice A", username="alice"); b = add_patient(client, "Bobby B", username="bobby")
    mine = add_appointment(client, a, d, "mine"); theirs = add_appointment(client, b, d, "theirs")
    sign_in(client, "alice", "patient")
    assert client.post(f"/patient/appointments/{theirs}/cancel").status_code == 404
    assert b"Appointment cancelled" in client.post(f"/patient/appointments/{mine}/cancel", follow_redirects=True).data
    with client.application.app_context():
        assert db.session.get(Appointment, theirs).status == "Scheduled"
        assert db.session.get(Appointment, mine).status == "Cancelled"

def test_patient_can_update_contact_details_only(client):
    pid = add_patient(client, username="pat1"); sign_in(client, "pat1", "patient")
    client.post("/patient/profile", data={"phone": "555", "email": "a@b.co", "full_name": "Hacked", "age": "99"})
    with client.application.app_context():
        p = db.session.get(Patient, pid)
        assert p.phone == "555" and p.email == "a@b.co" and p.full_name == "Pat One" and p.age == 30

# ---------------------------------------------------------------- doctor portal

def test_doctor_sees_only_own_appointments_and_patients(client):
    d1 = add_doctor(client, "Dr One", username="doc1"); d2 = add_doctor(client, "Dr Two")
    p1 = add_patient(client, "Alice A"); p2 = add_patient(client, "Bobby B")
    add_appointment(client, p1, d1, "for-doc1"); add_appointment(client, p2, d2, "for-doc2")
    sign_in(client, "doc1", "doctor")
    page = client.get("/doctor/appointments").data
    assert b"for-doc1" in page and b"for-doc2" not in page
    people = client.get("/doctor/patients").data
    assert b"Alice A" in people and b"Bobby B" not in people

def test_doctor_updates_own_appointment_but_not_others(client):
    d1 = add_doctor(client, "Dr One", username="doc1"); d2 = add_doctor(client, "Dr Two")
    p = add_patient(client)
    mine = add_appointment(client, p, d1, "mine"); theirs = add_appointment(client, p, d2, "theirs")
    sign_in(client, "doc1", "doctor")
    assert client.post(f"/doctor/appointments/{theirs}/status", data={"status": "Completed"}).status_code == 404
    assert client.post(f"/doctor/appointments/{mine}/status", data={"status": "Bogus"}).status_code == 400
    client.post(f"/doctor/appointments/{mine}/status", data={"status": "Completed"})
    with client.application.app_context():
        assert db.session.get(Appointment, mine).status == "Completed"
        assert db.session.get(Appointment, theirs).status == "Scheduled"

def test_doctor_dashboard_shows_todays_appointments(client):
    d = add_doctor(client, username="doc1"); p = add_patient(client, "Alice A")
    add_appointment(client, p, d, "today-visit", when=datetime.now().replace(second=0, microsecond=0))
    sign_in(client, "doc1", "doctor")
    page = client.get("/doctor/").data
    assert b"today-visit" in page and b"1 appointment today" in page

def test_doctor_appointment_filter(client):
    d = add_doctor(client, username="doc1"); p = add_patient(client)
    add_appointment(client, p, d, "open-one"); add_appointment(client, p, d, "done-one", status="Completed",
        when=FUTURE + timedelta(hours=1))
    sign_in(client, "doc1", "doctor")
    page = client.get("/doctor/appointments?status=Completed").data
    assert b"done-one" in page and b"open-one" not in page

# ---------------------------------------------------------------- admin creates logins

def test_admin_creates_doctor_with_login(client):
    make_user(client, "boss", "admin"); sign_in(client, "boss", "admin")
    response = client.post("/doctors/new", data={"full_name": "Dr New", "specialization": "ENT",
        "username": "drnew", "password": PASSWORD}, follow_redirects=True)
    assert b"Doctor added" in response.data and b"drnew" in response.data
    client.get("/auth/logout")
    assert b"DOCTOR PORTAL" in sign_in(client, "drnew", "doctor").data

def test_admin_can_add_login_to_existing_doctor_and_patient(client):
    make_user(client, "boss", "admin"); sign_in(client, "boss", "admin")
    d = add_doctor(client); p = add_patient(client)
    assert b"created for" in client.post(f"/doctors/{d}/login", data={"username": "drx", "password": PASSWORD}, follow_redirects=True).data
    assert b"created for" in client.post(f"/patients/{p}/login", data={"username": "pax", "password": PASSWORD}, follow_redirects=True).data
    assert b"already has a login" in client.post(f"/doctors/{d}/login", data={"username": "dry", "password": PASSWORD}, follow_redirects=True).data
    p2 = add_patient(client, "Second Pat", code="T-SECOND")
    assert b"already exists" in client.post(f"/patients/{p2}/login", data={"username": "drx", "password": PASSWORD}, follow_redirects=True).data

def test_receptionist_cannot_create_logins(client):
    login_register(client)
    d = add_doctor(client)
    assert client.post(f"/doctors/{d}/login", data={"username": "drx", "password": PASSWORD}).status_code == 403
    assert client.post("/doctors/new", data={"full_name": "Dr N", "specialization": "ENT",
        "username": "drn", "password": PASSWORD}).status_code == 403

def test_deleting_patient_removes_their_login_and_appointments(client):
    make_user(client, "boss", "admin"); d = add_doctor(client); p = add_patient(client, username="pat1")
    add_appointment(client, p, d, "x")
    sign_in(client, "boss", "admin")
    client.post(f"/patients/{p}/delete")
    with client.application.app_context():
        assert db.session.scalar(select(User).where(User.username == "pat1")) is None
        assert db.session.scalar(select(Appointment)) is None

# ---------------------------------------------------------------- seed + migration

def test_seed_demo_creates_logins_for_every_portal(client):
    runner = client.application.test_cli_runner()
    assert runner.invoke(args=["seed-demo"]).exit_code == 0
    assert runner.invoke(args=["seed-demo"]).exit_code == 0  # safe to run twice
    for username, portal, marker in (("aditya", "admin", b"Care, coordinated"),
                                     ("drmehta", "doctor", b"DOCTOR PORTAL"),
                                     ("patient1", "patient", b"PATIENT PORTAL")):
        client.get("/auth/logout")
        assert marker in sign_in(client, username, portal, password="2026").data
    with client.application.app_context():
        assert len(db.session.scalars(select(Appointment)).all()) == 4

def test_old_database_without_user_links_is_upgraded(tmp_path):
    uri = f"sqlite:///{tmp_path / 'old.db'}"
    probe = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": uri})
    with probe.app_context():  # recreate the OLD schema: no user_id columns
        db.session.execute(text("DROP TABLE appointment")); db.session.execute(text("DROP TABLE doctor"))
        db.session.execute(text("DROP TABLE patient"))
        db.session.execute(text("CREATE TABLE doctor (id INTEGER PRIMARY KEY, full_name VARCHAR(120) NOT NULL, "
                                "specialization VARCHAR(100) NOT NULL, phone VARCHAR(30), email VARCHAR(120))"))
        db.session.execute(text("INSERT INTO doctor (full_name, specialization) VALUES ('Dr Old', 'GP')"))
        db.session.execute(text("CREATE TABLE patient (id INTEGER PRIMARY KEY, patient_code VARCHAR(24) NOT NULL, "
                                "full_name VARCHAR(120) NOT NULL, age INTEGER NOT NULL, gender VARCHAR(30) NOT NULL, "
                                "phone VARCHAR(30) NOT NULL, email VARCHAR(120), created_at DATETIME)"))
        db.session.commit()
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": uri})  # should add the columns
    with app.app_context():
        for table in ("doctor", "patient"):
            assert "user_id" in {c["name"] for c in inspect(db.engine).get_columns(table)}
        assert db.session.scalar(select(Doctor)).full_name == "Dr Old"
