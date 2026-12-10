import os
import subprocess
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from sqlalchemy import event

# Bind the app's database when it is imported so these tests never use a local file.
with patch.dict(os.environ, {'DATABASE_URL': 'sqlite://', 'TRUSTED_PROXY_HOPS': '0'}):
    import app as todo_app


class BulkActionTests(unittest.TestCase):
    @classmethod
    def tearDownClass(cls):
        with todo_app.app.app_context():
            todo_app.db.engine.dispose()

    def setUp(self):
        self.client = todo_app.app.test_client()
        self.original_time = datetime(2024, 1, 2, 3, 4, 5)
        with todo_app.app.app_context():
            todo_app.db.session.query(todo_app.Todo).delete()
            todos = [
                todo_app.Todo(title='Pending'),
                todo_app.Todo(title='Already done', completed=True,
                              completed_at=self.original_time),
                todo_app.Todo(title='Unselected'),
            ]
            todo_app.db.session.add_all(todos)
            todo_app.db.session.commit()
            self.pending, self.completed, self.unselected = [todo.id for todo in todos]

    def post_bulk(self, action, *ids):
        return self.client.post(
            '/bulk-action', base_url='https://example.test',
            data={'action': action, 'todo_ids': [str(todo_id) for todo_id in ids]},
        )

    def saved_todos(self):
        with todo_app.app.app_context():
            return {todo.id: (todo.completed, todo.completed_at)
                    for todo in todo_app.Todo.query.all()}

    def test_delete_removes_only_selected_todos_and_redirects(self):
        response = self.post_bulk('delete', self.pending, self.completed)
        self.assertEqual((response.status_code, response.location), (302, '/'))
        self.assertEqual(self.saved_todos(), {self.unselected: (False, None)})

    def test_complete_preserves_timestamps_for_mixed_selection_and_repeat(self):
        selection = (self.pending, self.completed)
        first_time = datetime(2025, 2, 3, 4, 5, 6)
        expected = {
            self.pending: (True, first_time),
            self.completed: (True, self.original_time),
            self.unselected: (False, None),
        }
        for now in (first_time, datetime(2025, 3, 4, 5, 6, 7)):
            with self.subTest(now=now), patch.object(todo_app, 'datetime') as clock:
                clock.now.return_value = now
                response = self.post_bulk('complete', *selection)
                self.assertEqual((response.status_code, response.location), (302, '/'))
                self.assertEqual(self.saved_todos(), expected)

    def test_malformed_id_rejects_entire_batch_before_sql(self):
        def unexpected_query(*args):
            self.fail('Bulk validation executed a SQL statement')

        before = self.saved_todos()
        with todo_app.app.app_context():
            engine = todo_app.db.engine
        for malformed in ('bad-id', '', 2**63):
            with self.subTest(malformed=malformed):
                event.listen(engine, 'before_cursor_execute', unexpected_query)
                try:
                    response = self.post_bulk('delete', self.pending, malformed)
                finally:
                    event.remove(engine, 'before_cursor_execute', unexpected_query)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(self.saved_todos(), before)

    def test_selected_count_and_bar_visibility(self):
        page = self.client.get('/', base_url='https://example.test')
        self.assertEqual(page.status_code, 200)
        subprocess.run(
            ['node', str(Path(__file__).with_name('bulk_bar_scenario.cjs'))],
            input=page.get_data(as_text=True), text=True, check=True, timeout=10,
        )
