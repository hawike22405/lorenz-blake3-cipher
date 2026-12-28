"""Render 30 fps to staging before checking and publishing."""

import os
import subprocess
import sys

from PIL import Image
from shots import paint, wipe
from stage import (
    B,
    F,
    H,
    W,
    background,
    corner,
    cyan,
    data,
    draw,
    ease,
    frame,
    green,
    mono,
    output,
    ramp,
    red,
    silver,
    steel,
    still,
    title,
    white,
)

out = B / "out"
out.mkdir(exist_ok=True)


def master(edit):
    scenes = data(F / (edit + ".json"))
    dest = B / (edit + "-picture.mp4")
    codec = [
        "-c:v",
        "h264_nvenc",
        "-preset",
        "p6",
        "-tune",
        "hq",
        "-rc",
        "vbr",
        "-cq",
        "27",
        "-b:v",
        "0",
        "-bf",
        "3",
        "-rc-lookahead",
        "24",
    ]
    if os.getenv("CPU_ENCODE"):
        codec = ["-c:v", "libx264", "-preset", "fast", "-crf", "18", "-threads", "4"]
    cmd = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        "1920x1080",
        "-framerate",
        "30",
        "-i",
        "-",
        "-filter_threads",
        "3",
        "-vf",
        "vflip,scale=out_color_matrix=bt709,format=yuv420p",
        *codec,
        "-g",
        "300",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        str(dest),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for j, scene in enumerate(scenes):
            s = scene["name"]
            d = scene["end"] - scene["start"]
            print(edit, s, flush=True)
            for i in range(round(d * 30)):
                t = i / 30
                paint(s, t, d, edit == "github")
                if s in ("intro", "zoom", "curve", "population", "limits"):
                    draw(0, 0, W, H, "030506", 1 - ramp(t, 0, 0.32))
                if j == len(scenes) - 1:
                    draw(0, 0, W, H, "030506", ramp(t, d - 0.63, d))
                proc.stdin.write(output())
        proc.stdin.close()
        assert proc.wait() == 0


def preview():
    frames = []
    durations = []
    for j, (name, tag, color) in enumerate(
        [
            ("Original", "405,900 RGB bytes", white),
            ("Encrypted", "Payload bytes", cyan),
            ("Recovered", "Key A   /   Exact match", green),
            ("Rejected", "Key B   /   No output", red),
        ]
    ):
        for i in range(9):
            background(0.3, gain=0.68)
            mono(97, 178, "LORENZ–BLAKE3", 49, steel)
            title(95, 410, name, 126, color, 570, maxw=750)
            title(99, 621, tag, 56, white, 450)
            x, y, w = 874, 220, 957
            if j in (1, 2):
                wipe(x, y, w, ease(i / 8), j - 1, j)
            if j == 0:
                frame(0, x, y, w)
            if j == 3:
                corner(x, y, w, 637, red)
                title(1353, 453, "No image", 99, silver, 490, ramp(i, 0, 4), 0.5)
                mono(1353, 628, "EXIT 1", 38, red, 1, 0.5)
            frames.append(still().resize((960, 540), Image.Resampling.LANCZOS))
            durations.append(80 if i < 8 else 3360)
    palette = Image.new("RGB", (960, 540 * 4))
    for i in range(4):
        palette.paste(frames[9 * i + 8], (0, i * 540))
    pal = palette.quantize(256)
    frames = [i.quantize(palette=pal, dither=0) for i in frames]
    frames[0].save(
        out / "lorenz_blake3_preview.gif",
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=0,
        optimize=True,
        disposal=1,
    )
    background(0.32, gain=1.4)
    frame(0, 931, 181, 935, 0.08)
    frame(1, 931, 181, 935, 0.08, cut=(0.64, 0, 1, 1), border=False)
    mono(87, 189, "IMAGE CIPHER    /    RUST", 34, cyan)
    title(78, 340, "LORENZ", 165, white, 580)
    title(78, 534, "BLAKE3", 165, white, 580)
    title(86, 807, "One image. Two keys.", 60, silver)
    mono(935, 876, "ORIGINAL", 30, steel)
    mono(1824, 876, "PAYLOAD", 30, cyan, 1, 1)
    still().resize((1280, 720), Image.Resampling.LANCZOS).save(
        out / "lorenz_blake3_thumbnail.png", optimize=True
    )


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        if arg == "preview":
            preview()
        else:
            master(arg)
