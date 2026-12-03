from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from sqlalchemy import select, func
from app.db import Session
from app.models import Group, Membership
from conftest import account

def test_join_by_simple_id_and_duplicate_membership(client):
    a,aid=account(client,'Owner')
    b,bid=account(client,'Friend')
    g=client.post('/api/groups',headers=a,json={'name':'Our home'}).json()
    assert len(g['join_code'])==6
    assert all(c in 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789' for c in g['join_code'])
    path=f'/api/groups/{g["id"]}'
    assert client.get(path,headers=b).status_code==403
    assert client.post('/api/groups/join',json={'code':g['join_code']}).status_code==403
    gate=Barrier(2)
    def join(_):
        gate.wait()
        return client.post('/api/groups/join',headers=b,json={'code':' '+g['join_code'].lower()+' '})
    with ThreadPoolExecutor(2) as pool:
        assert [r.status_code for r in pool.map(join,range(2))]==[200,200]
    state=client.get(path,headers=b).json()
    assert state['join_code']==g['join_code']
    assert len(state['members'])==2
    with Session() as db:
        assert db.scalar(select(func.count()).select_from(Membership))==2
    assert client.post('/api/groups/join',headers=b,json={'code':'short'}).status_code==422
    unknown='ABC234' if g['join_code']!='ABC234' else 'XYZ789'
    assert client.post('/api/groups/join',headers=b,json={'code':unknown}).status_code==404

def test_code_collision_is_retried(client,monkeypatch):
    from app import models
    a,_=account(client,'Owner')
    codes=iter('ABC234ABC234XYZ789')
    monkeypatch.setattr(models.secrets,'choice',lambda alphabet:next(codes))
    first=client.post('/api/groups',headers=a,json={'name':'First'})
    second=client.post('/api/groups',headers=a,json={'name':'Second'})
    assert first.status_code==second.status_code==201
    assert first.json()['join_code']=='ABC234'
    assert second.json()['join_code']=='XYZ789'
