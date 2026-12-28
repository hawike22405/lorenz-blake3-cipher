"""Render the captured evidence. Run from demo/ after narrate.py."""

import csv
from functools import lru_cache
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import textwrap

from PIL import Image, ImageDraw, ImageFont, ImageOps
from trajectory import trajectory

B = Path("build")
B.mkdir(exist_ok=True)
O = Path("output")
O.mkdir(exist_ok=True)
A = Path("analytics")
V = Path("verification")
C = Path("captures")
W, H = 1920, 1080
bg = "#081320"
panel = "#102236"
line = "#234056"
ink = "#eff6fc"
dim = "#b0c7da"
cyan = "#56dff5"
amber = "#ffbd60"
green = "#56e6ac"
red = "#ff737d"
blue = "#70a9ff"
colors = [cyan, amber, green]
repo = "github.com/hawike22405/lorenz-blake3-cipher"


def read(path):
    return json.loads(path.read_text())


m, host, auth, rec, perf = [
    read(V / (s + ".json"))
    for s in (
        "experiment_manifest",
        "host",
        "authentication_results",
        "recovery_results",
        "performance_results",
    )
]
ev = read(C / "events.json")
stats = read(A / "statistics.json")
archive = read(A / "archive.json")
rev = m["revision"]
imgs = [Image.open(C / (s + ".png")).convert("RGB") for s in ("input", "payload", "recovered")]
blob = (C / "photo.lrz").read_bytes()
assert (
    hashlib.sha256(blob).hexdigest()
    == m["container_sha256"]
    == auth["wrong"]["container_sha256"]
    == auth["accepted"]["container_sha256"]
)
assert auth["modified"]["container_sha256"] != m["container_sha256"]
assert imgs[1].tobytes() == blob[81:-32] and imgs[0].tobytes() == imgs[2].tobytes()
assert rec["equal"] and all(
    auth[k]["exit"] == 1 and auth[k]["prior_recovery_intact"] and not auth[k]["output_created"]
    for k in ("wrong", "modified")
)
assert all(len(img.tobytes()) == 405900 for img in imgs) and m["source"] == "chelsea.png"
assert all("".join(c for t, c in event["pty"]) == event["output"] for event in ev.values())
orbit = trajectory(rev)
groups = ["BOSSbase", "BURSTbase", "Aerials", "Miscellaneous", "Sequences", "Textures", "all"]
coverage = {(r["group"], r["mode"]): r for r in archive["coverage"]}
tot = coverage["all", "all"]
dist = {(r["group"], r["metric"]): r for r in archive["distributions"]}
median = next(
    float(r["median"])
    for r in csv.DictReader(open("../research/archive/timing.csv"))
    if r["group"] == r["mode"] == "all" and r["metric"] == "total_s"
)
labels = ["Decoded raster", "Payload preview", "Recovered raster"]


@lru_cache(None)
def font(size, bold, mono):
    if mono:
        return ImageFont.truetype(
            os.getenv("MONO_FONT", "/usr/share/fonts/TTF/JetBrainsMonoNerdFont-Regular.ttf"), size
        )
    f = ImageFont.truetype(os.getenv("INTER_FONT", "/usr/share/fonts/inter/InterVariable.ttf"), size)
    f.set_variation_by_axes([20, 700 if bold else 480])
    return f


def txt(x, y, s, size=38, c=ink, bold=False, mono=False, limit=None):
    s = str(s)
    limit = limit or W - 70 - x
    f = font(size, bold, mono)
    if f.getlength(s) > limit:
        size = int(size * limit / f.getlength(s))
        f = font(size, bold, mono)
    assert size >= 20, (s, size)
    draw.text((x, y), s, font=f, fill=c, anchor="lt")


def mono(x, y, s, size=30, c=dim, limit=None):
    txt(x, y, s, size, c, False, True, limit)


def box(x, y, w, h, fill=panel, edge=line):
    draw.rounded_rectangle((x, y, x + w, y + h), radius=18, fill=fill, outline=edge, width=2)


def rule(x, y, w, c=line, height=2):
    draw.rectangle((x, y, x + w - 1, y + height - 1), fill=c)


def picture(img, x, y, w, h=None, nearest=False):
    h = h or round(w * img.height / img.width)
    tile = ImageOps.fit(
        img, (w, h), method=Image.Resampling.NEAREST if nearest else Image.Resampling.LANCZOS
    )
    canvas.paste(tile, (x, y))


