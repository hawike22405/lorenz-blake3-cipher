"""Summarize historical matching runs. Run after audit.py; Python 3.11+."""
import argparse
import csv
import json
import sqlite3
import statistics
from pathlib import Path

from audit import CHECKS, check, csv_rows, digest, write_csv


def records(path):
    db = sqlite3.connect(path.as_uri()+"?mode=ro&immutable=1",uri=True)
    db.row_factory=sqlite3.Row
    check(db.execute("pragma integrity_check").fetchone()[0]=="ok","database integrity error")
    return {r["image_id"]:dict(r) for r in db.execute("select * from images")}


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
    write_csv(args.output/"matched-runs.csv",table)
    pilot=[]
    population=None
    for name in ("baseline-pilot","cpu-serial","cpu-pilot","hybrid-local","hybrid-hybrid-20261220-162952"):
        p=hybrid/name
        rows=list(csv_rows(p/"results.csv"))
        identities=sorted((r["member"],r["rep"],r["digest"]) for r in rows)
        if population is None:
            population=identities
        check(identities==population,"unmatched pilot")
        for line in (p/"sessions.jsonl").read_text().splitlines():
            s=json.loads(line)
            if s["new"]==len(rows):
                check(s["completed"]==len(rows) and s["failures"]==0,"incomplete run")
                pilot.append(dict(run=name,new_images=s["new"],elapsed_s=s["elapsed_s"]))
    write_csv(args.output/"historical-pilots.csv",pilot)
    print("Historical matched image pairs:",len(a),"Reference DB:",digest(ref/"experiments.db"))


if __name__=="__main__":
    main()
