
import json
from app.main import app

def test_health():
    client = app.test_client()
    rv = client.get('/health')
    assert rv.status_code == 200
    assert rv.get_json()['status'] == 'ok'

def test_post_item():
    client = app.test_client()
    payload = {"name": "apple", "price": 1.5, "quantity": 2}
    rv = client.post('/items', json=payload)
    assert rv.status_code in (200, 401)  # 401 si activas API_KEY
    if rv.status_code == 200:
        data = rv.get_json()
        assert data['item']['name'] == 'apple'
        assert 'total' in data
