"""Build both edits from the same sentence-level narration and sample clock."""

import hashlib
import json
import math
import subprocess
from pathlib import Path
import textwrap

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

# An asterisk selects a cue for the short cut as well.
script = """
*cover|Can we recover every byte of this photograph, and what happens with the wrong key?
origin|The Lorenz–BLAKE3 project grew out of Podder and Deb’s work on rearranging image rows and columns.
origin|Here we follow the decoded bytes through a Rust program that also authenticates the image geometry.
host|This is an edited replay of a recorded terminal session. The revision appears at the top.
host|The Rust command runs on the processor. The laptop’s graphics card plays no part in encryption.
*input|Our test photograph is Chelsea, a public domain image from scikit-image.
input|The file on disk is a compressed PNG. Its digest identifies that specific file.
channels|Decoding gives us red, green and blue samples for each pixel. Here are the three channels separately.
*bytes|Read left to right, one pixel at a time. Each color sample takes one byte.
bytes|Multiplying width by height by three gives the size of the buffer that Rust receives.
orbit|The curved trace comes from a separate run of the project's Lorenz function with a public seed.
orbit|We discard the first thousand steps and plot the next four thousand and ninety-six in the X Z plane.
orbit|Fixed point arithmetic makes the steps repeatable. A complicated trajectory alone cannot supply secret randomness.
stream|During encryption the program derives a private starting value. No state from that run appears here.
stream|Keyed BLAKE3 takes the trajectory bytes, a domain label and an initialization vector to generate a mask.
*encrypt|Here is the recorded encryption command. Key A is a temporary file name.
encrypt|The shell trace shows the dimensions we supplied. The program reports the number of bytes it wrote.
pipeline|This diagram explains the source code. The command only reports completion of the whole operation.
pipeline|First the program masks and substitutes byte values. Then it rearranges their positions.
pipeline|Feedback runs in both directions before a final mixing step and authentication.
*payload|We reshape only the encrypted payload into a color grid to see its byte values.
payload|The preview leaves out the header and the tag. Decryption needs the entire container.
*hist|The photograph favors certain byte values. The payload histogram is much flatter on the same scale.
hist|Each bar counts one of the two hundred and fifty-six possible values across all three channels.
*metrics|Entropy approaches eight bits per byte here. Neighboring samples show little linear correlation.
metrics|We also average the absolute correlations, so opposite signs cannot cancel each other out.
perf|The timing includes launching the command and reading and writing files. Decoding happened earlier.
perf|The memory figure is the child process peak, including startup. These measurements describe one run.
*container|The header leaves the dimensions visible. A keyed tag covers the header and the payload together.
container|The header and tag add a hundred and thirteen bytes, regardless of the raster size.
*decrypt|With key A, authentication succeeds. The program reverses the transformations and writes the raster.
decrypt|The separate verification command checks the tag. Decryption checks it again before releasing any bytes.
*recovery|All four hundred and five thousand nine hundred bytes match. We also checked both raster digests.
digests|Zero mean squared error gives infinite peak signal to noise ratio under the usual convention.
digests|This comparison covers the decoded pixels. It says nothing about reproducing the original compressed file.
*wrong|Now we keep the very same container and switch to key B. Authentication fails.
wrong|The error mentions a tag mismatch or a corrupt container. The process exits with status one.
*compare|The failed command created no output file. The earlier successful recovery stayed intact.
compare|That distinction matters. A rejected request produces no picture to display.
*modified|In a separate local test we change one payload byte in a copy. The original key now fails too.
modified|The file check confirms that this second rejection also released no image.
corpus|Now we switch to historical records for six collections. This is a separate evaluation.
corpus|Most images came from BOSSbase. The selected raw photographs account for most of the decoded bytes.
outcomes|All ten thousand four hundred and seventy-six records report exact raster recovery and three successful rejection checks.
outcomes|For camera files the recovery target was the decoded color image. The original sensor data was outside that test.
archive|These collection means give each image equal weight within its group. The overall mean heavily reflects BOSSbase.
spread|The paired measures describe how often bytes changed and the average size of the change.
spread|The bars show the middle ninety percent of archived observations. A fresh randomness comparison changes the experiment.
*limits|These results document behavior on tested inputs. They do not prove security.
limits|The independent contribution of the Lorenz component remains an open question.
end|The repository includes the terminal evidence, the analysis and instructions for repeating this demonstration.
"""
cues = [
    (s.lstrip("*"), t, s.startswith("*"))
    for s, t in (line.split("|") for line in script.strip().splitlines())
]
rate = 24000
build = Path("build")
voice = None
for folder in [build / "audio", Path("output"), Path("subtitles")]:
    folder.mkdir(exist_ok=True)


