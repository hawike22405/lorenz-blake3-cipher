"""Compare complete single-session pilots only."""
import csv, json, sys
from pathlib import Path

def load(name):
    folder = Path('results') / name
    sessions = [json.loads(s) for s in (folder/'sessions.jsonl').read_text().splitlines()]
    active = [s for s in sessions if s['new']]
    with (folder/'results.csv').open() as f:
        rows = list(csv.DictReader(f))
    keys = {(r['member'],r['rep']): r['digest'] for r in rows}
    if (len(active)!=1 or active[0]['new']!=len(rows) or len(keys)!=len(rows)
        or any(r['status']!='ok' for r in rows)):
        raise ValueError('Need one complete successful session in '+name)
    cfg = json.loads((folder/'config.json').read_text())
    return (keys,cfg['hashes']['manifests/pilot.jsonl']), active[0]['elapsed_s']

if __name__=='__main__':
    names=sys.argv[1:] or ['baseline-pilot','cpu-serial','cpu-pilot']
    reference,base=load(names[0])
    for name in names:
        current,elapsed=load(name)
        if current!=reference:
            raise ValueError('Different samples or serialized outputs in '+name)
        print(f'{name}  {len(current[0])} matched  {elapsed:.3f}s  {base/elapsed:.2f}x  {100*(1-elapsed/base):.1f}% time saved')
