import os
from flask import Flask
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from prometheus_flask_exporter import PrometheusMetrics
from sqlalchemy import inspect, text

db = SQLAlchemy()
login_manager = LoginManager()
# Anyone who is not signed in is sent to the home page to pick Admin / Doctor / Patient.
login_manager.login_view = "main.index"
login_manager.login_message = "Please sign in to continue."

def _add_user_links_if_missing():
    """db.create_all() never alters existing tables. Databases created before the
    doctor/patient portals existed therefore lack doctor.user_id / patient.user_id;
    add them in place so no data has to be wiped."""
    inspector = inspect(db.engine)
    for table in ("doctor", "patient"):
        columns = {c["name"] for c in inspector.get_columns(table)}
        if "user_id" in columns:
            continue
        try:
            db.session.execute(text(f'ALTER TABLE {table} ADD COLUMN user_id INTEGER REFERENCES "user" (id)'))
            db.session.execute(text(f"CREATE UNIQUE INDEX IF NOT EXISTS ix_{table}_user_id ON {table} (user_id)"))
            db.session.commit()
        except Exception:  # another gunicorn worker may have added it first
            db.session.rollback()

def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.getenv("SECRET_KEY", "local-only-change-me"),
        SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL", "sqlite:///hospital.db"),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )
    if test_config:
        app.config.update(test_config)
    db.init_app(app)
    login_manager.init_app(app)
    PrometheusMetrics(app, path="/metrics")
    from app.models import User
    from app.routes import main, auth
    from app.doctor_routes import doctor_bp
    from app.patient_routes import patient_bp
    app.register_blueprint(main)
    app.register_blueprint(auth, url_prefix="/auth")
    app.register_blueprint(doctor_bp, url_prefix="/doctor")
    app.register_blueprint(patient_bp, url_prefix="/patient")
    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))
    with app.app_context():
        db.create_all()
        _add_user_links_if_missing()
    return app
