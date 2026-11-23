from app.models import Comment, Post
from tests.conftest import create_post, register_and_login


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


def test_create_and_read_post(client):
    register_and_login(client)
    response = create_post(client)
    assert response.status_code == 302
    post = Post.query.first()
    assert post.title == "My first post"

    assert b"My first post" in client.get("/").data
    detail = client.get(f"/post/{post.id}")
    assert detail.status_code == 200
    assert b"This is the post content." in detail.data


def test_create_post_validation(client):
    register_and_login(client)
    response = create_post(client, title="x", content="short")
    assert response.status_code == 400
    assert Post.query.count() == 0


def test_update_post(client):
    register_and_login(client)
    create_post(client)
    post = Post.query.first()
    response = client.post(f"/post/{post.id}/edit", data={
        "title": "Updated title", "content": "Updated content here.", "category": "Cloud"})
    assert response.status_code == 302
    assert Post.query.first().title == "Updated title"


def test_delete_post(client):
    register_and_login(client)
    create_post(client)
    post = Post.query.first()
    assert client.post(f"/post/{post.id}/delete").status_code == 302
    assert Post.query.count() == 0


def test_cannot_edit_or_delete_other_users_post(client):
    register_and_login(client, "alice")
    create_post(client)
    post_id = Post.query.first().id
    client.post("/logout")

    register_and_login(client, "bob")
    assert client.get(f"/post/{post_id}/edit").status_code == 403
    assert client.post(f"/post/{post_id}/delete").status_code == 403
    assert Post.query.count() == 1


def test_search_posts(client):
    register_and_login(client)
    create_post(client, title="Docker basics", content="Containers explained simply.")
    create_post(client, title="Learning Flask", content="Routes and templates explained.")
    response = client.get("/?q=docker")
    assert b"Docker basics" in response.data
    assert b"Learning Flask" not in response.data


def test_add_and_delete_comment(client):
    register_and_login(client)
    create_post(client)
    post = Post.query.first()

    client.post(f"/post/{post.id}/comment", data={"content": "Nice post!"})
    comment = Comment.query.first()
    assert comment.content == "Nice post!"
    assert b"Nice post!" in client.get(f"/post/{post.id}").data

    client.post(f"/comment/{comment.id}/delete")
    assert Comment.query.count() == 0


def test_cannot_delete_other_users_comment(client):
    register_and_login(client, "alice")
    create_post(client)
    post = Post.query.first()
    client.post(f"/post/{post.id}/comment", data={"content": "Alice says hi"})
    comment_id = Comment.query.first().id
    client.post("/logout")

    register_and_login(client, "bob")
    assert client.post(f"/comment/{comment_id}/delete").status_code == 403
    assert Comment.query.count() == 1


def test_anonymous_cannot_comment(client):
    register_and_login(client)
    create_post(client)
    post_id = Post.query.first().id
    client.post("/logout")
    response = client.post(f"/post/{post_id}/comment", data={"content": "spam"})
    assert response.status_code == 302
    assert Comment.query.count() == 0
