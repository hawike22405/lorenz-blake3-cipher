import math
import textwrap
from functools import lru_cache

from PIL import Image, ImageDraw
from stage import (
    arc,
    background,
    black,
    corner,
    cyan,
    draw,
    ev,
    frame,
    green,
    grey,
    ims,
    line,
    manifest,
    mix,
    mono,
    orbit,
    perf,
    photo,
    ramp,
    rec,
    red,
    silver,
    stats,
    steel,
    texture,
    title,
    white,
)


def hdr(s, t, pale=False):
    a = ramp(t, 0, 0.55)
    mono(104, 77, s.upper(), 28, grey if pale else cyan, a)
    mono(
        1816,
        77,
        "LRZIMG02    /    b3f3ae85" if not pale else "ARCHIVE    /    10,476 IMAGES",
        26,
        grey if pale else steel,
        a,
        1,
    )


def wipe(x, y, w, p, one=0, two=1):
    frame(one, x, y, w)
    frame(two, x, y, w, cut=(0, 0, p, 1), border=False)
    if 0.001 < p < 0.999:
        draw(x + w * p - 2, y - 24, 4, w * 300 / 451 + 48, white)


def zoom(t, p):
    # Magnify around the center of pixel (145,102).
    k = ramp(p, 0.06, 0.74)
    w = 1.28 * (0.022**k)
    x = mix(0.5, 145.5 / 451, k)
    y = mix(0.5, 102.5 / 300, k)
    draw(0, 0, 1920, 1080, tx=ims[0], kind=3, opts=(x, y, w, w * 451 / 300 * 9 / 16))
    g = 1920 / 451 / w
    corner(960 - g / 2, 540 - g / 2, g, g, white, ramp(p, 0.4, 0.7))
    a = ramp(p, 0.71, 0.85)
    draw(70, 741, 890, 191, black, 0.95 * a)
    mono(112, 776, "PIXEL    (145, 102)     /     ZERO-BASED", 27, steel, a)
    title(110, 846, "R 158      G 123      B 65", 52, white, 540, a)


def trace(keys, t, x, y, slow=65, sz=29, width=90, limit=1650):
    # Each PTY chunk appears only after its recorded offset on the slowed clock.
    for name in keys:
        e = ev[name]
        at = (t - 0.25) / slow + ev[keys[0]]["offset_s"] - e["offset_s"]
        if at < 0:
            return False
        for line_ in "".join(c for u, c in e["pty"] if u <= at).splitlines():
            for part in textwrap.wrap(line_, width, break_on_hyphens=False):
                mono(
                    x,
                    y,
                    part,
                    sz,
                    white if line_.startswith("+") else (red if line_.startswith("error") else cyan),
                    maxw=limit,
                )
                y += sz + 13
        if at < e["elapsed_s"]:
            return False
        mono(x, y, f"[exit {e['exit']}, {e['elapsed_s']:.6f} s]", sz, steel)
        y += sz + 24
    return True


def execute(s, t, p):
    enc = s == "encrypt"
    ok = s == "accept"
    k = "decrypt" if ok else "modified" if s == "tamper" else "wrong" if s == "reject" else s
    keys = [k] if enc or ok else [k, k + "_absence"]
    slow = 65 if enc or ok else 210
    hdr(f"Rust CLI    /    {slow}× slower    /    hold after exit", t)
    main = {
        "accept": "Correct key",
        "reject": "Incorrect key",
        "tamper": "Modified copy",
        "encrypt": "Encryption",
    }[s]
    title(104, 177, main, 84, white, 550)
    mono(
        106,
        314,
        {
            "accept": "photo.lrz    /    key-A",
            "reject": "photo.lrz    /    key-B",
            "tamper": "copy.lrz    /    key-A",
            "encrypt": "input.rgb    /    key-A",
        }[s],
        31,
    )
    line(104, 671, 1712)
    done = trace(keys, t, 104, 704, slow, 28, 95)
    delay = 0.25 + slow * (ev[keys[-1]]["offset_s"] - ev[k]["offset_s"] + ev[keys[-1]]["elapsed_s"])
    q = ramp(t, delay, delay + 0.95) if done else 0
    x, y, w = 1040, 135, 747
    if enc or ok:
        wipe(x, y, w, q, 0 if enc else 1, 1 if enc else 2)
    else:
        if not done:
            frame(1, x, y, w)
        else:
            corner(x, y, w, w * 300 / 451, red, 0.72)
            title(x + w / 2, 327, "No image", 67, steel, 470, q, 0.5)
            mono(x + w / 2, 439, "OUTPUT PATH ABSENT", 27, steel, q, 0.5)
    if done:
        color = cyan if enc else green if ok else red
        msg = (
            "PAYLOAD WRITTEN" if enc else "AUTHENTICATION ACCEPTED" if ok else "AUTHENTICATION REJECTED"
        )
        mono(106, 433, msg, 37, color, ramp(t, delay, delay + 0.23))
        if enc or ok:
            v = perf[k]
            title(
                104, 517, f"{1000 * v['seconds']:.3f} ms    /    {v['MB_s']:.2f} MB/s", 46, white, 470, q
            )
        else:
            mono(105, 523, "NO UNAUTHENTICATED IMAGE RELEASED", 31, white, q)
            mono(105, 586, "Exit 1    /    earlier recovery intact", 26, steel, q)


