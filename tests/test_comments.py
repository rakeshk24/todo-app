import pytest
from app import app, db, Todo, Comment


@pytest.fixture
def client():
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    app.config['ALLOW_INSECURE_HTTP'] = True
    with app.app_context():
        db.create_all()
        yield app.test_client()
        db.session.remove()
        db.drop_all()


def make_todo(app):
    with app.app_context():
        todo = Todo(title='Test todo')
        db.session.add(todo)
        db.session.commit()
        return todo.id


def test_list_comments_empty(client):
    todo_id = make_todo(app)
    r = client.get(f'/todo/{todo_id}/comments')
    assert r.status_code == 200
    assert b'No comments yet' in r.data


def test_add_comment(client):
    todo_id = make_todo(app)
    r = client.post(f'/todo/{todo_id}/comment', data={'body': 'Hello', 'author': 'alice'},
                    follow_redirects=True)
    assert r.status_code == 200
    assert b'Hello' in r.data


def test_add_empty_comment_flashes(client):
    todo_id = make_todo(app)
    r = client.post(f'/todo/{todo_id}/comment', data={'body': '', 'author': ''},
                    follow_redirects=True)
    assert r.status_code == 200
    assert b'Comment cannot be empty' in r.data


def test_delete_comment(client):
    todo_id = make_todo(app)
    with app.app_context():
        c = Comment(todo_id=todo_id, body='to delete', author='bob')
        db.session.add(c)
        db.session.commit()
        cid = c.id
    r = client.get(f'/todo/{todo_id}/comment/{cid}/delete', follow_redirects=True)
    assert r.status_code == 200


def test_api_list_comments(client):
    todo_id = make_todo(app)
    r = client.get(f'/api/todos/{todo_id}/comments')
    assert r.status_code == 200
    assert r.json == []


def test_api_add_comment(client):
    todo_id = make_todo(app)
    r = client.post(f'/api/todos/{todo_id}/comments',
                    json={'body': 'API comment', 'author': 'api'})
    assert r.status_code == 201
    assert r.json['body'] == 'API comment'


def test_api_add_comment_no_body(client):
    todo_id = make_todo(app)
    r = client.post(f'/api/todos/{todo_id}/comments', json={})
    assert r.status_code == 400


def test_comment_on_nonexistent_todo(client):
    r = client.get('/todo/9999/comments')
    assert r.status_code == 404
