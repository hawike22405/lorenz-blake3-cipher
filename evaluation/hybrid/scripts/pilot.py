"""Bounded functional benchmark. The manifest restricts work to verified pilot fixtures."""
import argparse,csv,fcntl,hashlib,json,os,sqlite3,subprocess,time,statistics
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,wait,FIRST_COMPLETED
from real import read, dataset_root
from verify import compute
PROFILES={'balanced':(4,1,2,3072,2048),'high':(5,2,2,4096,2560),
          'near-extreme':(6,2,3,4096,3072),'extreme':(8,3,4,5120,3072)}
def sample(gpu=False):
    memory={k.rstrip(':'):int(v) for k,v,*_ in map(str.split,Path('/proc/meminfo').read_text().splitlines())}
    counters=dict(map(str.split,Path('/proc/vmstat').read_text().splitlines()))
    record=dict(t=time.time(),available=memory['MemAvailable']//1024,swap_used=(memory['SwapTotal']-memory['SwapFree'])//1024,
                pages_in=int(counters['pswpin']),pages_out=int(counters['pswpout']))
    try:
        record['full_psi']=float(Path('/proc/pressure/memory').read_text().split('full avg10=')[1].split()[0])
    except (OSError,IndexError,ValueError):pass
    for sensor in Path('/sys/class/hwmon').glob('*/name'):
        try:
            if sensor.read_text().strip()=='k10temp':
                record['cpu_c']=float((sensor.parent/'temp1_input').read_text())/1000
        except (OSError,ValueError):pass
    if gpu:
        info=subprocess.check_output(['nvidia-smi','--id=0','--query-gpu=memory.free,temperature.gpu,power.draw,utilization.gpu','--format=csv,noheader,nounits'],text=True,timeout=6)
        for name,value in zip(('free_vram','gpu_c','watts','gpu_util'),info.split(',')):
            try:record[name]=float(value)
            except ValueError:pass
        if 'free_vram' not in record:raise RuntimeError('GPU budget unavailable')
    return record

def capacity(s,prev,limit,minimum,strict):
    if s['available']<minimum or s.get('cpu_c',0)>=90 or s.get('gpu_c',0)>=82 or s.get('full_psi',0)>5:return 0
    if prev:
        pages=sum(max(0,s[k]-prev[k]) for k in ('pages_in','pages_out'))
        rate=pages*os.sysconf('SC_PAGE_SIZE')/2**20/max(.01,s['t']-prev['t'])
        if rate>(1 if strict else 16):return 0 if strict else 1
    return limit

def execute(job,backend,streams):
    t=time.perf_counter()
    data,shape=read(job)
    decoded=time.perf_counter()
    r=compute(backend,data,shape,streams=streams)
    if r['digest']!=job['digest']: raise ValueError('serialized ciphertext digest mismatch')
    return dict(**r,decode_s=decoded-t,total_s=time.perf_counter()-t,status='ok')

