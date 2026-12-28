"""Run from demo with the existing Kokoro model files."""

import hashlib
import json
import math
from pathlib import Path

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

root = Path("build/remaster")
clips = root / "speech"
clips.mkdir(parents=True, exist_ok=True)
model = None


def render(line):
    global model
    words = (
        line.replace("BLAKE3", "Blake three")
        .replace("PNG", "P N G")
        .replace("nonce", "nons")
        .replace("Podder", "Podd er")
    )
    path = clips / (hashlib.sha256(words.encode()).hexdigest() + ".wav")
    if not path.exists():
        if model is None:
            model = Kokoro("build/kokoro-v1.0.int8.onnx", "build/voices-v1.0.bin")
        samples, sr = model.create(words, voice="am_michael", speed=1.045, lang="en-us")
        assert sr == 24000
        sf.write(path, samples, sr)
    x, sr = sf.read(path, dtype="float32")
    idx = np.flatnonzero(np.abs(x) > 0.003)
    return x[max(0, idx[0] - 1700) : idx[-1] + 3000]


for edit in ["github", "full"]:
    scenes = []
    waves = []
    pos = 0
    for row in Path("film/lines.txt").read_text().splitlines():
        if edit == "github" and not row.startswith("*"):
            continue
        name, line = row.lstrip("*").split("|")
        voice = render(line)
        start = 0.32
        if name == "intro":
            start = 0.83
        end = start + len(voice) / 24000
        n = max(
            {"intro": 8, "equal": 4.5, "limits": 4.5, "zoom": 6, "curve": 6, "end": 7}.get(name, 0),
            math.ceil((end + 0.55) * 10) / 10,
        )
        waves.append(
            np.pad(voice, (round(start * 24000), round(n * 24000) - len(voice) - round(start * 24000)))
        )
        if not scenes or scenes[-1]["name"] != name:
            scenes.append({"name": name, "start": pos, "cues": []})
        scenes[-1]["cues"].append(
            {"start": round(pos + start, 3), "end": round(pos + end, 3), "text": line}
        )
        pos = round(pos + n, 1)
        scenes[-1]["end"] = pos
    sf.write(root / (edit + ".wav"), np.concatenate(waves), 24000)
    Path("film/" + edit + ".json").write_text(json.dumps(scenes, indent=2, ensure_ascii=False) + "\n")
    print(edit, pos, flush=True)
