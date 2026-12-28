"""Read a frozen evaluation and its six ZIP archives. Requires Python 3.11+."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import math
import sqlite3
import statistics
from collections import defaultdict
from pathlib import Path
from zipfile import ZipFile

EXTENSIONS = {".pgm", ".ppm", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".dng"}
TIMES = ("encrypt_s", "decrypt_s", "decode_s", "total_s", "encrypt_MB_s", "decrypt_MB_s")
CHECKS = ("exact_recovery", "wrong_key_rejected", "payload_tamper_rejected", "tag_tamper_rejected")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def check(condition, message):
    if not condition:
        raise ValueError(message)


def write_csv(path, rows):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)


def open_snapshot(path):
    """Read a frozen database only when no uncheckpointed WAL is present."""
    wal = path.with_name(path.name + "-wal")
    check(not wal.exists() or wal.stat().st_size == 0, f"pending WAL for {path}")
    db = sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)
    db.row_factory = sqlite3.Row
    return db


def csv_rows(path, fields=None):
    with path.open(newline="") as f:
        reader = csv.DictReader(f)
        header = reader.fieldnames
        check(header and len(header) == len(set(header)), f"invalid header in {path.name}")
        if fields is not None:
            check(set(header) == set(fields), f"unexpected columns in {path.name}")
        for row in reader:
            check(None not in row and None not in row.values(), f"malformed row in {path.name}")
            yield row


def compare_csv(path, rows, keys, fields=None):
    """Check row multiplicity and serialize SQLite/JSON values as the exporter does."""
    check(rows or fields is not None, f"missing export schema for {path.name}")
    by_key = {tuple(row[k] for k in keys): row for row in rows}
    check(len(by_key) == len(rows), f"duplicate source keys for {path.name}")
    if fields is None:
        fields = rows[0].keys()
    for entry in csv_rows(path, fields):
        key = tuple(entry[k] for k in keys)
        check(key in by_key, f"unexpected or duplicate key in {path.name}: {key}")
        row = by_key.pop(key)
        for field, value in entry.items():
            expected = row[field]
            check(value == ("" if expected is None else str(expected)), f"{path.name}: {key} {field}")
    check(not by_key, f"missing rows in {path.name}")


def check_summary(path, selection, groups):
    summaries_by_dataset = list(csv_rows(path))
    names = [entry["dataset"] for entry in summaries_by_dataset]
    check(len(names) == len(set(names)) and set(names) == set(selection),
          "missing, duplicate or unexpected dataset in dataset_summary.csv")
    for entry in summaries_by_dataset:
        group = groups[(entry["dataset"], "all")]
        check(all(int(entry[k]) == len(group) for k in ("target_images","attempted","successful")), "summary count")
        check(entry["remaining"] == entry["failed"] == "0", "summary status")
        for k in ("encrypt_s","decrypt_s","encrypt_MB_s","decrypt_MB_s","total_s","mse"):
            check(math.isclose(statistics.mean(r[k] for r in group),float(entry[k+"_mean"])), "summary mean")


def distribution(name, mode, metric, values):
    q = statistics.quantiles(values, n=100, method="inclusive")
    return dict(group=name, mode=mode, metric=metric, n=len(values), mean=statistics.mean(values),
                median=statistics.median(values), minimum=min(values), maximum=max(values),
                sample_sd=statistics.stdev(values), sample_variance=statistics.variance(values),
                p05=q[4], p25=q[24], p75=q[74], p95=q[94], iqr=q[74]-q[24])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("project", type=Path)
    ap.add_argument("output", type=Path)
    args = ap.parse_args()
    root, out = args.project.resolve(), args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    inputs = root / "Dataset Evaluation Hybrid/results/research-hybrid-full"
    dbpath = inputs / "experiments.db"
    db = open_snapshot(dbpath)
    check(db.execute("pragma integrity_check").fetchone()[0] == "ok", "SQLite integrity failure")
    check(not list(db.execute("pragma foreign_key_check")), "dangling foreign key")
    config = json.loads((inputs / "experiment_config.json").read_text())
    check(json.loads(db.execute("select value from metadata where key='configuration'").fetchone()[0]) == config,
          "config differs between database and export")
    rows = [dict(r) for r in db.execute("select * from images order by dataset,member")]
    check(rows, "empty image table")
    # The worker details are stored only in SQLite, outside both image exports.
    image_fields = set(rows[0]) - {"details_json"}
    compare_csv(inputs / "individual_results.csv", rows, ["image_id"], image_fields)
    compare_csv(inputs / "failed_images.csv", [r for r in rows if r["status"] != "ok"],
                ["image_id"], image_fields)
    by_id = {r["image_id"]: r for r in rows}
    channels = []
    channel_names = defaultdict(set)
    for r in db.execute("select * from channels"):
        image = by_id[r["image_id"]]
        metrics = json.loads(r["metrics_json"])
        check(r["channel"] == metrics["channel"], "inconsistent channel label")
        channel_names[r["image_id"]].add(r["channel"])
        channels.append(dict(image_id=r["image_id"], dataset=image["dataset"], member=image["member"], **metrics))
    check(channels, "empty channel table")
    compare_csv(inputs / "per_channel_results.csv", channels, ["image_id", "channel"])
    archives, manifest = [], []
    for dataset, item in config["dataset_manifest"].items():
        path = root / "Datasets" / item["filename"]
        index_digest = hashlib.sha256()
        with ZipFile(path) as archive:
            seen = set()
            members = sorted((i for i in archive.infolist() if not i.is_dir() and
                              Path(i.filename).suffix.lower() in EXTENSIONS), key=lambda i: (i.filename,i.header_offset))
            for info in members:
                check(info.filename not in seen, f"duplicate member path {info.filename}")
                seen.add(info.filename)
                identity = [info.filename, info.CRC, info.file_size, info.header_offset]
                index_digest.update(json.dumps(identity).encode() + b"\n")
                image_id = hashlib.sha256(json.dumps([dataset, *identity]).encode()).hexdigest()
                row = by_id[image_id]
                with archive.open(info) as f:
                    sha = hashlib.file_digest(f, "sha256").hexdigest()
                check((row["dataset"],row["archive"],row["source_crc32"],row["source_sha256"],row["source_bytes"])
                      == (dataset,path.name,f"{info.CRC:08x}",sha,info.file_size), f"source mismatch: {image_id}")
                check(all(row[k] > 0 and float(row[k]).is_integer() for k in ("width", "height", "channels")), image_id)
                check(row["raw_bytes"] == row["width"] * row["height"] * row["channels"] > 0, image_id)
                check(channel_names[image_id] == set(row["mode"]) and len(row["mode"]) == row["channels"], image_id)
                details = json.loads(row["details_json"])
                for field in (*CHECKS, "mse", "psnr_db", "encrypt_s", "decrypt_s", "ciphertext_bytes"):
                    check(details[field] == row[field], f"inconsistent worker detail {field}")
                for field in TIMES:
                    check(math.isfinite(row[field]) and row[field] > 0, f"invalid {field}")
                for prefix in ("encrypt","decrypt"):
                    check(math.isclose(row[prefix+"_MB_s"], row["raw_bytes"]/1e6/row[prefix+"_s"]), "throughput")
                check(row["ciphertext_bytes"] - row["raw_bytes"] == row["container_overhead_bytes"], image_id)
                manifest.append({k: row[k] for k in ("image_id","dataset","archive","member","source_crc32",
                         "source_bytes","source_sha256","width","height","channels","mode","raw_bytes","raw_sha256")})
        check(index_digest.hexdigest() == item["member_manifest_sha256"], "manifest hash")
        check(len(members) == item["images"] == config["selection"][dataset], "selection count")
        archives.append(dict(dataset=dataset, archive=path.name, bytes=path.stat().st_size,
                             sha256=digest(path), selected=len(members), member_manifest_sha256=index_digest.hexdigest()))
    check(len(rows)==len(manifest), "extra DB records")
    with gzip.GzipFile(filename=str(out/"manifest.csv.gz"),mode="wb",mtime=0) as compressed:
        with io.TextIOWrapper(compressed,encoding="utf-8",newline="") as f:
            writer=csv.DictWriter(f, fieldnames=manifest[0].keys())
            writer.writeheader()
            writer.writerows(manifest)
    write_csv(out/"archives.csv",archives)
    groups = defaultdict(list)
    for r in rows:
        for key in ((r["dataset"],"all"),("all",r["mode"]),("all","all"),(r["dataset"],r["mode"])):
            groups[key].append(r)
    summaries, timing = [], []
    for (dataset,mode), group in sorted(groups.items()):
        summary = dict(group=dataset, mode=mode, images=len(group), channels=sum(int(r["channels"]) for r in group),
                       bytes=sum(int(r["raw_bytes"]) for r in group), failed=sum(r["status"]!="ok" for r in group),
                       mse_zero=sum(r["mse"]==0 for r in group), psnr_pos_inf=sum(r["psnr_db"]=="inf" for r in group),
                       repeated_raw_digests=len(group)-len({r["raw_sha256"] for r in group}))
        summary.update({k:sum(r[k]==1 for r in group) for k in CHECKS})
        summaries.append(summary)
        if len(group)>1:
            timing.extend(distribution(dataset, mode, k, [r[k] for r in group]) for k in TIMES)
    check_summary(inputs / "dataset_summary.csv", config["selection"], groups)
    write_csv(out/"coverage.csv",summaries)
    write_csv(out/"timing.csv",timing)
    files = [dbpath, *sorted(inputs.glob("*.csv")), inputs/"experiment_config.json", inputs/"evaluation.log",
             root/"Dataset Evaluation Hybrid/code/target/release/full-research",
             root/"Dataset Evaluation/scripts/batch_evaluate.py"]
    hashes = {str(path.relative_to(root)):digest(path) for path in files}
    check(hashes[str(files[-2].relative_to(root))] == config["rust_binary_sha256"], "worker binary mismatch")
    check(hashes[str(files[-1].relative_to(root))] == config["evaluator_sha256"], "evaluator mismatch")
    (out/"evidence.json").write_text(json.dumps(hashes,indent=2)+"\n")
    print(json.dumps(next(s for s in summaries if s["group"]==s["mode"]=="all"),indent=2))


if __name__ == "__main__":
    main()
