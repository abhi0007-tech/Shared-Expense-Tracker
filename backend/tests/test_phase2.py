from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

def test_claim_race_and_item_lifecycle(household):
    c, g, users = household
    a, b, outsider = [u[0] for u in users]
    base = f'/api/groups/{g["id"]}'
    item = c.post(base+'/items', headers=a, json={'name':'Milk','quantity':'2 cartons'}).json()['id']
    gate = Barrier(2)
    def claim(headers):
        gate.wait()
        return c.post(f'{base}/items/{item}/claim', headers=headers)
    with ThreadPoolExecutor(2) as pool:
        results=list(pool.map(claim,[a,b]))
    assert sorted(r.status_code for r in results)==[200,409]
    state = c.get(base, headers=a).json()['items'][0]
    winner = a if state['claimed_by']==users[0][1] else b
    loser = b if winner==a else a
    assert ('Asha' if winner==a else 'Rohan') in next(r.json()['detail'] for r in results if r.status_code==409)
    assert c.post(f'{base}/items/{item}/release', headers=loser).status_code==403
    assert c.post(f'{base}/items/{item}/release', headers=winner).status_code==200
    assert c.patch(f'{base}/items/{item}', headers=b,json={'name':'Oat milk','quantity':'1 carton'}).status_code==200
    assert c.post(f'{base}/items/{item}/bought',headers=a).status_code==200
    assert c.delete(f'{base}/items/{item}',headers=b).status_code==409
    assert c.get(base,headers=outsider).status_code==403
    fresh=c.post(base+'/items',headers=a,json={'name':'Rice'}).json()['id']
    assert c.delete(f'{base}/items/{fresh}',headers=b).status_code==200