def speak(text):
    global voice
    words = (
        text.replace("BLAKE3", "Blake three")
        .replace("–", " ")
        .replace("PNG", "P N G")
        .replace("BOSSbase", "Boss base")
        .replace("scikit-image", "sci kit image")
        .replace("key A", "key ay")
        .replace("Key A", "Key ay")
    )
    wav = build / "audio" / (hashlib.sha256(words.encode()).hexdigest() + ".wav")
    if not wav.exists():
        if voice is None:
            voice = Kokoro(str(build / "kokoro-v1.0.int8.onnx"), str(build / "voices-v1.0.bin"))
        data, sr = voice.create(words, voice="af_heart", speed=1.04, lang="en-us")
        assert sr == rate
        sf.write(wav, data, sr)
    data, sr = sf.read(wav, dtype="float32")
    assert sr == rate
    # Trim only silence, then apply pitch-preserving time compression.
    voiced = np.flatnonzero(abs(data) > 0.002)
    data = data[max(0, voiced[0] - 1200) : voiced[-1] + 2400]
    fmt = ["-f", "f32le", "-ar", str(rate), "-ac", "1"]
    out = subprocess.run(
        ["ffmpeg", "-loglevel", "error", *fmt, "-i", "-", "-af", "atempo=1.12", *fmt, "-"],
        input=data.tobytes(),
        check=True,
        stdout=subprocess.PIPE,
    )
    return np.frombuffer(out.stdout, dtype=np.float32)


def clock(t):
    ms = round(1000 * t)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02}.{ms % 1000:03}"


def edit(name, short):
    slots = []
    start = 0
    parts = []
    subs = []
    transcript = ["# English transcript" if not short else "## Short edition", ""]
    story = ["# Recorded demonstration", "", "| Start | View | Duration |", "|---|---|---|"]
    for scene, text, include in cues:
        if short and not include:
            continue
        audio = speak(text)
        length = math.ceil((len(audio) / rate + (0.43 if short else 0.77)) * 10) / 10
        pad = round(rate * (0.15 if short else 0.27))
        parts.append(np.pad(audio, (pad, round(length * rate) - len(audio) - pad)))
        stop = round(start + length, 1)
        if not slots or slots[-1]["scene"] != scene:
            slots.append(dict(scene=scene, start=start))
        slots[-1]["end"] = stop
        lines = textwrap.wrap(text, width=max(44, math.ceil(len(text) / 2) + 4))
        width = max(44, math.ceil(len(text) / 2) + 4)
        while len(lines) > 2:
            width += 1
            lines = textwrap.wrap(text, width=width)
        subs.append(
            f"{len(subs) + 1}\n{clock(start + 0.1)} --> {clock(stop - 0.06)}\n" + "\n".join(lines) + "\n"
        )
        transcript.append(f"**{clock(start)[3:8]} · {scene}**\n{text}\n")
        start = stop
    for row in slots:
        story.append(
            f"| {clock(row['start'])[3:10]} | {row['scene']} | {row['end'] - row['start']:.1f} s |"
        )
    sf.write(build / (name + ".wav"), np.concatenate(parts), rate)
    (Path("subtitles") / (name + ".json")).write_text(json.dumps(slots, indent=2))
    stem = "lorenz_blake3_" + ("github_" if short else "") + "subtitles"
    import re

    vtt = "\n".join(subs)
    for folder in ["subtitles", "output"]:
        (Path(folder) / (stem + ".srt")).write_text(re.sub(r"(?<=\d)\.(?=\d{3}\b)", ",", vtt))
        (Path(folder) / (stem + ".vtt")).write_text("WEBVTT\n\n" + vtt)
    with open("narration.md", "a" if short else "w") as f:
        f.write("\n".join(transcript) + ("" if short else "\n"))
    if not short:
        Path("storyboard.md").write_text("\n".join(story) + "\n")
    print(name, start, flush=True)


if __name__ == "__main__":
    edit("full", False)
    edit("github", True)
