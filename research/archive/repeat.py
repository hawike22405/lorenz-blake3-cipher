"""Three matched serial CPU runs; measures elapsed time and Linux child RSS."""
import argparse
import os
import subprocess
import sys
import time
from pathlib import Path
from audit import write_csv


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    root = args.project.resolve()
    virtual_python = root/"Dataset Evaluation Hybrid/.venv/bin/python"
    env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1")
    rows = []
    for repeat in range(1, 4):
        directory = args.output/f"repeat-{repeat}"
        directory.mkdir(parents=True,exist_ok=True)
        started = time.perf_counter()
        proc = subprocess.Popen([virtual_python, Path(__file__).with_name("pilot.py"), root,
                                 directory,"--stage","expanded"], env=env)
        _, status, usage = os.wait4(proc.pid, 0)
        proc.returncode = os.waitstatus_to_exitcode(status)
        if proc.returncode:
            raise RuntimeError(f"pilot exited {proc.returncode}")
        rows.append(dict(repeat=repeat,images=22,wall_s=time.perf_counter()-started,
                         max_rss_KiB=usage.ru_maxrss))
    write_csv(args.output/"new-pilot-repeats.csv",rows)


if __name__=="__main__":
    main()