def paint(s, t, d, short=False):
    p = t / d
    pale = s in ("population", "ranges", "findings", "archive")
    background(p, pale, 1.25 if s in ("intro", "end", "curve") else 0.67)
    if s == "intro":
        v = ramp(t, 2.3, 4.2)
        w = 1000 + 100 * ramp(t, 0, 3) - 145 * v
        if v < 1:
            frame(
                0,
                960 - w / 2 + 530 * v,
                540 - w * 0.3326,
                w,
                0.38 * (1 - ramp(t, 0, 3)),
                ramp(t, 0.04, 1.15) * (1 - v),
            )
        a = ramp(t, 2.55, 4.6)
        orbit(1482, 542, 13.2, 0.18 + 0.46 * p, int(4096 * ramp(t, 2.3, 5.4)), 0.95)
        title(103, 389 + 40 * (1 - a), "LORENZ–BLAKE3", 119, white, 590, a, maxw=917)
        title(110, 568, "Authenticated Image Encryption", 49, silver, 440, ramp(t, 3.6, 4.9))
        mono(111, 698, "RESEARCH PROTOTYPE", 29, cyan, ramp(t, 4.5, 5.55))
    elif s == "zoom":
        zoom(t, p)
    elif s == "curve":
        orbit(1277, 541, 18, -0.81 + 1.51 * p, int(550 + 3546 * ramp(p, 0, 0.78)))
        mono(104, 178, "PUBLIC SEED   /   7", 30, cyan)
        title(96, 317, "Lorenz", 115, white, 520)
        title(101, 473, "trajectory", 102, silver, 440)
        mono(104, 688, "Q32.32   /   EULER", 30, white)
        mono(104, 764, "1,000 steps discarded", 28, steel, ramp(p, 0.1, 0.24))
        mono(104, 816, "4,096 retained", 28, steel, ramp(p, 0.24, 0.36))
        mono(104, 922, "Separate calculation    /    x, y, z", 25, steel)
    elif s in ("accept", "reject", "encrypt", "tamper"):
        execute(s, t, p)
    else:
        other(s, t, d, p, short, pale)


@lru_cache(None)
def hist(k):
    im = Image.new("RGBA", (768, 260), (0, 0, 0, 0))
    pen = ImageDraw.Draw(im)
    for i, v in enumerate(stats[k]["histogram"]):
        if v:
            pen.rectangle((i * 3, 260 - math.ceil(v * 260 / 4000), i * 3 + 2, 259), fill="white")
    return texture(im)


def bars(k, x, y, w, h, progress, c):
    draw(x, y, w, h, c, 1, hist(k), clip=(0, 0, progress, 1))
    line(x, y + h, w, steel, 0.65)