def run(a,out):
    workers,cap,streams,ram,vram=PROFILES[a.profile]
    gpu=a.backend in ('cuda','hybrid')
    if gpu:subprocess.run(['code/roundtrip-cuda','probe'],check=True)
    streams=a.streams or streams
    cap=1 if a.backend in ('baseline','cuda') else min(workers,a.in_flight or cap)
    path=Path('manifests/pilot.jsonl')
    jobs=[json.loads(x) for x in path.read_text().splitlines()]
    if len(jobs)!=22:raise RuntimeError('incomplete fixture manifest')
    if a.dataset:jobs=[j for j in jobs if j['dataset']==a.dataset]
    if not jobs:raise ValueError('no matching jobs')
    jobs=jobs[:a.limit]
    config=vars(a).copy()
    config.pop('retry_failed')
    config['dataset_root']=str(dataset_root())
    config['hashes']={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [path,Path('code/roundtrip-'+('cuda' if gpu else 'cpu')),*Path('scripts').glob('*.py'),*([Path('cuda/libperm.so')] if gpu else [])]}
    signature=json.dumps(config,sort_keys=True)
    cp=out/'config.json'
    if cp.exists() and cp.read_text()!=signature:raise ValueError('configuration changed, select a new run name')
    if not cp.exists():cp.write_text(signature)
    db=sqlite3.connect(out/'experiments.db')
    db.execute('create table if not exists runs(member text, rep integer, result text, primary key(member,rep))')
    done={(m,i) for m,i,r in db.execute('select * from runs') if not a.retry_failed or json.loads(r)['status']=='ok'}
    todo=[(j,i) for i in range(a.repeats) for j in jobs if (j['member'],i) not in done]
    count=len(todo)
    print('pending',count,'backend',a.backend,'in flight',cap,flush=True)
    active={};last=None;good=0;allowed=cap;blocked=None;start=time.monotonic()
    with ThreadPoolExecutor(max_workers=workers) as pool, (out/'resources.jsonl').open('a') as log:
        while todo or active:
            if last is None or time.time()-last['t']>=1:
                s=sample(gpu)
                raw=capacity(s,last,cap,a.reserve,a.strict)
                good=good+1 if raw==cap else 0
                allowed=min(raw,allowed+1 if good>=3 else allowed)
                last=s
                print(json.dumps(dict(**s,allowed=allowed,running=len(active))),file=log,flush=True)
            while todo and len(active)<allowed:
                j,i=todo[0]
                host=128+int(j['raw_bytes']*18/2**20)
                dev=384+int(j['raw_bytes']*6/2**20) if gpu else 0
                if host+sum(r[2] for r in active.values())>min(ram,s['available']-a.reserve):break
                if gpu and dev+sum(r[3] for r in active.values())>min(vram,s['free_vram']-512):break
                todo.pop(0)
                active[pool.submit(execute,j,a.backend,streams)]=(j,i,host,dev)
            if not active:
                if blocked is None:blocked=time.monotonic()
                if time.monotonic()-blocked>30:raise SystemExit('Paused for memory/temperature. Resume by repeating the command.')
                time.sleep(1);continue
            blocked=None
            for task in wait(active,timeout=1,return_when=FIRST_COMPLETED).done:
                j,i,*_=active.pop(task)
                try:r=task.result()
                except Exception as e:r=dict(status='failed',error=str(e))
                with db:db.execute('insert or replace into runs values(?,?,?)',(j['member'],i,json.dumps(r)))
                print(j['member'],r.get('total_s',r.get('error')),flush=True)
    elapsed=time.monotonic()-start
    rows=[dict(member=m,rep=i,**json.loads(r)) for m,i,r in db.execute('select * from runs order by member,rep')]
    with (out/'results.csv').open('w') as f:
        writer=csv.DictWriter(f,fieldnames=sorted(set().union(*(r.keys() for r in rows))))
        writer.writeheader();writer.writerows(rows)
    report=dict(new=count,elapsed_s=elapsed,completed=len(rows),failures=sum(r['status']!='ok' for r in rows))
    with (out/'sessions.jsonl').open('a') as f:print(json.dumps(report),file=f)
    print(report)
    return int(report['failures']>0)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--backend',choices=['baseline','cpu','cuda','hybrid'],default='cpu')
    p.add_argument('--profile',choices=PROFILES,default='near-extreme')
    p.add_argument('--in-flight',type=int,choices=[1,2,3,4])
    p.add_argument('--streams',type=int,choices=[1,2,3,4])
    p.add_argument('--limit',type=int,choices=range(1,23),default=22)
    p.add_argument('--dataset')
    p.add_argument('--name',default='pilot')
    p.add_argument('--strict',action='store_true')
    p.add_argument('--reserve',type=int,default=2048)
    p.add_argument('--retry-failed',action='store_true')
    p.add_argument('--repeats',type=int,default=1,choices=[1,2,3])
    a=p.parse_args()
    if a.reserve<1024 or not a.name.replace('-','').replace('_','').isalnum():p.error('unsafe reserve or name')
    out=Path('results')/(a.backend+'-'+a.name)
    out.mkdir(parents=True,exist_ok=True)
    with (out/'lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        raise SystemExit(run(a,out))
