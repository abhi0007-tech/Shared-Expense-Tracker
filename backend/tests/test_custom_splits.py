from uuid import uuid4
import pytest

@pytest.mark.parametrize('mode,values,expected',[
    ('percentage',[7000,3000],[70000,30000]),
    ('exact',[25025,74975],[25025,74975]),
    ('exact',[0,100000],[0,100000]),
])
def test_custom_splits_save_and_drive_balances(household,mode,values,expected):
    c,g,users=household
    a,aid=users[0];_,bid=users[1]
    base=f'/api/groups/{g["id"]}'
    body={'title':'Custom dinner','amount':100000,'payer_id':aid,'participants':[aid,bid],'split_mode':mode,'split_values':dict(zip([aid,bid],values))}
    assert c.post(base+'/expenses',headers=a,json=body).status_code==201
    state=c.get(base,headers=a).json()
    expense=state['expenses'][0]
    assert expense['split_mode']==mode
    amounts={s['user_id']:s['amount'] for s in expense['shares']}
    assert [amounts[aid],amounts[bid]]==expected
    assert sum(amounts.values())==100000
    assert state['balances']==[{'from_id':bid,'to_id':aid,'amount':expected[1]}]
    if mode=='percentage':
        assert {s['user_id']:s['percentage_bps'] for s in expense['shares']}==dict(zip([aid,bid],values))

def test_percentage_remainders_and_validation(household):
    c,g,users=household
    a,aid=users[0];_,bid=users[1];third,cid=users[2]
    c.post('/api/invites/'+g['invite'],headers=third)
    base=f'/api/groups/{g["id"]}'
    body={'title':'One paise','amount':1,'payer_id':aid,'participants':[aid,bid,cid],'split_mode':'percentage','split_values':{aid:1,bid:1,cid:9998}}
    assert c.post(base+'/expenses',headers=a,json=body).status_code==201
    shares=c.get(base,headers=a).json()['expenses'][0]['shares']
    assert {s['user_id']:s['amount'] for s in shares}=={aid:0,bid:0,cid:1}
    for bad in [{aid:3333,bid:3333,cid:3333},{aid:-1,bid:1,cid:10000},{aid:50.5,bid:49.5,cid:0},{aid:5000,bid:5000},{aid:5000,bid:5000,99999:0}]:
        assert c.post(base+'/expenses',headers=a,json={**body,'split_values':bad}).status_code==422
    assert c.post(base+'/expenses',headers=a,json={**body,'split_mode':'exact','split_values':{aid:1,bid:1,cid:1}}).status_code==422

def test_custom_purchase_validation_and_idempotency(household):
    c,g,users=household
    a,aid=users[0];_,bid=users[1]
    base=f'/api/groups/{g["id"]}'
    item=c.post(base+'/items',headers=a,json={'name':'Rice'}).json()['id']
    data={'title':'Custom purchase','amount':10000,'payer_id':aid,'participants':[aid,bid],'split_mode':'exact','split_values':{aid:7000,bid:2999},'item_ids':[item],'request_id':str(uuid4())}
    assert c.post(base+'/purchase',headers=a,json=data).status_code==422
    state=c.get(base,headers=a).json()
    assert not state['items'][0]['bought'] and not state['expenses']
    data['split_values']={aid:7000,bid:3000}
    first=c.post(base+'/purchase',headers=a,json=data)
    assert first.status_code==200
    retry=c.post(base+'/purchase',headers=a,json={**data,'split_values':{bid:3000,aid:7000}})
    assert retry.json()=={'id':first.json()['id'],'replayed':True}
    assert c.post(base+'/purchase',headers=a,json={**data,'split_values':{aid:5000,bid:5000}}).status_code==409
    assert len(c.get(base,headers=a).json()['expenses'])==1
