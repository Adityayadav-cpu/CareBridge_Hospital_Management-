from app import db
from app.models import User

PASSWORD = "secure-password-123"

def make_user(client, username, role, password=PASSWORD):
    with client.application.app_context():
        user = User(username=username, role=role)
        user.set_password(password)
        db.session.add(user); db.session.commit()
        return user.id

def sign_in(client, username, portal, password=PASSWORD):
    return client.post("/auth/login", data={"username": username, "password": password, "role": portal},
                       follow_redirects=True)

def login_register(client):
    """Sign in as a staff (receptionist) user."""
    make_user(client, "frontdesk", "receptionist")
    return sign_in(client, "frontdesk", "admin")
