from uuid import uuid4

def test_dates_for_expenses_purchases_repayments_and_retries(household):
    c,g,users=household
    a,aid=users[0];b,bid=users[1]
    base=f'/api/groups/{g["id"]}'
    expense={'title':'November shop','amount':60000,'payer_id':aid,'participants':[aid,bid],'occurred_on':'2026-11-30'}
    assert c.post(base+'/expenses',headers=a,json=expense).status_code==201
    repayment={'from_id':bid,'to_id':aid,'amount':10000,'occurred_on':'2026-12-01'}
    assert c.post(base+'/repayments',headers=b,json=repayment).status_code==201
    state=c.get(base,headers=b).json()
    assert state['expenses'][0]['occurred_on']=='2026-11-30'
    assert state['repayments'][0]['occurred_on']=='2026-12-01'
    assert state['balances']==[{'from_id':bid,'to_id':aid,'amount':20000}]
    item=c.post(base+'/items',headers=a,json={'name':'Dated purchase'}).json()['id']
    purchase={**expense,'item_ids':[item],'request_id':str(uuid4()),'occurred_on':'2026-10-31'}
    first=c.post(base+'/purchase',headers=a,json=purchase)
    retry=c.post(base+'/purchase',headers=a,json=purchase)
    assert first.status_code==retry.status_code==200
    assert retry.json()=={'id':first.json()['id'],'replayed':True}
    assert c.post(base+'/purchase',headers=a,json={**purchase,'occurred_on':'2026-11-01'}).status_code==409
    assert c.get(base,headers=a).json()['expenses'][0]['occurred_on']=='2026-10-31'
    for day in ['2026-02-30','invalid','2026-13-01']:
        assert c.post(base+'/expenses',headers=a,json={**expense,'occurred_on':day}).status_code==422
        assert c.post(base+'/repayments',headers=b,json={**repayment,'occurred_on':day}).status_code==422
