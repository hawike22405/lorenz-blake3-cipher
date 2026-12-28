import subprocess

from PIL import Image
from shots import paint
from stage import B, output, still

board = Image.new("RGB", (1440, 1215))
proc = subprocess.Popen(
    [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        "1920x1080",
        "-framerate",
        "24",
        "-i",
        "-",
        "-vf",
        "vflip,scale=1280:720,format=yuv420p",
        "-c:v",
        "h264_nvenc",
        "-cq",
        "19",
        str(B / "direction.mp4"),
    ],
    stdin=subprocess.PIPE,
)
for j, s in enumerate(("intro", "zoom", "curve", "encrypt", "accept", "reject")):
    for i in range(64):
        paint(s, i / 8, 8)
        if i == 51:
            board.paste(still().resize((720, 405)), (720 * (j % 2), 405 * (j // 2)))
        proc.stdin.write(output())
proc.stdin.close()
assert proc.wait() == 0
board.save(B / "six.jpg", quality=93)
