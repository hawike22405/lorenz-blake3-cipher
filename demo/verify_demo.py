"""Check stored public evidence and optionally decode the complete deliverables."""

import json
import math
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from record_demo import metrics, sha


def load(path):
    return json.loads(Path(path).read_text())


def check_evidence():
    m = load("verification/experiment_manifest.json")
    rec = load("verification/recovery_results.json")
    auth = load("verification/authentication_results.json")
    stats = load("analytics/statistics.json")
    events = load("captures/events.json")
    perf = load("verification/performance_results.json")
    image = Path("assets/chelsea.png")
    assert sha(image.read_bytes()) == m["source_sha256"]
    buf = Image.open(image).tobytes()
    assert sha(buf) == rec["original_sha256"] == rec["recovered_sha256"]
    assert rec["equal"] and rec["unequal_bytes"] == rec["mse"] == 0 and rec["psnr_db"] == "infinity"
    assert len(buf) == m["raster_bytes"] == m["width"] * m["height"] * m["channels"]
    assert m["container_bytes"] - len(buf) == m["overhead"] == 113
    assert (
        auth["wrong"]["container_sha256"]
        == auth["accepted"]["container_sha256"]
        == m["container_sha256"]
    )
    assert auth["modified"]["container_sha256"] != m["container_sha256"]
    trace = ""
    for name, e in events.items():
        assert e["exit"] == int(name in ("wrong", "modified"))
        assert "".join(c for _, c in e["pty"]) == e["output"]
        assert all(0 <= t <= e["elapsed_s"] for t, _ in e["pty"])
        trace += e["output"].replace("\r\n", "\n") + f"[exit {e['exit']}, {e['elapsed_s']:.6f} s]\n"
        if name in ("wrong", "modified"):
            assert "authentication tag mismatch" in e["output"]
            assert auth[name]["prior_recovery_intact"] and not auth[name]["output_created"]
            assert events[name + "_absence"]["exit"] == 0
        if name in perf:
            assert perf[name]["seconds"] == e["elapsed_s"]
            assert math.isclose(perf[name]["MB_s"], len(buf) / 1e6 / e["elapsed_s"])
    assert trace == Path("verification/execution_log.txt").read_text()
    for name, s in stats.items():
        assert sum(s["histogram"]) == len(buf)
        assert np.array_equal(np.sum(s["rgb"], axis=0), s["histogram"])
        entropy = -sum((n / len(buf)) * math.log2(n / len(buf)) for n in s["histogram"] if n)
        assert math.isclose(entropy, s["entropy"])
    assert stats["input"] == stats["recovered"]
    print("Public log, size, digest, histogram, entropy and status checks passed.")
    for key in ("wrong", "modified"):
        assert auth[key]["exit"] == events[key]["exit"] == 1
    assert auth["accepted"]["exit"] == events["decrypt"]["exit"] == 0
    assert (
        sha(Path("film/studio.png").read_bytes())
        == "7831db43b6853279ceda94d47067c11b1fb1ac2c4f6da0d2d606516c9dfe9aca"
    )
    for edit in ("full", "github"):
        plan = load("film/" + edit + ".json")
        start = 0
        script = []
        for shot in plan:
            assert shot["start"] == start and shot["end"] > start
            for cue in shot["cues"]:
                assert start <= cue["start"] < cue["end"] <= shot["end"]
                script.append(cue["text"])
                start = cue["end"]
            start = shot["end"]
        expected = [
            s.split("|", 1)[1]
            for s in Path("film/lines.txt").read_text().splitlines()
            if edit == "full" or s.startswith("*")
        ]
        assert script == expected
    if "--media" not in sys.argv:
        return
    blob = Path("captures/photo.lrz").read_bytes()
    assert sha(blob) == m["container_sha256"]
    assert struct.unpack("<8sIIB", blob[:17]) == (b"LRZIMG02", 451, 300, 3)
    for name in stats:
        a = np.asarray(Image.open(f"captures/{name}.png"))
        assert a.tobytes() == (blob[81:-32] if name == "payload" else buf)
        for k, val in metrics(a).items():
            np.testing.assert_allclose(val, stats[name][k], rtol=1e-10, atol=1e-12)
    outdir = Path("build/remaster/out" if "--staged" in sys.argv else "output")
    gif = Image.open(outdir / "lorenz_blake3_preview.gif")
    assert gif.size == (960, 540) and gif.info["loop"] == 0
    elapsed = 0
    for j in range(gif.n_frames):
        gif.seek(j)
        elapsed += gif.info["duration"]
    assert elapsed == 16000
    for edit, fps in [("github", 30), ("full", 30)]:
        path = outdir / f"lorenz_blake3_{edit}_demo.mp4"
        stem = "lorenz_blake3_" + ("github_" if edit == "github" else "") + "subtitles"
        sub = Path("subtitles", stem + ".srt").read_text()
        assert all(len(row.splitlines()) <= 4 for row in sub.strip().split("\n\n"))
        for ext in (".vtt", ".srt"):
            assert Path(outdir, stem + ext).read_bytes() == Path("subtitles", stem + ext).read_bytes()
        streams = json.loads(
            subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", path])
        )["streams"]
        v, a, s = streams
        assert [r["codec_name"] for r in streams] == ["h264", "aac", "mov_text"]
        assert (v["width"], v["height"], v["avg_frame_rate"]) == (1920, 1080, f"{fps}/1")
        assert abs(float(v["duration"]) - float(a["duration"])) < 0.05
        # Speech ends before the final visual hold. Check its timestamp against the manifest.
        plan = load("film/" + edit + ".json")
        assert abs(float(v["duration"]) - plan[-1]["end"]) < 0.02
        assert abs(float(s["duration"]) - (plan[-1]["cues"][-1]["end"] + 0.145)) < 0.005
        assert " ".join(" ".join(c.splitlines()[2:]) for c in sub.strip().split("\n\n")) == " ".join(
            cue["text"] for row in plan for cue in row["cues"]
        )
        out = subprocess.check_output(
            ["ffmpeg", "-v", "error", "-i", path, "-map", "0:s", "-f", "srt", "-"], text=True
        )
        assert out.strip() == sub.strip()
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-xerror",
                "-threads",
                "4",
                "-i",
                path,
                "-map",
                "0:v",
                "-map",
                "0:a",
                "-f",
                "null",
                "-",
            ],
            check=True,
        )
        print(edit, v["duration"], v["nb_frames"], "frames decoded, captions match", flush=True)


if __name__ == "__main__":
    check_evidence()
