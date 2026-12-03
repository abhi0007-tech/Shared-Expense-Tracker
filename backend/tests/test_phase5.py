from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4
from sqlalchemy import event
from sqlalchemy.orm import Session as SQLSession
from sqlalchemy.exc import IntegrityError
from app.models import Expense

def purchase_setup(household):
    c,g,users=household
    a,aid=users[0]; b,bid=users[1]
    base=f'/api/groups/{g["id"]}'
    ids=[c.post(base+'/items',headers=a,json={'name':name}).json()['id'] for name in ['Rice','Milk']]
    data={'title':'Weekly shop','amount':60000,'payer_id':aid,'participants':[aid,bid], 'item_ids':ids,'request_id':str(uuid4())}
    return c,base,a,b,data

def test_lost_response_retry_is_idempotent(household):
    c,base,a,b,data=purchase_setup(household)
    original=c.post(base+'/purchase',headers=a,json=data)
    assert original.status_code==200
    retry=c.post(base+'/purchase',headers=a,json=data)
    assert retry.status_code==200
    assert retry.json()=={'id':original.json()['id'],'replayed':True}
    state=c.get(base,headers=b).json()
    assert len(state['expenses'])==1
    assert all(i['bought'] and i['expense_id']==original.json()['id'] for i in state['items'])
    assert c.post(base+'/purchase',headers=a,json={**data,'amount':100}).status_code==409
    assert c.post(base+'/purchase',headers=b,json=data).status_code==409

def test_failed_expense_write_rolls_back_items(household):
    c,base,a,b,data=purchase_setup(household)
    def fail(session, *_):
        if any(isinstance(obj,Expense) for obj in session.new):
            raise IntegrityError('injected expense write failure', {}, Exception('simulated database failure'))
    event.listen(SQLSession,'before_flush',fail)
    try:
        assert c.post(base+'/purchase',headers=a,json=data).status_code==500
    finally:
        event.remove(SQLSession,'before_flush',fail)
    state=c.get(base,headers=a).json()
    assert state['expenses']==[]
    assert all(not i['bought'] and i['expense_id'] is None for i in state['items'])
    assert c.post(base+'/purchase',headers=a,json=data).status_code==200

def race(c,base,requests):
    gate=Barrier(2)
    def send(pair):
        header,data=pair
        gate.wait()
        return c.post(base+'/purchase',headers=header,json=data)
    with ThreadPoolExecutor(2) as pool:
        return list(pool.map(send,requests))

def test_concurrent_different_requests_cannot_double_purchase(household):
    c,base,a,b,data=purchase_setup(household)
    other={**data,'request_id':str(uuid4())}
    results=race(c,base,[(a,data),(b,other)])
    assert sorted(r.status_code for r in results)==[200,409]
    assert len(c.get(base,headers=a).json()['expenses'])==1

def test_concurrent_identical_requests_return_same_expense(household):
    c,base,a,b,data=purchase_setup(household)
    results=race(c,base,[(a,data),(a,data)])
    assert [r.status_code for r in results]==[200,200]
    assert results[0].json()['id']==results[1].json()['id']
    assert sorted(r.json()['replayed'] for r in results)==[False,True]
    assert len(c.get(base,headers=a).json()['expenses'])==1
