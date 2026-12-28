# Reproducing the audit

The repository contains analysis code, aggregate tables, hashes and public test procedures. The full historical run also requires the original frozen SQLite database, CSV exports, matching decoder, worker and authorized source archives. Use SHA-256 values in [the evidence inventory](archive/evidence.json) and [the archive list](archive/archives.csv) to identify these inputs. The public hybrid pilot and the local full research worker are separate executables.

Run these commands in the original Mini Project directory. Set REPO to the absolute checkout path when using another layout. OUT must be a fresh directory.

```sh
REPO="$PWD/research-audit/worktree"
OUT=$(mktemp -d)
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python "$REPO/research/archive/audit.py" . "$OUT"
python "$REPO/research/archive/compare_runs.py" . "$OUT"
python "$REPO/research/verification/describe_records.py" \
    'Dataset Evaluation Hybrid/results/research-hybrid-full' "$OUT" > "$OUT/aggregates.csv"
py='Dataset Evaluation Hybrid/.venv/bin/python'
"$py" "$REPO/research/archive/verify_rasters.py" . "$OUT"
"$py" "$REPO/research/verification/raster_pilot.py" . --stage small > "$OUT/small.csv"
"$py" "$REPO/research/verification/raster_pilot.py" . --stage expanded > "$OUT/expanded.csv"
```

The standard-library archive check requires Python 3.11+. From the repository root, run `python -m unittest discover -s research/archive -v` to exercise malformed exports, duplicate keys, incomplete summaries, pending WALs and split pilot sessions. Descriptive summaries require NumPy, pandas and Matplotlib. Source decoding uses the existing recorded RawPy/LibRaw/Pillow environment. The archived CLI path is deliberately explicit. A rebuilt CLI represents a separate experiment. See [archive replay](archive/README.md) for the optimized worker pilot.

For the maintained repository, build with the locked Cargo dependency graph and use the current interpreter for the baseline checks.

```sh
cargo test --locked --manifest-path code/Cargo.toml
cargo test --locked --release --manifest-path code/Cargo.toml
python -m pip install -r requirements.txt
python scripts/check_aead.py
```

Aggregate results omit keys, per-image seed columns and image bytes. Historical data timestamps, exact host state, toolchain fingerprints and measurements have different meanings. Matching the source tree alone cannot establish identical worker code generation.
