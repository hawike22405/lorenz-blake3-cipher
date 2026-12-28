"""Compute aggregation schemes for operational metrics in the historical hybrid DB."""
import argparse
import sqlite3
import statistics
from collections import defaultdict
from pathlib import Path
from audit import TIMES, write_csv


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    path=args.project.resolve()/"Dataset Evaluation Hybrid/results/research-hybrid-full/experiments.db"
    db=sqlite3.connect(path.as_uri()+"?mode=ro&immutable=1",uri=True)
    db.row_factory=sqlite3.Row
    rows=list(db.execute("select * from images order by dataset,member"))
    groups=defaultdict(list)
    for row in rows:
        groups[row["dataset"]].append(row)
    out=[]
    for metric in TIMES:
        means=[statistics.mean(row[metric] for row in group) for group in groups.values()]
        out.append(dict(metric=metric,scheme="dataset-balanced",denominator=len(means),value=statistics.mean(means)))
        out.append(dict(metric=metric,scheme="image-weighted",denominator=len(rows),
                        value=statistics.mean(row[metric] for row in rows)))
        if metric.endswith("_MB_s"):
            # Throughput for sequentially processing all bytes in the corresponding measured intervals.
            elapsed=sum(row[metric.replace("_MB_s","_s")] for row in rows)
            out.append(dict(metric=metric,scheme="total MB divided by total operation seconds",
                            denominator=elapsed,value=sum(row["raw_bytes"] for row in rows)/1e6/elapsed))
    write_csv(args.output/"weighting.csv",out)


if __name__=="__main__":
    main()
