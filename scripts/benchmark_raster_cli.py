#!/usr/bin/env python3
"""Linux matched CLI benchmark using the historical pilot manifest and local archives."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "evaluation/hybrid/scripts"))
from inputs import decode


def timed(cmd):
    start = time.perf_counter_ns()
    with subprocess.Popen(cmd, stdout=subprocess.DEVNULL) as child:
        _, status, usage = os.wait4(child.pid, 0)
        child.returncode = os.waitstatus_to_exitcode(status)
    elapsed = (time.perf_counter_ns() - start) / 1e9
    if child.returncode:
        raise subprocess.CalledProcessError(child.returncode, cmd)
    return elapsed, usage.ru_maxrss


def benchmark(row, args, folder, trial, name, shape, raster):
    plain = folder / "raster"
    encrypted = folder / "encrypted"
    recovered = folder / "recovered"
    key = folder / name
    height, width = shape[:2]
    channels = shape[2] if len(shape) == 3 else 1
    if name == "lrz":
        base = [args.lrz]
        extra = ["--width", str(width), "--height", str(height), "--channels", str(channels)]
        common = ["--key", key]
    else:
        base = [args.aead_python, ROOT / "scripts/aead_file.py"]
        extra = []
        common = ["--key", key, "--algorithm", name]
    enc, enc_rss = timed([*base, "encrypt", *common, "--input", plain, "--output", encrypted, *extra])
    dec, dec_rss = timed([*base, "decrypt", *common, "--input", encrypted, "--output", recovered])
    if recovered.read_bytes() != raster:
        raise RuntimeError(f"recovery mismatch on {row['member']} with {name}")
    overhead = encrypted.stat().st_size - len(raster)
    encrypted.unlink()
    recovered.unlink()
    return dict(dataset=row["dataset"], member=row["member"], raster_sha256=row["raw_sha256"],
                raster_bytes=len(raster), trial=trial, implementation=name, overhead_bytes=overhead,
                encrypt_s=enc, decrypt_s=dec, pair_s=enc+dec,
                encrypt_MiB_s=len(raster)/2**20/enc, decrypt_MiB_s=len(raster)/2**20/dec,
                encrypt_peak_KiB=enc_rss, decrypt_peak_KiB=dec_rss, recovered_equal=1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--lrz", type=Path, required=True)
    parser.add_argument("--aead-python", default=sys.executable)
    parser.add_argument("--per-dataset", default=1, type=int)
    parser.add_argument("--trials", default=3, type=int)
    args = parser.parse_args()
    if not sys.platform.startswith("linux") or min(args.trials, args.per_dataset) < 1:
        parser.error("requires Linux and positive sample and trial counts")
    manifest = ROOT / "evaluation/hybrid/manifests/pilot.jsonl"
    counts = {}
    writer = None
    with tempfile.TemporaryDirectory() as temp, args.output.open("x", newline="") as out:
        folder = Path(temp)
        algorithms = ["lrz", "aes-gcm", "chacha20-poly1305"]
        for name in algorithms:
            (folder / name).write_bytes(os.urandom(32))
        for line in manifest.read_text().splitlines():
            row = json.loads(line)
            dataset = row["dataset"]
            if counts.get(dataset, 0) >= args.per_dataset:
                continue
            counts[dataset] = counts.get(dataset, 0) + 1
            with zipfile.ZipFile(args.archives / row["archive"]) as archive:
                source = archive.read(row["member"])
            if hashlib.sha256(source).hexdigest() != row["source_sha256"]:
                raise ValueError(f"source digest mismatch on {row['member']}")
            array, _, _ = decode(source, Path(row["member"]).suffix.lower())
            shape = array.shape
            raster = array.tobytes()
            del array, source
            if hashlib.sha256(raster).hexdigest() != row["raw_sha256"]:
                raise ValueError(f"raster digest mismatch on {row['member']}")
            (folder / "raster").write_bytes(raster)
            for trial in range(args.trials):
                offset = trial % len(algorithms)
                for name in algorithms[offset:] + algorithms[:offset]:
                    result = benchmark(row, args, folder, trial+1, name, shape, raster)
                    if writer is None:
                        writer = csv.DictWriter(out, fieldnames=result)
                        writer.writeheader()
                    writer.writerow(result)
                    out.flush()
            print(f"finished {row['member']}", flush=True)


if __name__ == "__main__":
    main()
