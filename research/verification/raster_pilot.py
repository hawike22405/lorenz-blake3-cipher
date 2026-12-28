"""Replay a stratified read-only sample against the packaged reference CLI."""
import argparse
import csv
import hashlib
import os
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path
from zipfile import ZipFile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("project", type=Path)
parser.add_argument("--stage", choices=["small", "expanded"], required=True)
args = parser.parse_args()
root = args.project.resolve()
hybrid = root / "Dataset Evaluation Hybrid"
sys.path.insert(0, str(hybrid / "scripts"))
from inputs import decode

cli = root / "Dataset Evaluation/code/target/release/lrz"
digest = lambda data: hashlib.sha256(data).hexdigest()
source = hybrid / "results/research-hybrid-full/individual_results.csv"
groups = defaultdict(list)
with source.open(newline="") as handle:
    for row in csv.DictReader(handle):
        groups[row["dataset"]].append(row)
if len(groups) != 6 or sum(map(len, groups.values())) != 10476:
    raise ValueError("expected the complete historical six-collection roster")
writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(["stage", "dataset", "image_id", "width", "height", "channels",
                 "bytes", "digest_matches_history", "recovery_equal", "cli_sha256"])
cli_hash = digest(cli.read_bytes())
for dataset, rows in sorted(groups.items()):
    rows.sort(key=lambda r: r["member"])
    indices = [len(rows)//2] if args.stage == "small" else [0, len(rows)-1]
    for idx in indices:
        row = rows[idx]
        with ZipFile(root / "Datasets" / row["archive"]) as archive:
            encoded = archive.read(row["member"])
        if digest(encoded) != row["source_sha256"]:
            raise ValueError(f"source digest mismatch in {dataset}")
        pixels, _, mode = decode(encoded, Path(row["member"]).suffix.lower())
        height, width = pixels.shape[:2]
        channels = 1 if pixels.ndim == 2 else pixels.shape[2]
        if (width, height, channels, mode) != (
            int(float(row["width"])), int(float(row["height"])),
            int(float(row["channels"])), row["mode"]
        ):
            raise ValueError(f"geometry or mode mismatch in {dataset}")
        data = pixels.tobytes()
        del pixels, encoded
        matched = digest(data) == row["raw_sha256"]
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            (p/"key").write_bytes(os.urandom(32))
            (p/"input").write_bytes(data)
            for operation, src, dst, extra in [
                ("encrypt", "input", "container", ["--width",str(width),"--height",str(height),"--channels",str(channels)]),
                ("decrypt", "container", "output", []),
            ]:
                subprocess.run([cli, operation, "--key", p/"key", "--input", p/src,
                                "--output", p/dst, *extra], check=True, stdout=subprocess.DEVNULL)
            recovered = (p/"output").read_bytes() == data
        writer.writerow([args.stage, dataset, row["image_id"], width, height, channels,
                         len(data), matched, recovered, cli_hash])
        sys.stdout.flush()
        if not matched or not recovered:
            raise ValueError(f"byte verification failed in {dataset}")
