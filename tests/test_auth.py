from app.models import User
from tests.conftest import login, register


def test_register_success(client, app):
    response = register(client)
    assert response.status_code == 302  # redirected to login
    user = User.query.filter_by(username="alice").first()
    assert user is not None
    assert user.password_hash != "password123"  # stored hashed


def test_register_duplicate_email(client):
    register(client)
    response = register(client, username="alice2")
    assert response.status_code == 400
    assert b"already registered" in response.data


def test_register_password_mismatch(client):
    response = register(client, confirm="different123")
    assert response.status_code == 400
    assert b"do not match" in response.data


def test_login_with_email_and_username(client):
    register(client)
    assert login(client).status_code == 302
    client.post("/logout")
    assert login(client, identifier="alice").status_code == 302


def test_login_wrong_password(client):
    register(client)
    response = login(client, password="wrongpass")
    assert response.status_code == 401


def test_logout(client):
    register(client)
    login(client)
    assert client.get("/profile").status_code == 200
    client.post("/logout")
    assert client.get("/profile").status_code == 302


def test_protected_pages_redirect_to_login(client):
    for url in ("/post/new", "/my-posts", "/profile"):
        response = client.get(url)
        assert response.status_code == 302
        assert "/login" in response.headers["Location"]
