import hashlib
import hmac


def make_token(todo_id, nonce, secret):
    payload = f"{todo_id}.{nonce}"
    sig = hmac.new(secret, payload.encode(), hashlib.sha256).hexdigest()[:32]
    return f"{payload}.{sig}"


def read_token(token, secret):
    if not token.isascii():
        return None
    try:
        todo_id, nonce, _ = token.split('.')
        todo_id = int(todo_id)
    except ValueError:
        return None
    if hmac.compare_digest(make_token(todo_id, nonce, secret), token):
        return todo_id, nonce
    return None
