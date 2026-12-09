import pytest
from datetime import datetime, timedelta
from app import app, db, Todo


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


def make_todo(title='Buy milk', deadline=None):
    with app.app_context():
        todo = Todo(title=title, deadline=deadline)
        db.session.add(todo)
        db.session.commit()
        return todo.id


def test_clone_form_renders(client):
    tid = make_todo()
    r = client.get(f'/clone/{tid}')
    assert r.status_code == 200
    assert b'Duplicate' in r.data


def test_clone_creates_copy(client):
    tid = make_todo()
    r = client.post(f'/clone/{tid}', data={'days_offset': '0'}, follow_redirects=True)
    assert r.status_code == 200
    with app.app_context():
        copies = Todo.query.filter(Todo.title.like('%(copy)%')).all()
        assert len(copies) == 1
        assert copies[0].title == 'Buy milk (copy)'


def test_clone_shifts_deadline(client):
    deadline = datetime(2026, 1, 15, 10, 0)
    tid = make_todo(deadline=deadline)
    client.post(f'/clone/{tid}', data={'days_offset': '7'}, follow_redirects=True)
    with app.app_context():
        copy = Todo.query.filter(Todo.title.like('%(copy)%')).first()
        assert copy is not None
        assert copy.deadline == deadline + timedelta(days=7)


def test_clone_no_deadline(client):
    tid = make_todo()
    r = client.post(f'/clone/{tid}', data={'days_offset': '5'}, follow_redirects=True)
    assert r.status_code == 200
    with app.app_context():
        copy = Todo.query.filter(Todo.title.like('%(copy)%')).first()
        assert copy.deadline is None


def test_clone_invalid_days_defaults_to_zero(client):
    deadline = datetime(2026, 3, 1, 9, 0)
    tid = make_todo(deadline=deadline)
    client.post(f'/clone/{tid}', data={'days_offset': 'abc'}, follow_redirects=True)
    with app.app_context():
        copy = Todo.query.filter(Todo.title.like('%(copy)%')).first()
        assert copy.deadline == deadline


def test_clone_nonexistent_todo(client):
    r = client.get('/clone/9999')
    assert r.status_code == 404


def test_clone_copies_assignee(client):
    with app.app_context():
        todo = Todo(title='Assigned task', assignee_email='alice@example.com')
        db.session.add(todo)
        db.session.commit()
        tid = todo.id
    client.post(f'/clone/{tid}', data={'days_offset': '0'}, follow_redirects=True)
    with app.app_context():
        copy = Todo.query.filter(Todo.title.like('%(copy)%')).first()
        assert copy.assignee_email == 'alice@example.com'


def test_copy_badge_shown_on_index(client):
    tid = make_todo()
    client.post(f'/clone/{tid}', data={'days_offset': '0'}, follow_redirects=True)
    r = client.get('/')
    assert r.status_code == 200
    assert b'copy' in r.data
