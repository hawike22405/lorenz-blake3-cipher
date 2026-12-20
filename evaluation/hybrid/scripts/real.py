from inputs import decode
import hashlib, os, zipfile
from pathlib import Path
def dataset_root():
    return Path(os.environ.get("LRZ_DATASETS_DIR", "../Datasets")).expanduser().resolve()

def read(job):
    with zipfile.ZipFile(dataset_root()/job['archive']) as archive:
        raw=archive.read(job['member'])
    if hashlib.sha256(raw).hexdigest()!=job['source_sha256']: raise ValueError('source changed')
    arr,_,mode=decode(raw,Path(job['member']).suffix.lower())
    h,w=arr.shape[:2]
    if hashlib.sha256(arr).hexdigest()!=job['raw_sha256']: raise ValueError('decoded pixels changed')
    return memoryview(arr).cast('B'),(w,h,len(mode))
