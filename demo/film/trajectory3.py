"""Compile a public-seed plotting copy of the recorded Rust function in isolation."""

import subprocess
import tempfile
from pathlib import Path


def trajectory(rev):
    source = subprocess.check_output(["git", "show", rev + ":code/src/cipher.rs"], text=True)
    body = source[source.index("const LORENZ_SIGMA:") : source.index("fn payload_stream(")]
    marker = "out.extend_from_slice("
    assert body.count(marker) == 1
    body = body.replace(marker, 'println!("{} {} {}", x, y, z); ' + marker)
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "plot"
        subprocess.run(
            ["rustc", "--edition=2021", "-", "-o", path],
            text=True,
            check=True,
            input=body + "fn main() {lorenz_stream(7,4096);}",
        )
        pairs = subprocess.check_output([path], text=True).splitlines()
    assert len(pairs) == 4096
    return [
        (int(x) / 2**32, int(y) / 2**32, int(z) / 2**32) for x, y, z in (line.split() for line in pairs)
    ]