def other(s, t, d, p, short, pale):
    q = ramp(p, 0.02, 0.28)
    if s in ("photo", "origin"):
        if s == "origin":
            orbit(1595, 605, 26, 0.25 + p * 0.48, 4096, 0.24)
            mono(104, 163, "PODDER & DEB    /    2024", 30, cyan)
            title(96, 284, "Rows and columns.", 95)
            title(96, 445, "Bytes and a tag.", 112, white, 600, ramp(p, 0.31, 0.61))
            title(
                105,
                678,
                "Can the receiver verify the picture before releasing it?",
                43,
                silver,
                440,
                ramp(p, 0.58, 0.82),
            )
            mono(104, 915, "Springer    /    DOI 10.1007/978-981-97-0641-9_32", 25, steel)
        else:
            w = 905 + 105 * p
            frame(0, 1280 - w / 2, 529 - w * 0.3326, w, 0.21 * (1 - p))
            mono(102, 236, "SOURCE    /    CC0", 29, cyan)
            title(98, 344, "Chelsea", 109, white, 520)
            title(101, 515, "451 × 300 pixels", 52, silver, 460, q)
            mono(104, 634, "chelsea.png     240,512 B", 32, steel, q)
            mono(104, 901, "Stefan van der Walt    /    scikit-image", 27)
    elif s in ("host", "verify"):
        host = s == "host"
        hdr("Recorded terminal    /    100× slower    /    held after exit", t)
        title(100, 230, "CPU execution" if host else "Check the tag", 100)
        line(105, 406, 1710)
        done = trace(["version" if host else "verify"], t, 110, 465, 100, 43, 65)
        if done:
            mono(
                107,
                775,
                "AMD Ryzen 5 7235HS     /     CachyOS Linux     /     rustc 1.99.1"
                if host
                else "AUTHENTICATION ACCEPTED     /     NO RASTER REQUESTED",
                34,
                steel if host else green,
            )
            mono(
                107,
                875,
                "15.29 GiB RAM    /    CLI ran without CUDA"
                if host
                else "photo.lrz     /     SHA-256    " + manifest["container_sha256"][:24] + "…",
                29,
            )
    elif s == "bytes":
        hdr("Sample 145, 102    /    zero-based", t)
        px = photo.getpixel((145, 102))
        draw(105, 193, 675, 675, tx=ims[0], kind=3, opts=(145.5 / 451, 102.5 / 300, 9 / 451, 9 / 300))
        corner(405, 493, 75, 75)
        for i, k in enumerate(["Red", "Green", "Blue"]):
            y = 236 + 210 * i
            a = ramp(p, i * 0.3, i * 0.3 + 0.13)
            title(930, y + 22, k, 54, silver, 440)
            mono(1740, y, str(px[i]), 99, white, a, 1)
            line(930, y + 146, 810)
            line(930, y + 146, 810 * px[i] / 255, cyan, a, 5)
    elif s == "planes":
        hdr("Decoded RGB    /    channel intensities", t)
        for i, k in enumerate(["Red", "Green", "Blue"]):
            a = ramp(p, 0.02 + i * 0.035, 0.37 + i * 0.035)
            x = mix(689, 107 + i * 584, a)
            frame(3 + i, x, 230, 530, 0.35 * (1 - a), ramp(t, 0, 0.4))
            mono(x, 641, k.upper(), 31, steel, a)
        title(105, 775, "451 × 300 × 3", 73, silver, 460, ramp(p, 0.3, 0.52))
        title(1810, 767, "405,900 bytes", 84, white, 580, ramp(p, 0.54, 0.71), 1)
        mono(105, 923, "Row order    /    unsigned 8-bit samples    /    RGB RGB RGB …", 26)
    elif s in ("mask", "pipeline"):
        hdr("Source walkthrough    /    explanatory sequence", t)
        stages = (
            [
                ("Nonce", "Fresh per message"),
                ("Key schedule", "Separate keys and a seed"),
                ("Trajectory", "4,096 retained x values"),
                ("Keyed BLAKE3", "Label + IV + trajectory → byte mask"),
            ]
            if s == "mask"
            else [
                ("Mask", "XOR and substitute each byte"),
                ("Permutation", "Rearrange byte positions"),
                ("Feedback", "Forward and backward passes"),
                ("Final mix", "XOR with the repeating IV"),
            ]
        )
        if s == "mask":
            orbit(1480, 530, 18, 0.53 * p, 4096, 0.22)
        else:
            for i in range(13):
                u = i / 12
                x = 1205 + u * 485
                draw(
                    x,
                    224 + 56 * math.sin(u * 4 + p * 4),
                    21,
                    493 + 92 * math.sin(u * 5 - p * 4),
                    "7195a6",
                    0.13 + 0.12 * math.cos(u * 6 + p * 4),
                )
        for i, (head, b) in enumerate(stages):
            pos = p * 4 - i
            a = 0.62 + 0.38 * (ramp(pos, -0.16, 0.11) * (1 - ramp(pos, 0.9, 1.16)))
            y = 205 + 175 * i
            mono(112, y + 9, f"0{i + 1}", 36, cyan, a)
            title(239, y, head, 60, white, 560, a)
            title(241, y + 81, b, 36, silver, 440, a)
        mono(108, 938, "code/src/cipher.rs     /     No internal stage timings available", 25, steel)
    elif s == "reveal":
        w = 1240
        x = 340
        wipe(x, 73, w, 0.92 - 0.80 * ramp(p, 0.04, 0.96), 1, 0)
        mono(x, 961, "DECODED RGB", 29)
        mono(x + w, 961, "CIPHERTEXT BYTES     /     COMPARISON WIPE", 29, cyan, 1, 1)
    elif s == "pack":
        hdr("photo.lrz    /    serialized fields", t)
        title(104, 189, "406,013 bytes", 96, white, 550)
        mono(1810, 241, "113 B OVERHEAD", 32, cyan, 1, 1)
        y = 405
        for i, (x, w, tag, val, col) in enumerate(
            [
                (104, 395, "Public header", "81 B", steel),
                (521, 934, "Encrypted payload", "405,900 B", cyan),
                (1478, 339, "Tag", "32 B", steel),
            ]
        ):
            a = ramp(p, i * 0.065, 0.24 + i * 0.065)
            z = y + 75 * (1 - a)
            draw(x, z, w, 200, col, 0.108 * a)
            line(x, z, w, col, a, 4)
            title(x + 32, z + 42, tag, 37, white, 490, a)
            mono(x + 32, z + 119, val, 34, col, a)
        title(103, 682, "The tag covers both header and payload.", 51, white, 500, ramp(p, 0.31, 0.48))
        mono(
            105,
            818,
            "Magic 8 B   ·   Width 4 B   ·   Height 4 B   ·   Channels 1 B   ·   Nonce 32 B   ·   IV 32 B",
            27,
            steel,
            ramp(p, 0.44, 0.68),
        )
        mono(
            105, 929, "Public geometry    /    little-endian dimensions    /    diagram not to scale", 24
        )
    elif s == "hist":
        hdr("Single image    /    pooled RGB", t)
        for j, k in enumerate(("input", "payload")):
            x = 105 + 878 * j
            frame(j, x, 193, 310)
            mono(x + 363, 210, "INPUT" if j == 0 else "PAYLOAD", 28, steel)
            title(x + 359, 278, f"{stats[k]['entropy']:.6f}", 70, white, 530, ramp(p, 0.24, 0.51))
            mono(x + 363, 368, "bits / byte", 26, steel)
            bars(k, x, 494, 813, 285, ramp(p, 0.03, 0.54), [silver, cyan][j])
            mono(x, 802, "0", 26)
            mono(x + 813, 802, "255", 26, steel, 1, 1)
        mono(105, 913, "Byte value    /    256 bins    /    common count scale from 0 to 4,000", 29)
    elif s == "corr":
        hdr("Every adjacent pair    /    mean Pearson correlation", t)
        for x, k, c in [(104, "Direction", steel), (928, "Original", white), (1404, "Payload", cyan)]:
            title(x, 211, k, 50, c, 490)
        for i, label in enumerate(("Horizontal", "Vertical", "Diagonal ↘", "Mean absolute")):
            y = 351 + i * 126
            a = ramp(p, i * 0.125, i * 0.125 + 0.23)
            line(105, y - 31, 1711, steel, 0.35)
            title(105, y, label, 44, silver, 470, a)
            for j, k in enumerate(("input", "payload")):
                v = stats[k]["signed"][i] if i < 3 else stats[k]["mean_absolute"]
                mono(928 + j * 476, y, f"{v:+.6f}", 47, [white, cyan][j], a)
        mono(105, 929, "Three signed channel means above    /    last row averages nine magnitudes", 27)
    elif s == "time":
        hdr("Single invocation    /    encryption", t)
        title(93, 274, "39.401", 198, white, 560, 1, 0, 1100, q)
        title(754, 371, "ms", 79, steel, 450, q)
        for j, (s1, v) in enumerate(
            [("Throughput", "10.30 MB/s"), ("CPU · one core", "98.7%"), ("Peak RSS", "38.78 MiB")]
        ):
            x = 106 + 589 * j
            a = ramp(p, 0.2 + j * 0.1, 0.49 + j * 0.1)
            line(x, 625, 518)
            mono(x, 687, s1, 31, steel, a)
            title(x, 766, v, 63, white, 470, a)
        mono(
            105,
            931,
            "Launch and file I/O included    /    PNG decode excluded    /    MB = 1,000,000 bytes",
            27,
        )
    elif s in ("equal", "compare"):
        ok = s == "equal"
        hdr("Exact raster recovery verified" if ok else "Same photo.lrz    /    different keys", t)
        a = ramp(p, 0.13, 0.36)
        for j, x in enumerate((132, 1010)):
            w = 778
            if ok:
                frame(j * 2, x, 199, w, 0.07 * (1 - q))
            elif not j:
                wipe(x, 199, w, a, 1, 2)
            elif p < 0.24:
                frame(1, x, 199, w)
            else:
                corner(x, 199, w, w * 300 / 451, red)
                title(x + w / 2, 401, "No output file", 68, silver, 470, a, 0.5)
                mono(x + w / 2, 539, "EXIT 1", 33, red, a, 0.5)
            if ok:
                mono(x, 772, ["ORIGINAL", "RECOVERED"][j], 30, steel)
            else:
                mono(
                    x,
                    773,
                    ["KEY A    /    ACCEPTED", "KEY B    /    REJECTED"][j],
                    35,
                    [green, red][j],
                    a,
                )
        if ok:
            title(960, 862, "0 unequal bytes    ·    405,900 compared", 48, green, 540, q, 0.5)
        else:
            mono(
                960,
                904,
                "SHA-256   " + manifest["container_sha256"][:30] + "…    /    SAME INPUT",
                27,
                steel,
                1,
                0.5,
            )
    elif s == "hash":
        hdr("Decoded raster    /    SHA-256", t)
        for j, k in enumerate(["original", "recovered"]):
            y = 208 + j * 260
            mono(106, y, k.upper(), 27, steel)
            mono(
                105,
                y + 59,
                rec[k + "_sha256"],
                39,
                [white, green][j],
                1,
                0,
                1710,
                ramp(p, j * 0.18, 0.36 + j * 0.18),
            )
            bars(["input", "recovered"][j], 105, y + 134, 1696, 70, ramp(p, 0, 0.46), [silver, green][j])
        title(
            105,
            786,
            "MSE  0          PSNR  ∞          Digests match",
            61,
            white,
            490,
            ramp(p, 0.46, 0.63),
        )
        mono(105, 939, "Raster equality covers decoded pixels only.", 27)
    elif s in ("population", "archive", "ranges", "findings"):
        history(s, t, p)
    elif s == "limits":
        orbit(1510, 565, 15, 0.15 + 0.56 * p, 4096, 0.47)
        mono(105, 212, "EXPERIMENTAL CONSTRUCTION", 30, cyan)
        title(99, 342, "What the run shows", 86, white, 530)
        title(104, 515, "Exact recovery. Two rejections.", 51, silver, 440)
        title(104, 625, "No formal security proof.", 51, silver, 440, q)
        if not short:
            mono(104, 790, "Independent Lorenz benefit remains open.", 30, cyan, ramp(p, 0.39, 0.58))
        mono(104, 919, repo, 29, white)
    elif s == "end":
        frame(0, 1102, 215, 655, 0.23 * (1 - p))
        mono(105, 235, "RESEARCH PROTOTYPE", 30, cyan)
        title(100, 354, "LORENZ–BLAKE3", 97, white, 570, maxw=943)
        title(103, 503, "Image Cipher", 69, silver)
        mono(104, 712, repo, 31, white)
        mono(
            104,
            870,
            "Contributors    Sayan Pal  ·  Sanju Ghorai           Mentor    Bhabna De",
            29,
            steel,
        )
    else:
        raise ValueError(s)


