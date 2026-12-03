"""Role helpers shared by the admin, doctor and patient parts of the app."""
from functools import wraps
from flask import abort, url_for
from flask_login import login_required, current_user

STAFF_ROLES = ("admin", "receptionist")

# The three options shown on the home page. A portal only *selects which kind
# of account may sign in there*: the real role always comes from the database.
PORTALS = {
    "admin": {
        "label": "Admin / Staff",
        "roles": STAFF_ROLES,
        "blurb": "Manage patients, doctors and the appointment schedule.",
    },
    "doctor": {
        "label": "Doctor",
        "roles": ("doctor",),
        "blurb": "See your schedule, your patients and update appointments.",
    },
    "patient": {
        "label": "Patient",
        "roles": ("patient",),
        "blurb": "Book appointments and view your own visits and details.",
    },
}


def roles_required(*roles):
    def decorator(fn):
        @wraps(fn)
        @login_required
        def wrapped(*args, **kwargs):
            if current_user.role not in roles:
                abort(403)
            return fn(*args, **kwargs)
        return wrapped
    return decorator


def home_url_for(user):
    """Where a signed-in user belongs, or None for an unknown role."""
    if user.role in STAFF_ROLES:
        return url_for("main.dashboard")
    if user.role == "doctor":
        return url_for("doctor.dashboard")
    if user.role == "patient":
        return url_for("patient.dashboard")
    return None
