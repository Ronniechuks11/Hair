import pytest
from app import create_app
from config import TestingConfig
from app.extensions import db
from app.models import User

@pytest.fixture()
def app():
    application = create_app(TestingConfig)
    with application.app_context():
        yield application
        db.session.remove()
        db.drop_all()

@pytest.fixture()
def client(app):
    return app.test_client()

@pytest.fixture()
def customer(app):
    with app.app_context():
        user = User(full_name="Demo Customer", email="customer@example.test", role="customer")
        user.set_password("customer-pass-123")
        db.session.add(user)
        db.session.commit()
        return user.id

@pytest.fixture()
def admin(app):
    with app.app_context():
        user = User(full_name="Demo Admin", email="admin@example.test", role="admin")
        user.set_password("admin-pass-123")
        db.session.add(user)
        db.session.commit()
        return user.id
