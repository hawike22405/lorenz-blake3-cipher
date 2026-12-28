"""Time consecutive serial CPU/CUDA fixture replays, alternating order by block."""
import argparse
import csv
import os
from pathlib import Path
import subprocess
import time

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("project", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
root = args.project.resolve()
python = root / "Dataset Evaluation Hybrid/.venv/bin/python"
worker = Path(__file__).with_name("pilot.py")
env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1")
args.output.mkdir(parents=True, exist_ok=True)
log = args.output / "paired.csv"
completed = set()
if log.exists():
    with log.open(newline="") as old:
        for row in csv.DictReader(old):
            key = (int(row["block"]), row["backend"])
            path = args.output / f"{key[0]}-{key[1]}" / "pilot-expanded.csv"
            with path.open(newline="") as pilot:
                records = list(csv.DictReader(pilot))
            if len(records) != 22 or any(r["digest_match"] != "True" for r in records) or key in completed:
                raise ValueError(f"Invalid prior record for {key}")
            completed.add(key)
with log.open("a", newline="") as f:
    writer = csv.writer(f, lineterminator="\n")
    if not f.tell():
        writer.writerow(["block", "backend", "images", "wall_s", "user_s", "system_s", "max_rss_KiB"])
    for block in range(1, 5):
        for backend in (["cpu", "cuda"] if block % 2 else ["cuda", "cpu"]):
            if (block, backend) in completed:
                continue
            path = args.output / f"{block}-{backend}"
            start = time.perf_counter()
            with subprocess.Popen([python, worker, root, path, "--stage", "expanded",
                                   "--backend", backend], env=env) as proc:
                _, status, usage = os.wait4(proc.pid, 0)
                proc.returncode = os.waitstatus_to_exitcode(status)
                if proc.returncode:
                    raise RuntimeError(f"{backend} failed in block {block}")
            elapsed = time.perf_counter() - start
            writer.writerow([block, backend, 22, elapsed, usage.ru_utime, usage.ru_stime, usage.ru_maxrss])
            f.flush()
