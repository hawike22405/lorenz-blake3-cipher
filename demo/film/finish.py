"""Fit captions to spoken pauses, add brief non-musical foley, and multiplex."""

import json
import math
import re
import subprocess
import sys
import textwrap
from pathlib import Path

import numpy as np
import soundfile as sf

B = Path("build/remaster")
O = B / "out"
O.mkdir(exist_ok=True)
rate = 24000


def clock(t):
    ms = round(1000 * t)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02}.{ms % 1000:03}"


def sections(line):
    if len(line) <= 86:
        return [line]
    mid = min(
        (i for i, x in enumerate(line) if x == " "),
        key=lambda i: abs(i - len(line) * 0.5) - (13 if line[i - 1] in ".," else 0),
    )
    return [line[:mid], line[mid + 1 :]]


def cues(row, voice):
    parts = sections(row["text"])
    start, stop = row["start"], row["end"]
    pts = [start - 0.08]
    if len(parts) > 1:
        center = start + (stop - start) * len(parts[0]) / len(row["text"])

        def energy(t):
            return np.mean(
                abs(voice[round((t - 0.04) * rate) : round((t + 0.04) * rate)])
            ) + 0.003 * abs(t - center)

        pts.append(min(np.arange(center - 0.62, center + 0.62, 0.01), key=energy))
    pts.append(stop + 0.17)
    for i, s in enumerate(parts):
        width = len(s) if len(s) <= 43 else math.ceil(len(s) / 2) + 1
        while len(textwrap.wrap(s, width, break_on_hyphens=False)) > 2:
            width += 1
        yield pts[i], pts[i + 1] - 0.025, "\n".join(textwrap.wrap(s, width, break_on_hyphens=False))


def run(cmd):
    subprocess.run(["ffmpeg", "-y", "-v", "error", *cmd], check=True)


def finish(name):
    scenes = json.loads(Path("film/" + name + ".json").read_text())
    voice, sr = sf.read(B / (name + ".wav"), dtype="float32")
    assert sr == rate
    mix = np.zeros_like(voice)
    rng = np.random.default_rng(4300)

    def sound(start, mode):
        length = {"brush": 0.65, "click": 0.14, "latch": 0.21, "stop": 0.21}[mode]
        n = round(rate * length)
        a = round(rate * start)
        t = np.arange(n) / rate
        noise = rng.normal(size=n)
        if mode == "brush":
            y = np.convolve(noise, np.hanning(91) / 45, "same") * np.sin(np.pi * t / length) ** 3 * 0.144
        else:
            dull = mode == "stop"
            y = (
                np.convolve(noise, np.hanning(31 if dull else 9), "same")
                * 0.024
                * np.exp(-t * (44 if dull else 82))
            )
            y += 0.061 * np.sin(2 * np.pi * (136 if dull else 370) * t) * np.exp(-42 * t)
            y *= np.minimum(1, t * 850)
        mix[a : a + n] += y

    sound(0.01, "brush")
    sound(2.65, "brush")
    captions = []
    for scene in scenes:
        s = scene["name"]
        t = scene["start"]
        for c in scene["cues"]:
            captions.extend(cues(c, voice))
        if s in ("zoom", "planes", "curve", "pack", "population"):
            sound(t, "brush")
        if s in ("accept", "reject", "encrypt", "tamper"):
            sound(t + 0.27, "click")
            # Contact follows the final PTY event and the absence check for rejected requests.
            k = {"accept": "decrypt", "reject": "wrong", "tamper": "modified", "encrypt": "encrypt"}[s]
            fail = s in ("reject", "tamper")
            events = json.loads(Path("captures/events.json").read_text())
            end = events[k + "_absence" if fail else k]
            instant = (
                t
                + 0.25
                + (210 if fail else 65) * (end["offset_s"] - events[k]["offset_s"] + end["elapsed_s"])
            )
            sound(instant, "stop" if fail else "latch")
            if s == "accept":
                sound(instant + 0.084, "click")
    sf.write(B / (name + "-mix.wav"), np.clip(voice * 0.84 + mix, -0.98, 0.98), rate)
    base = O / ("lorenz_blake3_" + ("github_" if name == "github" else "") + "subtitles")
    caps = []
    last = -1
    for i, (a, b, line) in enumerate(captions):
        assert a > last and b > a
        last = b
        caps.append(f"{i + 1}\n{clock(a)} --> {clock(b)}\n{line}\n")
    vtt = "\n".join(caps)
    base.with_suffix(".vtt").write_text("WEBVTT\n\n" + vtt)
    base.with_suffix(".srt").write_text(re.sub(r"(?<=\d)\.(?=\d{3}\b)", ",", vtt))
    target = O / ("lorenz_blake3_" + name + "_demo.mp4")
    run(
        [
            "-i",
            str(B / (name + "-picture.mp4")),
            "-i",
            str(B / (name + "-mix.wav")),
            "-i",
            str(base.with_suffix(".srt")),
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-map",
            "2:s",
            "-c:v",
            "copy",
            "-c:s",
            "mov_text",
            "-metadata:s:s:0",
            "language=eng",
            "-metadata:s:a:0",
            "language=eng",
            "-c:a",
            "aac",
            "-b:a",
            "112k",
            "-af",
            "loudnorm=I=-16:TP=-1.8:LRA=9",
            "-ar",
            "48000",
            "-movflags",
            "+faststart",
            str(target),
        ]
    )
    if name == "github":
        run(
            [
                "-i",
                str(target),
                "-map",
                "0:v",
                "-map",
                "0:s",
                "-c",
                "copy",
                "-disposition:s:0",
                "default",
                "-movflags",
                "+faststart",
                str(B / "lorenz_blake3_silent.mp4"),
            ]
        )
    print(name, len(captions), clock(last))


if __name__ == "__main__":
    for edit in sys.argv[1:] or ["github", "full"]:
        finish(edit)