repo = "github.com/hawike22405/lorenz-blake3-cipher"


def history(s, t, p):
    hdr("Historical evaluation    /    six collections", t, True)
    total = next(i for i in arc["coverage"] if i["group"] == i["mode"] == "all")
    dist = {i["metric"]: i for i in arc["distributions"] if i["group"] == "all"}
    if s == "population":
        title(97, 185, "10,476", 123, black, 570)
        title(547, 236, "images", 54, grey)
        mono(1812, 261, "10,159 GRAYSCALE     /     317 RGB", 31, grey, 1, 1)
        groups = ["BOSSbase", "BURSTbase", "Aerials", "Miscellaneous", "Sequences", "Textures"]
        for j, k in enumerate(groups):
            r = next(v for v in arc["coverage"] if v["group"] == k and v["mode"] == "all")
            y = 378 + j * 85
            label = ["BOSSbase 1.01", "BURSTbase · DNG subset"][j] if j < 2 else "USC-SIPI " + k
            title(104, y, label, 35, black, 490)
            for n, f in enumerate(("images", "bytes")):
                x = 785 + n * 629
                v = int(r[f])
                label = f"{v:,}" if not n else f"{v / 1e9:.4f} GB"
                mono(x - 25, y, label, 30, grey, 1, 1)
                line(x, y + 10, 390, grey, 0.16, 13)
                line(
                    x,
                    y + 10,
                    max(1, 390 * v / int(total[f])),
                    "426278",
                    ramp(p, 0.025 * j, 0.22 + 0.025 * j),
                    13,
                )
        mono(104, 934, "Shares of images and decoded bytes    /    18,875,476,876 bytes total", 27, grey)
    elif s == "archive":
        title(99, 203, "10,476 exact recoveries", 92, black, 550)
        mono(104, 367, "0 PROCESSING FAILURES    /    HISTORICAL WORKER FLAGS", 30, grey)
        for j, txt in enumerate(("Wrong key", "Modified payload", "Modified tag")):
            y = 496 + 105 * j
            line(104, y - 30, 1712, grey, 0.35)
            title(105, y, txt, 47, black)
            mono(1811, y, "10,476 rejected", 42, "17614c", ramp(p, 0.06 + j * 0.08, 0.3 + j * 0.08), 1)
        mono(105, 921, "DNG recovery target    /    decoded 8-bit RGB samples", 29, grey)
    elif s == "ranges":
        for j, (k, txt) in enumerate(
            [
                ("entropy_cipher", "Entropy  ·  bits/byte"),
                ("npcr_controlled", "Controlled NPCR  ·  %"),
                ("uaci_controlled", "Controlled UACI  ·  %"),
            ]
        ):
            r = dist[k]
            y = 245 + 219 * j
            title(103, y, txt, 48, black, 480)
            mono(105, y + 84, f"Minimum  {float(r['minimum']):.5f}", 27, grey)
            v = [float(r[i]) for i in ("p05", "median", "p95")]
            x = 767
            w = 1045
            a = ramp(p, j * 0.1, j * 0.1 + 0.31)
            line(x, y + 13, w, "466778", a, 7)
            draw(x + w * (v[1] - v[0]) / (v[2] - v[0]), y - 17, 6, 67, black, a)
            for i, u in enumerate(v):
                mono(x + w * i / 2, y + 84, f"{u:.6f}", 29, grey, a, i / 2)
        mono(
            105,
            929,
            "Separate scales    /    5th percentile, median, 95th percentile    /    fresh trials excluded",
            26,
            grey,
        )
    else:
        title(98, 200, "One vote per image", 86, black, 540)
        for i, (label, value) in enumerate(
            [
                ("Mean entropy", "7.999306 bits/byte"),
                ("Horizontal correlation", "−0.00000223"),
                ("Mean encryption rate", "3.053 MB/s"),
                ("Equal collection weights", "7.999205 bits/byte"),
            ]
        ):
            y = 371 + 125 * i
            line(105, y - 30, 1710, grey, 0.3)
            title(105, y, label, 45, black)
            mono(1812, y, value, 42, "375a70", ramp(p, i * 0.075, 0.23 + i * 0.075), 1)
        mono(
            105,
            926,
            "Last row weights each of the six entropy means equally. Historical worker timings only.",
            26,
            grey,
        )
