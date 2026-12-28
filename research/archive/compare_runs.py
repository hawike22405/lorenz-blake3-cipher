"""Summarize historical matching runs. Run after audit.py; Python 3.11+."""
import argparse
import csv
import json
import math
from contextlib import closing
import statistics
from pathlib import Path

from audit import CHECKS, check, csv_rows, digest, open_snapshot, write_csv


PILOT_RUNS = ("baseline-pilot", "cpu-serial", "cpu-pilot", "hybrid-local",
              "hybrid-hybrid-20261220-162952")


def records(path):
    with closing(open_snapshot(path)) as db:
        check(db.execute("pragma integrity_check").fetchone()[0] == "ok", "database integrity error")
        rows = list(db.execute("select * from images"))
    by_id = {row["image_id"]: dict(row) for row in rows}
    check(len(by_id) == len(rows), f"duplicate image IDs in {path}")
    return by_id


def pilot_summary(results):
    manifest = results.parent / "manifests/pilot.jsonl"
    jobs = [json.loads(line) for line in manifest.read_text().splitlines()]
    expected = {(job["member"], "0"): job["digest"] for job in jobs}
    check(len(jobs) == len(expected) == 22, "expected 22 distinct pilot members")
    manifest_hash = digest(manifest)
    pilots = []
    for name in PILOT_RUNS:
        path = results / name
        config = json.loads((path / "config.json").read_text())
        check(config["hashes"]["manifests/pilot.jsonl"] == manifest_hash, f"{name}: manifest mismatch")
        rows = list(csv_rows(path / "results.csv"))
        actual = {(row["member"], row["rep"]): row["digest"] for row in rows}
        check(len(rows) == len(actual) == 22 and actual == expected, f"{name}: unmatched pilot rows")
        check(all(row["status"] == "ok" for row in rows), f"{name}: failed pilot row")

        completed = 0
        durations = []
        for line in (path / "sessions.jsonl").read_text().splitlines():
            session = json.loads(line)
            new = session["new"]
            check(type(new) is int and new >= 0 and session["failures"] == 0,
                  f"{name}: invalid session or failures")
            completed += new
            check(session["completed"] == completed <= len(rows), f"{name}: inconsistent session counts")
            if new:
                elapsed = session["elapsed_s"]
                check(math.isfinite(elapsed) and elapsed > 0, f"{name}: invalid session duration")
                durations.append(elapsed)
        check(completed == len(rows), f"{name}: incomplete session history")
        pilots.append(dict(run=name, new_images=completed, elapsed_s=math.fsum(durations)))
    check(len(pilots) == 5, "expected five named pilot runs")
    return pilots


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    root=args.project.resolve()
    hybrid=root/"Dataset Evaluation Hybrid/results"
    ref=root/"Dataset Evaluation/results/full_backup_20261220_161229"
    optimized=hybrid/"research-hybrid-full"
    a,b=[records(p/"experiments.db") for p in (ref,optimized)]
    check(a.keys()==b.keys(),"run populations differ")
    fields=("dataset","archive","member","source_sha256","raw_sha256","width","height","channels",
            "raw_bytes","status","mse","psnr_db","ciphertext_bytes",*CHECKS)
    for i in a:
        check(all(a[i][f]==b[i][f] for f in fields),f"functional field mismatch {i}")
    table=[]
    for dataset in sorted({row["dataset"] for row in a.values()})+["all"]:
        ids=[i for i in a if a[i]["dataset"]==dataset or dataset=="all"]
        for name,rows in (("reference",a),("hybrid",b)):
            size=sum(int(rows[i]["raw_bytes"]) for i in ids)
            enc=sum(rows[i]["encrypt_s"] for i in ids)
            dec=sum(rows[i]["decrypt_s"] for i in ids)
            totals=[rows[i]["total_s"] for i in ids]
            table.append(dict(dataset=dataset,run=name,images=len(ids),bytes=size,
                              encrypt_s=enc,decrypt_s=dec,total_image_seconds=sum(totals),
                              median_image_seconds=statistics.median(totals),
                              encrypt_MB_s=size/1e6/enc,decrypt_MB_s=size/1e6/dec))
    pilot = pilot_summary(hybrid)
    write_csv(args.output/"matched-runs.csv",table)
    write_csv(args.output/"historical-pilots.csv",pilot)
    print("Historical matched image pairs:",len(a),"Reference DB:",digest(ref/"experiments.db"))


if __name__=="__main__":
    main()
