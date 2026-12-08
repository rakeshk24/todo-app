import pytest
from app import app, db, Todo, TimeLog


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


def test_list_time_logs_empty(client):
    todo_id = make_todo(app)
    r = client.get(f'/todo/{todo_id}/time')
    assert r.status_code == 200
    assert b'No time logged' in r.data


def test_add_time_log(client):
    todo_id = make_todo(app)
    r = client.post(f'/todo/{todo_id}/time',
                    data={'minutes': '30', 'note': 'morning work', 'logged_by': 'alice'},
                    follow_redirects=True)
    assert r.status_code == 200
    assert b'30' in r.data


def test_add_invalid_minutes(client):
    todo_id = make_todo(app)
    r = client.post(f'/todo/{todo_id}/time',
                    data={'minutes': 'abc', 'note': ''},
                    follow_redirects=True)
    assert r.status_code == 200
    assert b'valid number' in r.data


def test_total_minutes_shown(client):
    todo_id = make_todo(app)
    with app.app_context():
        db.session.add(TimeLog(todo_id=todo_id, minutes=45, note='a'))
        db.session.add(TimeLog(todo_id=todo_id, minutes=15, note='b'))
        db.session.commit()
    r = client.get(f'/todo/{todo_id}/time')
    assert r.status_code == 200
    assert b'60' in r.data


def test_delete_time_log(client):
    todo_id = make_todo(app)
    with app.app_context():
        log = TimeLog(todo_id=todo_id, minutes=10, note='x')
        db.session.add(log)
        db.session.commit()
        lid = log.id
    r = client.get(f'/todo/{todo_id}/time/{lid}/delete', follow_redirects=True)
    assert r.status_code == 200


def test_api_list_time_logs(client):
    todo_id = make_todo(app)
    r = client.get(f'/api/todos/{todo_id}/time')
    assert r.status_code == 200
    data = r.json
    assert data['total_minutes'] == 0
    assert data['logs'] == []


def test_api_add_time_log(client):
    todo_id = make_todo(app)
    r = client.post(f'/api/todos/{todo_id}/time',
                    json={'minutes': 25, 'note': 'API session', 'logged_by': 'bot'})
    assert r.status_code == 201
    assert r.json['minutes'] == 25


def test_api_add_time_log_missing_minutes(client):
    todo_id = make_todo(app)
    r = client.post(f'/api/todos/{todo_id}/time', json={'note': 'oops'})
    assert r.status_code == 400


def test_time_log_on_missing_todo(client):
    r = client.get('/todo/9999/time')
    assert r.status_code == 404
