from sqlalchemy import select, func
from app.db import Session
from app.models import Membership

def test_accounts_invites_and_access(household):
    c, g, users = household
    a, b, outsider = [u[0] for u in users]
    path = f'/api/groups/{g["id"]}'
    assert c.get(path, headers=a).status_code == 200
    assert c.get(path, headers=b).status_code == 200
    assert c.get(path, headers=outsider).status_code == 403
    assert c.post(path + '/items', headers=outsider, json={'name': 'Rice'}).status_code == 403
    assert c.get(path).status_code == 403
    for _ in range(2):
        assert c.post('/api/invites/' + g['invite'], headers=b).status_code == 200
    with Session() as db:
        assert db.scalar(select(func.count()).select_from(Membership)) == 2
    login = c.post('/api/login', json={'username': 'asha', 'password': 'fictional123'})
    assert login.status_code == 200
    assert c.post('/api/login', json={'username': 'asha', 'password': 'wrong'}).status_code == 401
    assert c.post('/api/signup', json={'name': 'A', 'username': 'asha', 'password': 'fictional123'}).status_code == 409
