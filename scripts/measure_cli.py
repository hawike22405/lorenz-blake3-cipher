"""Internal Linux timer. Launch from a small process independent of raster decoding."""
import json
import os
import subprocess
import sys
import time


def main(cmd):
    start = time.perf_counter_ns()
    with subprocess.Popen(cmd, stdout=subprocess.DEVNULL) as child:
        _, status, usage = os.wait4(child.pid, 0)
        child.returncode = os.waitstatus_to_exitcode(status)
    elapsed = (time.perf_counter_ns() - start) / 1e9
    if child.returncode:
        raise subprocess.CalledProcessError(child.returncode, cmd)
    print(json.dumps([elapsed, usage.ru_maxrss]))


if __name__ == "__main__":
    main(sys.argv[1:])
