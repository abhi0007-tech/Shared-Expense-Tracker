def test_equal_split_and_rounding(household):
    c,g,users=household
    a,aid=users[0]
    assert c.post('/api/invites/'+g['invite'],headers=users[2][0]).status_code==200
    base=f'/api/groups/{g["id"]}'
    ids=[u[1] for u in users]
    for amount,expected in [(90000,[30000,30000,30000]),(10000,[3334,3333,3333])]:
        assert c.post(base+'/expenses',headers=a,json={'title':'Groceries','amount':amount,'payer_id':aid,'participants':ids}).status_code==201
        shares=c.get(base,headers=a).json()['expenses'][0]['shares']
        assert sorted(s['amount'] for s in shares)==sorted(expected)
        assert sum(s['amount'] for s in shares)==amount
    for amount in [0,-1,1.5,'100']:
        assert c.post(base+'/expenses',headers=a,json={'title':'Invalid','amount':amount,'payer_id':aid,'participants':ids}).status_code==422
    assert c.post(base+'/expenses',headers=a,json={'title':'Invalid','amount':100,'payer_id':aid,'participants':[999]}).status_code==422
