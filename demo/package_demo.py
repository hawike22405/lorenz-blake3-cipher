"""Package the public capture and hashes for the demo release using an explicit file list."""

from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

out = Path("output")
archive = out / "lorenz_blake3_capture.zip"
with ZipFile(archive, "w", ZIP_DEFLATED) as z:
    for name in ["input.png", "payload.png", "recovered.png", "photo.lrz"]:
        z.write(Path("captures") / name)
files = [archive] + [
    out / f"lorenz_blake3_{name}"
    for name in (
        "full_demo.mp4",
        "github_demo.mp4",
        "thumbnail.png",
        "preview.gif",
        "subtitles.srt",
        "subtitles.vtt",
        "github_subtitles.srt",
        "github_subtitles.vtt",
    )
]
(out / "SHA256SUMS").write_text(
    "".join(f"{sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in files)
)
