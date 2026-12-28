"""Capture the CPU reference CLI in a PTY. Keys live only in a private temporary folder."""

import errno
import hashlib
import json
import os
from pathlib import Path
import pty
import shlex
import shutil
import struct
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
CAP = ROOT / "captures"
VER = ROOT / "verification"
DATA = ROOT / "analytics"
for folder in (CAP, VER, DATA):
    folder.mkdir(exist_ok=True)
BINARY = REPO / "code/target/release/lrz"
SOURCE = ROOT / "assets/chelsea.png"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def save(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")


def command(*args):
    return subprocess.check_output(args, cwd=REPO, text=True).strip()


def capture(folder, name, args, expected=0):
    master, slave = pty.openpty()
    start = time.perf_counter_ns()
    trace = []
    with subprocess.Popen(
        ["/bin/sh", "-xc", "exec " + shlex.join(args)],
        cwd=folder,
        stdout=slave,
        stderr=slave,
        stdin=subprocess.DEVNULL,
    ) as process:
        os.close(slave)
        try:
            while True:
                try:
                    block = os.read(master, 4096)
                except OSError as error:
                    if error.errno == errno.EIO:
                        break
                    raise
                if not block:
                    break
                trace.append([(time.perf_counter_ns() - start) / 1e9, block.decode()])
        finally:
            os.close(master)
        _, status, usage = os.wait4(process.pid, 0)
        process.returncode = os.waitstatus_to_exitcode(status)
    elapsed = (time.perf_counter_ns() - start) / 1e9
    output = "".join(chunk for _, chunk in trace)
    event = dict(
        name=name,
        argv=args,
        elapsed_s=elapsed,
        offset_s=(start - origin) / 1e9,
        pty=trace,
        output=output,
        exit=process.returncode,
        cpu_percent=100 * (usage.ru_utime + usage.ru_stime) / elapsed,
        peak_rss_kib=usage.ru_maxrss,
    )
    events[name] = event
    save(CAP / "events.json", events)
    with (VER / "execution_log.txt").open("a") as log:
        log.write(output.replace("\r\n", "\n") + f"[exit {process.returncode}, {elapsed:.6f} s]\n")
    if process.returncode != expected:
        raise RuntimeError(output)
    return event


def metrics(array):
    import numpy as np

    def counts(a):
        return np.bincount(a.ravel(), minlength=256)

    hist = counts(array)
    p = hist[hist > 0] / array.size
    pairs = [(array[:, :-1], array[:, 1:]), (array[:-1], array[1:]), (array[:-1, :-1], array[1:, 1:])]
    correlations = [
        [float(np.corrcoef(x[..., c].ravel(), y[..., c].ravel())[0, 1]) for c in range(3)]
        for x, y in pairs
    ]
    return dict(
        histogram=hist.tolist(),
        rgb=[counts(array[..., i]).tolist() for i in range(3)],
        entropy=float(-sum(p * np.log2(p))),
        h_v_d_channels=correlations,
        signed=np.mean(correlations, axis=1).tolist(),
        absolute=np.mean(np.abs(correlations), axis=1).tolist(),
        mean_absolute=float(np.mean(np.abs(correlations))),
    )


def historical():
    import csv
    import sqlite3

    research = REPO / "research"
    inventory = json.loads((research / "archive/evidence.json").read_text())
    dbname = next(k for k in inventory if k.endswith("experiments.db"))
    base = Path(os.environ.get("LRZ_PROJECT", REPO.parents[1] / "Mini Project"))
    path = base / dbname
    rows = list(csv.DictReader((research / "archive/coverage.csv").open()))
    all_rows = next(r for r in rows if r["group"] == r["mode"] == "all")
    fields = [
        "images",
        "channels",
        "bytes",
        "exact_recovery",
        "wrong_key_rejected",
        "payload_tamper_rejected",
        "tag_tamper_rejected",
        "failed",
    ]
    if path.exists():
        if sha(path.read_bytes()) != inventory[dbname]:
            raise ValueError("archive fingerprint mismatch")
        wal = Path(str(path) + "-wal")
        if wal.exists() and wal.stat().st_size:
            raise ValueError("snapshot has a pending WAL")
        db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)
        observed = db.execute("""SELECT count(*), (SELECT count(*) FROM channels), sum(raw_bytes),
            sum(exact_recovery), sum(wrong_key_rejected), sum(payload_tamper_rejected),
            sum(tag_tamper_rejected), sum(status!='ok') FROM images""").fetchone()
        if tuple(int(all_rows[k]) for k in fields) != observed:
            raise ValueError("archived totals differ")
        db.close()
    save(
        DATA / "archive.json",
        dict(
            coverage=rows,
            database_sha256=inventory[dbname],
            sqlite_rechecked=path.exists(),
            distributions=[
                r
                for r in csv.DictReader((research / "tables/distributions.csv").open())
                if r["unit"] == "image"
                and r["group"] in {s["group"] for s in rows}
                and r["metric"]
                in ("entropy_cipher", "npcr_controlled", "uaci_controlled", "corr_h_cipher")
            ],
        ),
    )


