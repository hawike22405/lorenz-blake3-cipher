"""Summarize CLI pilots. Run from the repository root after installing matplotlib."""
import csv
from pathlib import Path
from statistics import median, stdev

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1] / "docs/engineering"
algorithms = {"lrz": "LRZIMG02", "aes-gcm": "AES-GCM", "chacha20-poly1305": "ChaCha20-Poly1305"}


def read(name):
    with (ROOT / name).open() as stream:
        return list(csv.DictReader(stream))


def main():
    repeated = read("matched-pilot.csv")
    expanded = read("expanded-pilot.csv")
    for rows in (repeated, expanded):
        if any(r["recovered_equal"] != "1" for r in rows):
            raise ValueError("recovery mismatch")
    fig, axes = plt.subplots(1, 3, figsize=(11.0, 3.8), layout="constrained")
    with (ROOT / "timing-summary.csv").open("w", newline="") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(["dataset", "member", "algorithm", "trials", "median_pair_s", "sd_pair_s",
                         "min_pair_s", "max_pair_s", "median_encrypt_MiB_s", "median_decrypt_MiB_s"])
        groups = sorted({(r["dataset"], r["member"]) for r in repeated})
        for name, label in algorithms.items():
            for dataset, member in groups:
                rows = [r for r in repeated if r["member"] == member and r["implementation"] == name]
                times = [float(r["pair_s"]) for r in rows]
                writer.writerow([dataset, member, name, len(times), median(times), stdev(times),
                                 min(times), max(times), median(float(r["encrypt_MiB_s"]) for r in rows),
                                 median(float(r["decrypt_MiB_s"]) for r in rows)])
            for ax, field, rows, scale in ((axes[0], "pair_s", repeated, 1),
                                           (axes[1], "encrypt_MiB_s", repeated, 1),
                                           (axes[2], "encrypt_peak_KiB", expanded, 1024)):
                selected = [r for r in rows if r["implementation"] == name]
                ax.scatter([int(r["raster_bytes"])/2**20 for r in selected],
                           [float(r[field])/scale for r in selected],
                           s=18, alpha=.70, label=label)
    for ax, ylabel in zip(axes, ["Encrypt + decrypt (s)", "Encryption (MiB/s)", "Encryption peak RSS (MiB)"]):
        ax.set(xlabel="Decoded raster (MiB)", ylabel=ylabel, xscale="log", yscale="log")
        ax.grid(alpha=.25)
    axes[0].legend(fontsize=7)
    fig.savefig(ROOT / "cli-performance.pdf", metadata={"CreationDate": None})


if __name__ == "__main__":
    main()