def top(section, title, accent=cyan):
    rule(88, 61, 34, accent, 29)
    txt(144, 56, "LORENZ–BLAKE3", 34, ink, True)
    mono(490, 61, section.upper(), 27, accent, 745)
    mono(1285, 61, f"{m['format']}   /   git {rev[:8]}", 27, dim)
    rule(88, 122, 1744)
    txt(85, 164, title, 68, ink, True, limit=1745)


def note(s, c=dim):
    rule(88, 853, 1744)
    txt(90, 882, s, 33, c, limit=1740)


def pairs(x, y, rows, w=820, step=94):
    for i, (k, v) in enumerate(rows):
        j = y + i * step
        txt(x, j, k, 33, dim, limit=w * 0.40)
        mono(x + int(w * 0.43), j, v, 34, ink, w * 0.57)
        rule(x, j + int(step * 0.68), w)


def histogram(x, y, w, h, values, maxval, color):
    for j in range(5):
        rule(x, y + round(h * j / 4), w, line)
    for i, v in enumerate(values):
        a = x + int(w * i / 256)
        b = x + int(w * (i + 1) / 256)
        if v:
            draw.rectangle((a, y + h - round(h * v / maxval), b - 1, y + h), fill=color)
    mono(x, y + h + 14, "0", 24)
    mono(x + w // 2 - 38, y + h + 14, "128", 24)
    mono(x + w - 44, y + h + 14, "255", 24)


def triptych(phase):
    for j in range(3):
        x = 88 + 590 * j
        col = colors[j]
        pending = j == 2 and phase != "recovery"
        fail = phase in ("wrong", "modified")
        if pending:
            col = red if fail else dim
        mono(x, 284, ("0" + str(j + 1) + "   " + ("Output" if pending else labels[j])).upper(), 29, col)
        if not pending:
            picture(imgs[j], x, 340, 558, 371, j == 1)
        else:
            box(x, 340, 558, 371, panel, col)
            txt(x + 37, 461, "Rejected" if fail else "Awaiting key", 52, col, True)
            txt(x + 37, 557, "No output image" if fail else "Authentication required", 34, dim)
        mono(
            x,
            761,
            ("Exit 1  /  no file" if fail else "No decryption yet")
            if pending
            else f"{m['raster_bytes']:,} B   /   451 × 300",
            29,
            col,
        )


def terminal(names, t, slow, x=88, y=279, w=1744):
    box(x, y, w, 421, "#040c16")
    mono(x + 35, y + 26, f"PTY   /   {slow}× slower   /   held after exit", 25, cyan)
    ypos = y + 83
    for k in names:
        r = ev[k]
        elapsed = (t - 0.1) / slow + ev[names[0]]["offset_s"] - r["offset_s"]
        if elapsed < 0:
            return False
        for s in "".join(c for u, c in r["pty"] if u <= elapsed).splitlines():
            for row in textwrap.wrap(s, width=88, break_on_hyphens=False):
                mono(
                    x + 35,
                    ypos,
                    row,
                    31,
                    red if row.startswith("error:") else (ink if s.startswith("+") else cyan),
                    w - 70,
                )
                ypos += 49
        if elapsed < r["elapsed_s"]:
            return False
        mono(x + 35, ypos, f"[exit {r['exit']}, {r['elapsed_s']:.6f} s]", 29, red if r["exit"] else dim)
        ypos += 58
    return True


commands = {
    "host": ["version"],
    "encrypt": ["encrypt"],
    "decrypt": ["verify", "decrypt"],
    "wrong": ["wrong", "wrong_absence"],
    "modified": ["modified", "modified_absence"],
}


def frame(scene, t=100, p=1, slow=50):
    global canvas, draw
    canvas = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(canvas)
    if scene in ("cover", "thumb", "end"):
        thumb = scene == "thumb"
        for i, x in enumerate((88, 675, 1262)):
            picture(imgs[i], x, 100, 570, 379, i == 1)
            rule(x, 479, 570, colors[i], 6)
            mono(x, 514, labels[i].upper(), 30, colors[i])
        txt(82, 601, "LORENZ–BLAKE3", 113, ink, True)
        txt(
            90,
            755,
            "Authenticated image encryption   /   Research prototype"
            if scene != "end"
            else "Image Cipher    /    Research   •   Implementation   •   Reproducibility",
            48,
            cyan,
            True,
        )
        mono(90, 863, repo, 36, ink)
        if thumb:
            mono(90, 953, f"EXACT RECOVERY    /    WRONG KEY REJECTED    /    {rev[:8]}", 35, green)
        if scene == "end":
            txt(
                90,
                928,
                "Project contributors    Sayan Pal  ·  Sanju Ghorai                 Mentor    Bhabna De",
                31,
                dim,
            )
    elif scene == "origin":
        top("Research question", "What should survive the round trip?")
        picture(imgs[0], 90, 288, 751)
        txt(909, 299, "Starting point", 39, amber, True)
        txt(909, 375, "Podder and Deb  ·  2024", 42, ink, True)
        txt(909, 442, "Row–column indexing and split–join operations", 35, dim)
        rule(910, 534, 885)
        txt(909, 592, "This implementation", 39, cyan, True)
        txt(909, 666, "Preserve every decoded sample.", 40, ink, True)
        txt(909, 731, "Authenticate the geometry and payload.", 38, ink)
        note("D. Podder and S. Deb   /   Springer, 2024   /   DOI 10.1007/978-981-97-0641-9_32")
    elif scene == "host":
        top("Execution environment", "Rust CLI   /   CPU execution")
        pairs(
            90,
            294,
            [
                ("Processor", host["cpu"]),
                ("System RAM", f"{host['ram_gib']:.2f} GiB"),
                ("System", host["os"]),
                ("Compiler", m["rustc"].split(" (")[0]),
            ],
            780,
            102,
        )
        terminal(commands[scene], t, slow, 925, 277, 905)
        txt(90, 765, host["gpu"] + "   ·   idle for the cipher", 36, dim)
        note("Edited terminal replay   /   Original timings in seconds   /   No CUDA processing")
    elif scene == "input":
        top("Source image", "Meet Chelsea")
        picture(imgs[0], 88, 274, 834)
        pairs(
            997,
            297,
            [
                ("File", m["source"]),
                ("Geometry", "451 × 300 px"),
                ("Samples", "RGB  /  3 × 8 bits"),
                ("PNG size", f"{m['source_bytes']:,} B"),
                ("Decoded size", f"{m['raster_bytes']:,} B"),
            ],
            810,
            83,
        )
        mono(997, 741, "FILE SHA-256", 24, cyan)
        mono(997, 784, m["source_sha256"][:32] + "…", 29, ink)
        note("Stefan van der Walt   /   scikit-image sample collection   /   CC0")
    elif scene == "channels":
        top("Decoding", "One byte per color channel")
        for j, ch in enumerate(imgs[0].split()):
            x = 88 + j * 590
            col = [red, green, blue][j]
            mono(x, 282, ["RED", "GREEN", "BLUE"][j], 28, col)
            picture(ch.convert("RGB"), x, 340, 558)
            histogram(
                x, 719, 558, 78, stats["input"]["rgb"][j], max(map(max, stats["input"]["rgb"])), col
            )
        note(
            "Brighter pixels have higher sample values. Each plot counts the 135,300 samples in one channel."
        )
    elif scene == "bytes":
        top("Raster layout", "451 × 300 × 3  =  405,900 bytes")
        picture(imgs[0], 88, 289, 760)
        mono(919, 293, "FIRST 18 BYTES    /    DECIMAL", 29, cyan)
        for i in range(6):
            rgb = imgs[0].getpixel((i, 0))
            y = 362 + 76 * i
            draw.rectangle((920, y, 978, y + 53), fill=rgb)
            mono(1015, y + 10, f"pixel {i}", 29)
            for j, v in enumerate(rgb):
                mono(1245 + j * 184, y + 9, "RGB"[j] + f" {v:3}", 33, [red, green, blue][j])
        note(
            "Selected samples from row zero   /   RGB triplets in row order   /   One contiguous buffer"
        )
    elif scene == "orbit":
        top("Public calculation", "Fixed-point Lorenz trajectory", amber)
        box(88, 272, 1010, 552)

        def coord(a, b):
            return (590 + 20 * a, 774 - 9 * b)

        for a in (-20, -10, 0, 10, 20):
            x, y = coord(a, 0)
            draw.line((x, 292, x, 774), line, 2)
            mono(x - 14, 785, str(a), 22)
        for b in range(0, 51, 10):
            x, y = coord(-20, b)
            rule(x, y, 800)
            mono(130, y - 9, str(b), 22)
        mono(1020, 769, "x", 26, cyan)
        mono(130, 287, "z", 26, cyan)
        stop = max(2, min(4096, int(4096 * p * 1.09)))
        pts = [coord(*v) for v in orbit[:stop]]
        draw.line(pts, cyan, 2)
        x, y = pts[-1]
        draw.ellipse((x - 7, y - 7, x + 7, y + 7), fill=amber)
        pairs(
            1157,
            312,
            [
                ("Public seed", "7"),
                ("Format", "Q32.32"),
                ("Method", "Euler"),
                ("Discarded", "1,000 steps"),
                ("Plotted", f"{stop:,} / 4,096"),
            ],
            658,
            96,
        )
        note(
            "Separate Rust run   /   σ = 10     ρ = 28     β = 8/3     Δt = 42949673 / 2³²   /   No session state",
            amber,
        )
    elif scene in ("stream", "pipeline"):
        stream = scene == "stream"
        top(
            "Source walkthrough",
            "From trajectory to byte mask" if stream else "How the Rust code transforms a raster",
            amber,
        )
        rows = (
            [
                ("Generate", "Fresh nonce and initialization vector (IV)"),
                ("Derive", "Separate keys and a schedule seed"),
                ("Iterate", "Serialize 4,096 retained x values in little-endian order"),
                ("Expand", "Keyed BLAKE3 XOF over a label, the IV and trajectory bytes"),
            ]
            if stream
            else [
                ("Change values", "XOR mask, then keyed substitution"),
                ("Move bytes", "Fisher–Yates permutation of byte positions"),
                ("Apply feedback", "Forward pass, then backward pass"),
                ("Finish", "XOR with repeating IV, then authenticate header and payload"),
            ]
        )
        for i, (a, b) in enumerate(rows):
            y = 283 + 137 * i
            col = amber if i == min(3, int(p * 4)) else dim
            box(88, y, 1744, 113, panel, col if col == amber else line)
            mono(122, y + 41, f"0{i + 1}", 32, col)
            txt(225, y + 36, a, 38, col, True)
            txt(638, y + 41, b, 35, ink, limit=1155)
        note(
            "Explanatory sequence from code/src/cipher.rs   /   Internal stage timings unavailable",
            amber,
        )
    elif scene in commands:
        title, caption, foot = {
            "encrypt": (
                "Encrypt the decoded raster",
                "Container written",
                "Key A and key B are disposable file names. Their contents stay private.",
            ),
            "decrypt": (
                "Verify, then decrypt with key A",
                "Authentication accepted",
                "The tag is checked before the inverse transformations and raster output.",
            ),
            "wrong": (
                "Same container, different key",
                "Authentication rejected",
                "wrong.rgb absent   /   Previously recovered out.rgb unchanged",
            ),
            "modified": (
                "Controlled integrity test   /   copy.lrz",
                "Authentication rejected",
                "One payload byte changed on a copy   /   copy.rgb absent   /   Original recovery intact",
            ),
        }[scene]
        top("Recorded commands", title)
        done = terminal(commands[scene], t, slow)
        if done:
            fail = scene in ("wrong", "modified")
            color = red if fail else (green if scene == "decrypt" else cyan)
            txt(90, 755, caption, 49, color, True)
            if fail:
                mono(1010, 766, "EXIT 1   /   NO IMAGE RELEASED", 34, red)
            else:
                k = perf[scene]
                mono(1115, 766, f"{k['seconds'] * 1000:.3f} ms   /   {k['MB_s']:.2f} MB/s", 34, ink)
            note(foot)
    elif scene in ("recovery", "payload"):
        ok = scene == "recovery"
        top(
            "Raster check" if ok else "Container contents",
            "Exact raster recovery verified" if ok else "The payload as an RGB grid",
            green if ok else cyan,
        )
        triptych(scene)
        note(
            f"{rec['unequal_bytes']} unequal bytes   /   MSE = 0   /   PSNR = ∞   /   SHA-256 digests match"
            if ok
            else "This preview omits the header and tag. Only photo.lrz contains the complete encrypted message.",
            green if ok else dim,
        )
    elif scene == "hist":
        top("Single image   /   byte counts", "Which byte values occur most often?")
        for i, (k, x) in enumerate([("input", 88), ("payload", 986)]):
            mono(x, 301, labels[i].upper(), 29, colors[i])
            histogram(x, 385, 842, 294, stats[k]["histogram"], 4000, colors[i])
            mono(x, 764, f"Entropy   {stats[k]['entropy']:.6f} bits / byte", 32, ink)
        note("Both panels   /   256 bins   /   0 to 4,000 samples per bin   /   RGB channels pooled")
    elif scene == "metrics":
        top("Single image   /   adjacent pixels", "How closely do neighbors vary together?")
        for x, s, col in [
            (94, "Pearson correlation", dim),
            (818, "Input", cyan),
            (1333, "Payload", amber),
        ]:
            txt(x, 294, s, 38, col, True)
        for i, label in enumerate(
            ["Horizontal", "Vertical", "Diagonal  ↘", "Mean absolute correlation"]
        ):
            y = 384 + 103 * i
            rule(88, y - 25, 1744)
            txt(94, y, label, 39)
            for x, k, col in [(818, "input", cyan), (1333, "payload", amber)]:
                v = stats[k]["signed"][i] if i < 3 else stats[k]["mean_absolute"]
                mono(x, y, f"{v:+.6f}", 39, col)
        note(
            "Signed rows average three channels. The last row averages the magnitudes of all nine correlations."
        )
    elif scene == "perf":
        top("Single image   /   CPU", "How long did encryption take?")
        r = perf["encrypt"]
        pairs(
            90,
            304,
            [
                ("Wall time", f"{1000 * r['seconds']:.3f} ms"),
                ("Throughput", f"{r['MB_s']:.2f} MB/s"),
                ("CPU use", f"{r['cpu_percent']:.1f}% of one core"),
                ("Peak RSS", f"{r['peak_rss_kib'] / 1024:.2f} MiB"),
            ],
            776,
            121,
        )
        box(950, 281, 880, 518)
        mono(998, 330, "RECORDED ELAPSED TIME", 29, cyan)
        for i, k in enumerate(["encrypt", "verify"]):
            y = 416 + 150 * i
            v = ev[k]["elapsed_s"] * 1000
            txt(998, y, k, 35, ink, True)
            mono(1498, y, f"{v:.3f} ms", 31)
            rule(998, y + 66, 756, line, 21)
            rule(
                998,
                y + 66,
                max(1, int(756 * v / max(ev[s]["elapsed_s"] * 1000 for s in ("encrypt", "verify")))),
                cyan,
                21,
            )
        note(
            "One invocation per command   /   Includes process launch and I/O   /   MB = 1,000,000 bytes"
        )
    elif scene == "container":
        top("Container format", "Inside photo.lrz")
        for x, w, label, value, col in [
            (88, 467, "Public header", "81 B", cyan),
            (570, 930, "Encrypted payload", f"{m['raster_bytes']:,} B", amber),
            (1515, 317, "Tag", "32 B", green),
        ]:
            box(x, 294, w, 161, panel, col)
            txt(x + 33, 328, label, 34, col, True)
            mono(x + 33, 390, value, 34, ink)
        mono(90, 489, "KEYED BLAKE3 COVERS THE HEADER AND PAYLOAD", 28, green)
        rule(90, 536, 1410, green, 4)
        txt(90, 594, "Header fields in serialization order", 37, ink, True)
        mono(
            90,
            665,
            "Magic 8 B    Width 4 B    Height 4 B    Channels 1 B    Nonce 32 B    IV 32 B",
            33,
            dim,
        )
        txt(
            90,
            762,
            f"{m['container_bytes']:,} bytes total     /     {m['overhead']} bytes overhead",
            44,
            cyan,
            True,
        )
        note(
            "Lengths shown in bytes   /   Blocks drawn for legibility   /   Public dimensions use little-endian u32"
        )
    elif scene == "digests":
        top("Independent comparison", "Same pixels, same SHA-256", green)
        for i, k in enumerate(("original_sha256", "recovered_sha256")):
            y = 285 + 146 * i
            mono(90, y, ("ORIGINAL" if i == 0 else "RECOVERED") + "   /   RAW RGB", 27, colors[i * 2])
            mono(90, y + 50, rec[k], 39, ink)
        for x, k, col in [(90, "input", cyan), (985, "recovered", green)]:
            histogram(x, 580, 840, 166, stats[k]["histogram"], 4000, col)
        note(
            "Identical raw-byte histograms   /   File metadata and PNG compression are outside this comparison."
        )
    elif scene == "compare":
        top("Authentication check", "One container, two outcomes")
        for x, col, k, label, rows in [
            (
                88,
                green,
                "accepted",
                "Key A",
                ["Authentication accepted", "Raster written to out.rgb", "All 405,900 bytes match"],
            ),
            (
                982,
                red,
                "wrong",
                "Key B",
                ["Authentication rejected", "No wrong.rgb created", "Earlier recovery unchanged"],
            ),
        ]:
            box(x, 286, 848, 509, panel, col)
            txt(x + 45, 343, label, 56, col, True)
            mono(x + 592, 364, f"EXIT {auth[k]['exit']}", 32, col)
            rule(x + 45, 452, 755)
            for i, s in enumerate(rows):
                txt(x + 45, 504 + i * 88, s, 41, ink)
        note(
            "Identical photo.lrz in both requests    /    SHA-256    " + m["container_sha256"][:24] + "…"
        )
    elif scene == "corpus":
        top("Historical archive   /   six collections", f"{int(tot['images']):,} image records", amber)
        for i, g in enumerate(groups[:-1]):
            r = coverage[g, "all"]
            y = 286 + 90 * i
            txt(90, y, ("BURSTbase · DNG subset" if i == 1 else "USC-SIPI " + g if i > 1 else g), 35)
            mono(590, y, f"{int(r['images']):>6,}", 34, cyan)
            mono(1137, y, f"{int(r['bytes']) / 1e9:>7.4f} GB", 33, amber)
            for x, k, col in [(758, "images", cyan), (1390, "bytes", amber)]:
                rule(x, y + 10, 350, line, 17)
                rule(x, y + 10, max(1, round(350 * int(r[k]) / int(tot[k]))), col, 17)
        note(
            f"{int(coverage['all', 'L']['images']):,} grayscale   /   {int(coverage['all', 'RGB']['images']):,} RGB   /   {int(tot['bytes']):,} decoded bytes   /   Bars show shares of images and bytes."
        )
    elif scene == "outcomes":
        top("Historical archive   /   recorded flags", "Recovery and rejection counts", amber)
        for i, (k, s) in enumerate(
            [
                ("exact_recovery", "Exact raster equality"),
                ("wrong_key_rejected", "Wrong key rejected"),
                ("payload_tamper_rejected", "Payload change rejected"),
                ("tag_tamper_rejected", "Tag change rejected"),
                ("failed", "Processing failures"),
            ]
        ):
            y = 290 + i * 106
            txt(90, y, s, 41)
            mono(840, y, f"{int(tot[k]):>6,} / {int(tot['images']):,}", 38, green if i < 4 else ink)
            rule(1260, y + 11, 555, line, 22)
            if int(tot[k]):
                rule(1260, y + 11, round(555 * int(tot[k]) / int(tot["images"])), green, 22)
        note(
            f"Historical hybrid evaluation   /   Median total time per image {median * 1000:.1f} ms   /   Includes decoding and checks"
        )
    elif scene == "archive":
        top("Historical archive   /   per-image means", "Results by collection", amber)
        xs = [90, 532, 885, 1205, 1528]
        keys = ["entropy_cipher", "npcr_controlled", "uaci_controlled", "corr_h_cipher"]
        for x, label in zip(xs, ["Collection", "Bits / byte", "NPCR %", "UACI %", "Horiz. r"]):
            txt(x, 279, label, 33, dim, True)
        for i, g in enumerate(groups):
            y = 351 + i * 71
            rule(88, y - 18, 1744)
            txt(xs[0], y, g if i < 6 else "All images", 33, ink, True)
            for j, k in enumerate(keys):
                v = float(dist[g, k]["mean"])
                mono(
                    xs[j + 1],
                    y,
                    f"{v:.6f}" if j != 3 else f"{v:+.7f}",
                    32,
                    cyan if j in (0, 3) else amber,
                )
        note(
            "Paired values use the controlled protocol. The final column averages signed horizontal correlations."
        )
    elif scene == "spread":
        top("Historical archive   /   image percentiles", "How widely do the values vary?", amber)
        for i, (k, label) in enumerate(
            [
                ("entropy_cipher", "Entropy  /  bits per byte"),
                ("npcr_controlled", "Controlled NPCR  /  % changed"),
                ("uaci_controlled", "Controlled UACI  /  % intensity difference"),
            ]
        ):
            r = dist["all", k]
            y = 280 + i * 184
            txt(90, y, label, 36, ink, True)
            lo, med, hi = [float(r[s]) for s in ("p05", "median", "p95")]
            xpos = 920 + int(849 * (med - lo) / (hi - lo))
            rule(920, y + 14, 850, cyan, 7)
            draw.rectangle((xpos - 4, y - 4, xpos + 4, y + 39), fill=amber)
            mono(90, y + 71, f"Minimum  {float(r['minimum']):.6f}", 30, dim)
            for x, v, c in [(920, lo, cyan), (1235, med, amber), (1570, hi, cyan)]:
                mono(x, y + 71, f"{v:.6f}", 30, c)
        note(
            "Each bar spans its own 5th to 95th percentile. Amber marks the median. Fresh-randomness trials excluded."
        )
    elif scene == "limits":
        top("Interpretation", "What the evidence supports")
        for x, col, k, rows in [
            (
                88,
                cyan,
                "Observed",
                [
                    "Exact decoded raster recovery",
                    "Rejection in two local checks",
                    "Measured byte distributions",
                ],
            ),
            (
                982,
                amber,
                "Still open",
                [
                    "Independent benefit of Lorenz",
                    "General security guarantees",
                    "Superiority over other designs",
                ],
            ),
        ]:
            box(x, 288, 848, 474)
            txt(x + 40, 339, k, 50, col, True)
            for i, s in enumerate(rows):
                txt(x + 40, 460 + i * 90, s, 39)
        note(
            "Experimental construction   /   Functional checks and statistical observations cannot prove security."
        )
    else:
        raise ValueError(scene)
    return canvas


def review():
    scenes = [s["scene"] for s in read(Path("subtitles/full.json"))] + ["thumb"]
    sheet = Image.new("RGB", (1440, 270 * math.ceil(len(scenes) / 3)), "#404040")
    for i, scene in enumerate(scenes):
        image = frame(scene)
        sheet.paste(image.resize((478, 269)), ((i % 3) * 480, (i // 3) * 270))
        if scene in [
            "hist",
            "metrics",
            "digests",
            "corpus",
            "spread",
            "archive",
            "perf",
            "compare",
            "orbit",
            "channels",
        ]:
            image.save(A / (scene + ".png"))
    sheet.save(B / "review.jpg", quality=92)


if __name__ == "__main__" and "review" in sys.argv:
    review()


def dashboard(scene, t, slow):
    global canvas, draw
    canvas = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(canvas)
    title = {
        "encrypt": "Encrypt  /  key A",
        "decrypt": "Decrypt  /  key A",
        "wrong": "Wrong key  /  key B",
        "modified": "Modified copy  /  key A",
    }[scene]
    top("Recorded CLI", title)
    names = commands[scene]
    # Reconstruct the recorded event boundaries on the presentation clock.
    last = ev[names[-1]]
    done = (t - 0.1) / slow >= last["offset_s"] - ev[names[0]]["offset_s"] + last["elapsed_s"]
    for j, x in enumerate((88, 680, 1272)):
        show = (
            j == 0 or j == 1 and (scene != "encrypt" or done) or j == 2 and scene == "decrypt" and done
        )
        fail = scene in ("wrong", "modified") and done
        if show:
            picture(imgs[j], x, 296, 270, 180, j == 1)
            mono(x + 293, 289, ["INPUT", "PAYLOAD", "OUTPUT"][j], 27, colors[j])
            val = stats[["input", "payload", "recovered"][j]]
            mono(x + 293, 337, f"{val['entropy']:.4f} b/B", 25, ink)
            histogram(x + 293, 388, 256, 68, val["histogram"], 4000, colors[j])
        else:
            box(x, 279, 549, 220, panel, red if fail else line)
            txt(
                x + 34,
                332,
                "Rejected" if fail else ("Output" if j == 2 else "Payload"),
                41,
                red if fail else dim,
                True,
            )
            txt(x + 34, 415, "No image released" if fail else "Awaiting result", 32, dim)
    terminal(names, t, slow, 88, 525)
    if done:
        if scene in perf:
            k = perf[scene]
            mono(
                813,
                552,
                f"{k['seconds'] * 1000:.3f} ms    {k['MB_s']:.2f} MB/s    "
                + ("ACCEPTED" if scene == "decrypt" else "406,013 B"),
                26,
                green if scene == "decrypt" else cyan,
            )
        else:
            mono(885, 552, "EXIT 1   /   NO OUTPUT FILE CREATED", 26, red)
    return canvas


def keyframes(name):
    fps = 60 if name == "full" else 30
    slow = 50 if name == "full" else 25
    slots = read(Path("subtitles") / (name + ".json"))
    cache = B / name
    cache.mkdir(exist_ok=True)
    lines = ["ffconcat version 1.0"]
    idx = 0
    for cue in slots:
        scene = cue["scene"]
        n = round((cue["end"] - cue["start"]) * fps)
        changes = {0, n}
        if scene == "orbit":
            changes.update(range(0, n, 4))
        if scene in ("stream", "pipeline"):
            changes.update(math.ceil(n * i / 4) for i in range(1, 4))
        if scene in commands:
            names = commands[scene]
            for k in names:
                e = ev[k]
                for sec in [u for u, c in e["pty"]] + [e["elapsed_s"]]:
                    point = math.ceil(
                        fps * (0.1 + slow * (e["offset_s"] - ev[names[0]]["offset_s"] + sec))
                    )
                    if point >= n:
                        raise ValueError("Capture too long for edit. Adjust the labeled playback scale.")
                    changes.add(point)
        seq = sorted(changes)
        for i, j in zip(seq, seq[1:]):
            if scene in commands and name == "github":
                im = dashboard(scene, i / fps, slow)
            else:
                im = frame(scene, i / fps, i / n, slow)
            path = cache / f"{idx:04}.png"
            im.save(path, compress_level=1)
            lines.extend(
                [
                    f"file '{name}/{path.name}'",
                    f"option framerate {fps}",
                    f"duration {(j - i) / fps:.9f}",
                ]
            )
            idx += 1
    lines.extend(lines[-3:-1])
    (B / (name + ".ffconcat")).write_text("\n".join(lines) + "\n")
    return fps, slots[-1]["end"]


def encode(name):
    fps, seconds = keyframes(name)
    sub = "lorenz_blake3_" + ("github_" if name == "github" else "") + "subtitles.srt"
    threads = ["-threads", "4"]
    codec = (
        ["-c:v", "h264_nvenc", "-preset", "p4", "-rc", "vbr", "-cq", "19", "-b:v", "0"]
        if os.getenv("NVENC")
        else ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", *threads]
    )
    # Frame repeats hold genuine results while the commentary continues.
    subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-safe",
            "0",
            "-i",
            str(B / (name + ".ffconcat")),
            "-i",
            str(B / (name + ".wav")),
            "-i",
            str(O / sub),
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-map",
            "2:s",
            "-vf",
            f"fps={fps},format=yuv420p",
            "-t",
            str(seconds),
            *codec,
            "-g",
            str(6 * fps),
            "-c:a",
            "aac",
            "-b:a",
            "112k",
            "-af",
            "loudnorm=I=-16:TP=-1.5:LRA=9",
            "-ar",
            "48000",
            "-c:s",
            "mov_text",
            "-metadata:s:s:0",
            "language=eng",
            "-metadata:s:a:0",
            "language=eng",
            "-metadata",
            "title=Lorenz–BLAKE3 Image Cipher • " + name + " • " + rev[:8],
            "-movflags",
            "+faststart",
            str(O / ("lorenz_blake3_" + name + "_demo.mp4")),
        ],
        check=True,
    )
    print(name, seconds, flush=True)


def preview():
    frame("thumb").resize((1280, 720), Image.Resampling.LANCZOS).save(
        O / "lorenz_blake3_thumbnail.png", optimize=True
    )
    frames = []
    for title, phase, foot, col in [
        (
            "Encrypt the decoded image",
            "payload",
            "451 × 300 RGB     /     405,900 bytes     /     113 B overhead",
            cyan,
        ),
        (
            "Key A   /   Authentication accepted",
            "recovery",
            "Exact recovery verified     /     0 unequal bytes     /     Exit 0",
            green,
        ),
        (
            "Key B   /   Authentication rejected",
            "wrong",
            "Same container     /     No output file created     /     Exit 1",
            red,
        ),
        (
            "Modified copy   /   Rejected",
            "modified",
            "Key A     /     No output file created     /     Exit 1",
            red,
        ),
    ]:
        im = frame("payload")
        draw.rectangle((0, 0, W, H), fill=bg)
        top("Recorded outcomes", title, col)
        triptych(phase)
        note(foot, col)
        frames.append(im.resize((960, 540), Image.Resampling.LANCZOS))
    frames[0].save(
        O / "lorenz_blake3_preview.gif",
        save_all=True,
        append_images=frames[1:],
        duration=[3700, 4300, 4300, 3700],
        loop=0,
        optimize=True,
        disposal=1,
    )


if __name__ == "__main__":
    if "preview" in sys.argv:
        preview()
    for name in ("github", "full"):
        if name in sys.argv:
            encode(name)
