from sqlalchemy import select
from app.db import Session
from app.models import User

def test_username_only_registration_login_and_privacy(client):
    body={'name':'Alex','username':'  Alex_21  ','password':'fictional123'}
    result=client.post('/api/signup',json=body)
    assert result.status_code==201,result.text
    data=result.json()
    assert data['user']['username']=='alex_21'
    assert 'email' not in data['user']
    assert client.post('/api/login',json={'username':'ALEX_21','password':'fictional123'}).status_code==200
    assert client.post('/api/login',json={'username':'alex_21','password':'wrong'}).status_code==401
    assert client.post('/api/signup',json={**body,'username':'alex_21'}).status_code==409
    headers={'Authorization':'Bearer '+data['token']}
    assert client.get('/api/me',headers=headers).json()==data['user']
    with Session() as db:
        assert db.scalar(select(User).where(User.username=='alex_21')).email is None
    for username in ['ab','two words','alex@example.test','.alex','x'*33]:
        assert client.post('/api/signup',json={**body,'username':username}).status_code==422
    assert client.post('/api/signup',json={'name':'Alex','email':'alex@example.test','password':'fictional123'}).status_code==422
