import os
os.environ.setdefault('DATABASE_URL', 'sqlite:///./test.db')
os.environ.setdefault('SECRET_KEY', 'test-only-secret-key-at-least-32-characters')
import pytest
from fastapi.testclient import TestClient
from app.db import Base, engine
from app.main import app

@pytest.fixture(autouse=True)
def database():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield

@pytest.fixture
def client():
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c

def account(c, name):
    result = c.post('/api/signup', json={'name': name, 'username': name.lower(), 'password': 'fictional123'})
    assert result.status_code == 201, result.text
    data = result.json()
    return {'Authorization': f'Bearer {data["token"]}'}, data['user']['id']

@pytest.fixture
def household(client):
    a, aid = account(client, 'Asha')
    b, bid = account(client, 'Rohan')
    c, cid = account(client, 'Mira')
    g = client.post('/api/groups', headers=a, json={'name': 'The Mango House'}).json()
    assert client.post('/api/invites/' + g['invite'], headers=b).status_code == 200
    return client, g, [(a, aid), (b, bid), (c, cid)]
