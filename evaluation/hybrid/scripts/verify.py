import os, subprocess, sys, random, json, time, hashlib
from pathlib import Path
from zipfile import ZipFile
from inputs import decode

def compute(mode, data, shape, seed=7, streams=1):
    gpu=mode in ('cuda','hybrid')
    env=os.environ.copy()
    env.pop('LRZ_GPU_STREAMS',None)
    if gpu: env['LRZ_GPU_STREAMS']=str(streams)
    binary='code/roundtrip-'+('cuda' if gpu else 'cpu')
    run=subprocess.run([binary, mode,*map(str,shape),str(seed)],input=data,capture_output=True,env=env,timeout=300)
    if run.returncode:
        raise RuntimeError(run.stderr.decode(errors='replace')[-600:] or f'worker exited {run.returncode}')
    digest,enc,dec=run.stdout.decode().split()
    return dict(digest=digest,encrypt_s=float(enc),decrypt_s=float(dec))

def fixtures(gpu=False):
    rng=random.Random(31)
    modes=['cpu']+(['cuda'] if gpu else [])
    for i,(w,h,c) in enumerate([(1,1,1),(7,1,2),(13,17,3),(23,31,4),(1023,1,1),(1024,1,1),(1025,1,1),(256,256,1),(257,255,3)]):
        for k,data in enumerate([bytes(w*h*c),b'\xff'*(w*h*c),rng.randbytes(w*h*c)]):
            expected=compute('baseline',data,(w,h,c),i+k)
            for mode in modes:
                got=compute(mode,data,(w,h,c),i+k,1+i%4)
                if got['digest']!=expected['digest']:raise ValueError((w,h,c,mode))
    print('27 fixtures passed:',modes,flush=True)

if __name__=='__main__':
    fixtures('--cuda' in sys.argv)
