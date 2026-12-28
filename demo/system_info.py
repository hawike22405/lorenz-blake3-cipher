"""Record public CPU and display-adapter descriptions only."""

import json
from pathlib import Path
import platform
import subprocess


def host_info():
    cpu = next(
        line.split(":")[1].strip()
        for line in Path("/proc/cpuinfo").read_text().splitlines()
        if line.startswith("model name")
    )
    ram = int(Path("/proc/meminfo").read_text().split()[1]) / 1024**2
    try:
        gpu = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"], text=True
        ).splitlines()[0]
    except (OSError, subprocess.CalledProcessError, IndexError):
        gpu = "GPU details unavailable"
    return dict(cpu=cpu, ram_gib=ram, gpu=gpu, os=platform.freedesktop_os_release()["NAME"])


if __name__ == "__main__":
    Path("verification/host.json").write_text(json.dumps(host_info(), indent=2) + "\n")
