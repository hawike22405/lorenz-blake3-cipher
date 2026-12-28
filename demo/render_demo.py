"""Render the published recording to build/remaster/out. Run in demo/."""

import subprocess
import sys


def run(*args):
    subprocess.run([sys.executable, *args], check=True)


def main():
    requested = sys.argv[1:] or ["review", "preview", "github", "full"]
    if set(requested) - {"review", "preview", "github", "full", "test"}:
        raise SystemExit("Choose test, review, preview, github or full.")
    run("verify_demo.py")
    if "review" in requested:
        run("film/check.py")
    if "test" in requested:
        run("film/test.py")
    exports = [k for k in requested if k in ("preview", "github", "full")]
    if exports:
        run("film/render.py", *exports)
    for edit in ("github", "full"):
        if edit in requested:
            run("film/finish.py", edit)


if __name__ == "__main__":
    main()
