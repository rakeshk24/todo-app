import importlib.util
import os
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timedelta

import pytest


APP_PATH = Path(__file__).resolve().parents[1] / 'app.py'


@pytest.fixture(scope='module')
def todo_app():
    spec = importlib.util.spec_from_file_location('todo_clone_test_app', APP_PATH)
    module = importlib.util.module_from_spec(spec)
    with pytest.MonkeyPatch.context() as patch:
        patch.setitem(sys.modules, spec.name, module)
        with pytest.MonkeyPatch.context() as env:
            env.setenv('DATABASE_URL', 'sqlite:///:memory:')
            env.setenv('SECRET_KEY', 'test-session-key')
            spec.loader.exec_module(module)
        yield module
        with module.app.app_context():
            module.db.engine.dispose()


@pytest.fixture
def client(todo_app, monkeypatch):
    app, db = todo_app.app, todo_app.db
    monkeypatch.setitem(app.config, 'TESTING', True)
    monkeypatch.setitem(app.config, 'ALLOW_INSECURE_HTTP', True)
    with app.app_context():
        assert db.engine.url.database == ':memory:'
        db.create_all()
    try:
        yield app.test_client()
    finally:
        with app.app_context():
            db.session.remove()
            db.drop_all()


def make_todo(todo_app, title='Buy milk', deadline=None):
    with todo_app.app.app_context():
        todo = todo_app.Todo(title=title, deadline=deadline)
        todo_app.db.session.add(todo)
        todo_app.db.session.commit()
        return todo.id


def test_clone_form_renders(client, todo_app):
    tid = make_todo(todo_app)
    r = client.get(f'/clone/{tid}')
    assert r.status_code == 200
    assert b'Duplicate' in r.data


def test_clone_creates_copy(client, todo_app):
    tid = make_todo(todo_app)
    r = client.post(f'/clone/{tid}', data={'days_offset': '0'}, follow_redirects=True)
    assert r.status_code == 200
    with todo_app.app.app_context():
        todo = todo_app.Todo
        copies = todo.query.filter(todo.title.like('%(copy)%')).all()
        assert len(copies) == 1
        assert copies[0].title == 'Buy milk (copy)'


@pytest.mark.parametrize(('offset', 'shift'), [('7', 7), ('-7', -7), ('', 0)])
def test_clone_shifts_deadline(client, todo_app, offset, shift):
    deadline = datetime(2026, 1, 15, 10, 0)
    tid = make_todo(todo_app, deadline=deadline)
    client.post(f'/clone/{tid}', data={'days_offset': offset}, follow_redirects=True)
    with todo_app.app.app_context():
        todo = todo_app.Todo
        copy = todo.query.filter(todo.title.like('%(copy)%')).first()
        assert copy is not None
        assert copy.deadline == deadline + timedelta(days=shift)


def test_clone_no_deadline(client, todo_app):
    tid = make_todo(todo_app)
    r = client.post(f'/clone/{tid}', data={'days_offset': '5'}, follow_redirects=True)
    assert r.status_code == 200
    with todo_app.app.app_context():
        todo = todo_app.Todo
        copy = todo.query.filter(todo.title.like('%(copy)%')).first()
        assert copy.deadline is None


@pytest.mark.parametrize('offset', ['abc', '--1', '²', '1e2', '36501', '-36501', '9' * 5000])
def test_clone_rejects_invalid_days(client, todo_app, offset):
    deadline = datetime(2026, 3, 1, 9, 0)
    tid = make_todo(todo_app, deadline=deadline)
    response = client.post(f'/clone/{tid}', data={'days_offset': offset}, follow_redirects=True)
    assert response.status_code == 200
    assert response.request.path == f'/clone/{tid}'
    assert b'Enter a whole number between -36500 and 36500.' in response.data
    with todo_app.app.app_context():
        assert todo_app.Todo.query.count() == 1
        assert todo_app.Todo.query.one().deadline == deadline


def test_clone_rejects_deadline_overflow(client, todo_app):
    tid = make_todo(todo_app, deadline=datetime.max)
    response = client.post(f'/clone/{tid}', data={'days_offset': '1'}, follow_redirects=True)
    assert response.request.path == f'/clone/{tid}'
    assert b'The shifted deadline is outside the supported date range.' in response.data
    with todo_app.app.app_context():
        assert todo_app.Todo.query.count() == 1


def test_clone_nonexistent_todo(client):
    r = client.get('/clone/9999')
    assert r.status_code == 404


def test_clone_copies_assignee(client, todo_app):
    with todo_app.app.app_context():
        todo = todo_app.Todo(title='Assigned task', assignee_email='alice@example.com')
        todo_app.db.session.add(todo)
        todo_app.db.session.commit()
        tid = todo.id
    client.post(f'/clone/{tid}', data={'days_offset': '0'}, follow_redirects=True)
    with todo_app.app.app_context():
        todo = todo_app.Todo
        copy = todo.query.filter(todo.title.like('%(copy)%')).first()
        assert copy.assignee_email == 'alice@example.com'


def test_copy_badge_shown_on_index(client, todo_app):
    tid = make_todo(todo_app)
    client.post(f'/clone/{tid}', data={'days_offset': '0'}, follow_redirects=True)
    r = client.get('/')
    assert r.status_code == 200
    assert b'copy' in r.data


def test_recent_copies_show_only_ten_newest_matches(client, todo_app):
    tid = make_todo(todo_app)
    with todo_app.app.app_context():
        todo_app.db.session.add_all([
            todo_app.Todo(title=f'Task {i:02} (copy)', created_at=datetime(2026, 1, i))
            for i in range(1, 13)
        ])
        todo_app.db.session.commit()

    response = client.get(f'/clone/{tid}')
    assert response.status_code == 200
    titles = [f'Task {i:02} (copy)'.encode() for i in range(12, 2, -1)]
    positions = [response.data.index(title) for title in titles]
    assert positions == sorted(positions)
    assert b'Task 02 (copy)' not in response.data
    assert b'Task 01 (copy)' not in response.data


@pytest.mark.parametrize('secret', [None, ''])
def test_startup_requires_session_secret(secret):
    env = dict(os.environ, DATABASE_URL='sqlite:///:memory:')
    env.pop('SECRET_KEY', None)
    if secret is not None:
        env['SECRET_KEY'] = secret
    result = subprocess.run(
        [sys.executable, '-c', 'import app'], cwd=APP_PATH.parent,
        env=env, capture_output=True, text=True, timeout=10,
    )
    assert result.returncode != 0
    assert 'SECRET_KEY must be configured' in result.stderr
