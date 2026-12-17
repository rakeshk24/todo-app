import hashlib
import hmac


def make_token(todo_id, secret):
    sig = hmac.new(secret, str(todo_id).encode(), hashlib.sha256).hexdigest()[:16]
    return f"{todo_id}-{sig}"


def read_token(token, secret):
    if not token.isascii():
        return None
    try:
        todo_id, _ = token.split('-')
        todo_id = int(todo_id)
    except ValueError:
        return None
    if hmac.compare_digest(make_token(todo_id, secret), token):
        return todo_id
    return None
