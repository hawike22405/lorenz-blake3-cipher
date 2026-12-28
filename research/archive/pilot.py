"""Serial functional pilot. Run with the historical hybrid Python environment."""
import argparse
import csv
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from zipfile import ZipFile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--stage", choices=("small","expanded"), required=True)
    parser.add_argument("--backend", choices=("cpu", "cuda"), default="cpu")
    args = parser.parse_args()
    root = args.project.resolve()
    hybrid = root/"Dataset Evaluation Hybrid"
    sys.path.insert(0,str(hybrid/"scripts"))
    from inputs import decode

    binary = hybrid / "code" / ("roundtrip-" + args.backend)
    env = os.environ.copy()
    env.pop("LRZ_GPU_STREAMS", None)
    session = "cpu-pilot"
    artifacts = [binary, hybrid / "scripts/inputs.py"]
    if args.backend == "cuda":
        session = "hybrid-local"
        artifacts.append(hybrid / "cuda/libperm.so")
        env["LRZ_GPU_STREAMS"] = "1"
        env["LD_LIBRARY_PATH"] = str(hybrid / "cuda") + ":/opt/cuda/lib64"
    manifest = hybrid/"manifests/pilot.jsonl"
    cfg = json.loads((hybrid / "results" / session / "config.json").read_text())
    for path in [*artifacts, manifest]:
        expected = cfg["hashes"][str(path.relative_to(hybrid))]
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Historical artifact changed: {path.name}")
    jobs = list(map(json.loads, manifest.read_text().splitlines()))
    if args.stage == "small":
        jobs = list({j["dataset"]:j for j in reversed(jobs)}.values())
    if len(jobs) != (6 if args.stage == "small" else 22):
        raise ValueError("unexpected pilot roster")
    rows = []
    for job in jobs:
        with ZipFile(root/"Datasets"/job["archive"]) as archive:
            encoded = archive.read(job["member"])
        if hashlib.sha256(encoded).hexdigest()!=job["source_sha256"]:
            raise ValueError("source digest mismatch")
        arr, _, mode = decode(encoded,Path(job["member"]).suffix.lower())
        del encoded
        if hashlib.sha256(arr).hexdigest()!=job["raw_sha256"]:
            raise ValueError("decoded raster mismatch")
        height,width = arr.shape[:2]
        started = time.perf_counter()
        proc = subprocess.run([binary,args.backend,str(width),str(height),str(len(mode)),"7"],
                              input=memoryview(arr).cast("B"),capture_output=True,env=env,check=True,timeout=300)
        elapsed = time.perf_counter()-started
        digest, enc, dec = proc.stdout.decode().split()
        if digest != job["digest"]:
            raise ValueError(f"container digest mismatch: {job['member']}")
        rows.append(dict(dataset=job["dataset"],source_sha256=job["source_sha256"],raw_bytes=arr.nbytes,
                         digest_match=True,encrypt_s=float(enc),decrypt_s=float(dec),subprocess_s=elapsed))
        del arr
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output/f"pilot-{args.stage}.csv").open("w",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"{args.stage}: {len(rows)} passed; {sum(r['raw_bytes'] for r in rows)} decoded bytes")


if __name__=="__main__":
    main()