def main():
    import numpy as np
    from PIL import Image

    revision = command("git", "rev-parse", "HEAD")
    if command("git", "status", "--porcelain", "--", "code"):
        raise RuntimeError("Use a clean Rust source tree")
    subprocess.run(
        ["cargo", "build", "--locked", "--release", "--manifest-path", "code/Cargo.toml"],
        cwd=REPO,
        check=True,
    )
    (VER / "execution_log.txt").write_text("")
    image = Image.open(SOURCE)
    if image.mode != "RGB":
        raise ValueError("expected RGB")
    raw = image.tobytes()
    w, h = image.size
    n = len(raw)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        shutil.copy2(BINARY, folder / "lrz")
        (folder / "input.rgb").write_bytes(raw)
        for key in ("key-A", "key-B"):
            (folder / key).write_bytes(os.urandom(32))
        capture(folder, "version", ["./lrz", "--version"])
        capture(
            folder,
            "encrypt",
            [
                "./lrz",
                "encrypt",
                "-k",
                "key-A",
                "-i",
                "input.rgb",
                "-o",
                "photo.lrz",
                "--width",
                str(w),
                "--height",
                str(h),
                "--channels",
                "3",
            ],
        )
        blob = (folder / "photo.lrz").read_bytes()
        if struct.unpack("<8sIIB", blob[:17]) != (b"LRZIMG02", w, h, 3) or len(blob) != n + 113:
            raise ValueError("container layout mismatch")
        capture(folder, "verify", ["./lrz", "verify", "-k", "key-A", "-i", "photo.lrz"])

        def decrypt(label, key, src, dest, status):
            return capture(folder, label, ["./lrz", "decrypt", "-k", key, "-i", src, "-o", dest], status)

        decrypt("decrypt", "key-A", "photo.lrz", "out.rgb", 0)
        recovered = (folder / "out.rgb").read_bytes()
        if recovered != raw:
            raise ValueError("recovery failed")
        results = {}
        for name, key, src, dest in [
            ("wrong", "key-B", "photo.lrz", "wrong.rgb"),
            ("modified", "key-A", "copy.lrz", "copy.rgb"),
        ]:
            if name == "modified":
                copy = bytearray(blob)
                copy[81 + 10] ^= 255  # Mirror cipher::tests::test_tampered_payload_rejected
                (folder / src).write_bytes(copy)
            absent_before = not (folder / dest).exists()
            event = decrypt(name, key, src, dest, 1)
            capture(folder, name + "_absence", ["test", "!", "-e", dest])
            if not absent_before or (folder / dest).exists() or (folder / "out.rgb").read_bytes() != raw:
                raise ValueError("unexpected output state")
            if "authentication tag mismatch" not in event["output"]:
                raise RuntimeError("unexpected failure mode")
            results[name] = dict(
                exit=event["exit"],
                output_created=False,
                prior_recovery_intact=True,
                container_sha256=sha((folder / src).read_bytes()),
            )
        if (folder / "photo.lrz").read_bytes() != blob:
            raise ValueError("original container changed")
    save(
        VER / "authentication_results.json",
        dict(accepted=dict(exit=0, container_sha256=sha(blob)), **results),
    )
    save(
        VER / "recovery_results.json",
        dict(
            equal=True,
            unequal_bytes=sum(a != b for a, b in zip(raw, recovered)),
            original_sha256=sha(raw),
            recovered_sha256=sha(recovered),
            mse=0,
            psnr_db="infinity",
        ),
    )
    save(
        VER / "performance_results.json",
        {
            k: dict(
                seconds=events[k]["elapsed_s"],
                MB_s=n / 1e6 / events[k]["elapsed_s"],
                cpu_percent=events[k]["cpu_percent"],
                peak_rss_kib=events[k]["peak_rss_kib"],
            )
            for k in ("encrypt", "decrypt")
        },
    )
    save(
        VER / "experiment_manifest.json",
        dict(
            revision=revision,
            rustc=command("rustc", "-V"),
            binary_sha256=sha(BINARY.read_bytes()),
            device="CPU",
            platform=os.uname().release,
            source=SOURCE.name,
            source_bytes=SOURCE.stat().st_size,
            source_sha256=sha(SOURCE.read_bytes()),
            width=w,
            height=h,
            mode=image.mode,
            channels=3,
            raster_bytes=n,
            container_bytes=len(blob),
            overhead=len(blob) - n,
            format=blob[:8].decode(),
            container_sha256=sha(blob),
        ),
    )
    stats = {}
    (CAP / "photo.lrz").write_bytes(blob)
    for label, data in [("input", raw), ("payload", blob[81:-32]), ("recovered", recovered)]:
        array = np.frombuffer(data, dtype=np.uint8).reshape(h, w, 3)
        Image.fromarray(array).save(CAP / (label + ".png"))
        stats[label] = metrics(array)
    save(DATA / "statistics.json", stats)
    historical()
    from system_info import host_info

    save(VER / "host.json", host_info())


if __name__ == "__main__":
    events = {}
    origin = time.perf_counter_ns()
    main()
