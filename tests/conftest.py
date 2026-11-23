import pytest

from app import create_app, db


@pytest.fixture()
def app():
    app = create_app(testing=True)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def register(client, username="alice", email="alice@example.com", password="password123", confirm=None):
    return client.post("/register", data={
        "username": username, "email": email, "password": password,
        "confirm_password": confirm if confirm is not None else password,
    })


def login(client, identifier="alice@example.com", password="password123"):
    return client.post("/login", data={"identifier": identifier, "password": password})


def register_and_login(client, username="alice", email=None):
    email = email or f"{username}@example.com"
    register(client, username=username, email=email)
    login(client, identifier=email)


def create_post(client, title="My first post", content="This is the post content.", category="DevOps"):
    return client.post("/post/new", data={"title": title, "content": content, "category": category})
