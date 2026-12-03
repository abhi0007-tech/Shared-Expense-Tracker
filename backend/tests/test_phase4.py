def test_partial_repayment_and_pair_offset(household):
    c,g,users=household
    a,aid=users[0];b,bid=users[1]
    base=f'/api/groups/{g["id"]}'
    assert c.post(base+'/expenses',headers=a,json={'title':'Dinner','amount':60000,'payer_id':aid,'participants':[aid,bid]}).status_code==201
    assert c.get(base,headers=b).json()['balances']==[{'from_id':bid,'to_id':aid,'amount':30000}]
    assert c.post(base+'/repayments',headers=b,json={'from_id':bid,'to_id':aid,'amount':10000}).status_code==201
    for header in [a,b]:
        data=c.get(base,headers=header).json()
        assert data['balances']==[{'from_id':bid,'to_id':aid,'amount':20000}]
        assert len(data['repayments'])==1
        assert len(data['expenses'])==1
    assert c.post(base+'/repayments',headers=b,json={'from_id':bid,'to_id':aid,'amount':20001}).status_code==422
    assert c.post(base+'/repayments',headers=a,json={'from_id':bid,'to_id':aid,'amount':100}).status_code==403
    assert c.post(base+'/expenses',headers=b,json={'title':'Coffee','amount':20000,'payer_id':bid,'participants':[aid]}).status_code==201
    assert c.get(base,headers=a).json()['balances']==[]
