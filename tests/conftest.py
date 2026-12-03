import pytest
from app import create_app, db
from app.cli import register_cli

@pytest.fixture()
def client():
    app = create_app({"TESTING": True, "SECRET_KEY": "test-secret", "SQLALCHEMY_DATABASE_URI": "sqlite://"})
    register_cli(app)
    with app.test_client() as client:
        with app.app_context(): db.create_all()
        yield client
        with app.app_context(): db.drop_all()
