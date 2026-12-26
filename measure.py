"""Run once per new tag. Uses invented labels. Each run adds records to the cache."""
import csv
import itertools
import json
from datetime import datetime, timezone
from pathlib import Path
import sys
from statistics import median
from time import perf_counter
import requests

site, folder, tag = sys.argv[1:]
folder = Path(folder)
folder.mkdir(parents=True,exist_ok=True)
all_checks = ['words','openings','lengths']
log = []
session = requests.Session()


def post(purpose, items, show=all_checks):
    start = perf_counter()
    reply = session.post(site+'/review',files=[
        ('labels',(name+'.txt',data,'text/plain')) for name,data in items],
        data={'show':show},timeout=55)
    wall = round(1000*(perf_counter()-start),2)
    reply.raise_for_status()
    response = reply.json()
    rows = response['rows']
    assert [row["name"] for row in rows]==[n+'.txt' for n,_ in items]
    assert all(sorted(r["measures"])==sorted(show) for r in rows)
    log.append([datetime.now(timezone.utc).isoformat(),purpose,len(items),sum(
        len(data) for _,data in items),wall,response['elapsed'],
        ' '.join(r['source'] for r in rows)])
    return wall,rows


def label(mark):
    return ((tag+mark+'. ')+'Two brushes made these rings. Can you find the break? '*75).encode()


def first(mark):
    elapsed, rows = post('separate',[(mark,label(mark))])
    assert rows[0]['source']=='New'
    return elapsed


def batch(mark):
    elapsed, rows = post('together',[(mark+k,label(mark+k)) for k in 'ABCD'])
    assert all(r['source']=='New' for r in rows)
    return elapsed


def run():
    sample = session.get(site+'/sample',timeout=45).json()['02-Tile.txt'].encode()
    response = []
    for i in range(1,4):
        for choice in itertools.combinations(all_checks,i):
            _,rows = post('selection',[('Tile',sample)],list(choice))
            response.append([list(choice),rows[0]['source']])
    for show,code,raw in [([],400,sample),(['unknown'],400,sample),(['words'],422,b'\xff')]:
        r=session.post(site+'/review',data={'show':show},
                       files={'labels':('Test.txt',raw)},timeout=35)
        assert r.status_code==code
    data=label('Z')
    new,original=post('first',[('Stone',data)])
    assert original[0]['source']=='New','Use a new tag'
    times=[]
    for i in range(5):
        wall,rows=post('renamed',[('Copy'+str(i),data)])
        assert rows[0]['source']=='Cached'
        for field in ['digest','measures']:
            assert rows[0][field]==original[0][field]
        times.append(wall)
    trials=[]
    for i in range(3):
        if i%2: together=batch('T'+str(i))
        separate=sum(first('S'+str(i)+k) for k in 'ABCD')
        if not i%2: together=batch('T'+str(i))
        trials.append([round(separate,2),together])
    result=dict(first=new,hits=times,hitMedian=median(times),bytes=len(data),
                trials=trials,serial=median(x[0] for x in trials),
                parallel=median(x[1] for x in trials),selections=response,
                rejected=[400,400,422],tag=tag)
    print(result)
    (folder/'benchmark.json').write_text(json.dumps(result,indent=2))


try:
    run()
finally:
    with (folder/'requests.csv').open('w',newline='') as f:
        csv.writer(f).writerows([['utc','purpose','files','bytes','wall_ms',
                                  'server_ms','source'],*log])
