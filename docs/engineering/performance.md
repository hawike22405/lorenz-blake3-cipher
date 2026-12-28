# CLI performance and recovery

## Archived CPU/CUDA pilot

The four original wall times agree with the local session logs under `Dataset Evaluation Hybrid/results/`. Each named run processed 22 new items and its CSV held 22 distinct members with status ok and ciphertext digests matching the archived pilot manifest. The CPU pilot also logged a subsequent resume with zero new jobs, excluded from runtime comparisons. A second recorded hybrid run is included below.

| Session folder | Wall seconds |
|---|---:|
| baseline-pilot | 46.104077 |
| cpu-serial | 13.487590 |
| cpu-pilot | 7.792920 |
| hybrid-local | 11.036076 |
| hybrid-hybrid-20261220-162952 | 11.062466 |

These are historical session observations. Independent variation estimates for the four backends and full-corpus speedups cannot be derived from them. The hybrid CLI verifies fixture digests using its own deterministic experimental interface. The following new measurements exercise separate file-producing commands, so their absolute times answer a different question.

## Matched raster trials

The first manifest member per dataset was decoded, checked against both archived SHA-256 digests and passed through three file-producing CLIs. The full-resolution DNG raster had 60,510,960 bytes. The deterministic selection is a convenience sample. The first pilot rotated algorithm order across three trials per raster. The expanded pilot used the first two members of each dataset and one trial per member. It overlaps the first pilot by six members. Every row is a separate matched encrypt/decrypt pair. File I/O, process startup, per-message randomization and authentication are timed. Decoding, hashing the input, generating keys, comparing recovered bytes and cleanup are outside the timers. Pair time is the sum of the two CLI wall times. None of the three timings isolates authentication cost. The Python wrappers omit the original image format and geometry, so recipients need a separate geometry contract. The LRZIMG02 header contains geometry.

The first pilot is at revision `18f3fba`; release binary SHA-256 `19bfadca856c08a0159253d8c6dd8109557e40fc4a782061204779b5b0f7402f`. The expanded pilot uses the timer refinement at `579a474`; release binary SHA-256 `5d87c770fa758a1f9862fb30c5b3110d7ea4405451e81c299f1c42ee53b5b509`. The first pilot's peak RSS includes the decoder process footprint inherited at child launch. Its RSS should not be interpreted as the CLI's allocation. The expanded pilot launches each CLI from a separate small interpreter and records wait4 high-water RSS in KiB; a small launcher floor still applies. RSS includes all resident pages attributed to the process. It is distinct from the size of Rust or Python heap allocations.

The stored trial-level files contain both timings and recovery status. The summary supplies medians, sample standard deviations and the full range across the three trials for each member. The trial count and shared-machine execution do not support confident ranking of methods on small inputs. CPU clocks and filesystem caches were uncontrolled. Python import overhead is included in the baseline, limiting inference about primitive throughput. All outputs in the repeated pilot recovered exactly (54 of 54), as did all 36 outputs in the expanded 12-member pilot. On closest_dng/001.dng the three-trial median pair times were 29.974 s for LRZIMG02, 0.810 s for AES-GCM and 0.484 s for ChaCha20-Poly1305. On the same raster, single expanded-pilot encryption peaks were 711,764 KiB, 201,992 KiB and 202,172 KiB respectively. This comparison describes these three CLIs and one input on the measured host. The LRZIMG02 overhead was 113 bytes; both standard-library wrappers used 36 bytes.

## Reproduce

Use Linux with the reference Rust release build, the packages pinned in evaluation/hybrid/requirements.txt, and cryptography for the standard wrappers. Observed machine and tools: CachyOS on Ryzen 5 7235HS, eight logical CPUs, Linux 7.4.0-3-cachyos, rustc 1.99.1, Cargo 1.99.1, Python 3.14.10, cryptography 51.0.1, OpenSSL 4.1.1, NumPy 2.5.5, Pillow 13.0.0, rawpy 0.28.0 and Matplotlib 3.11.2. The dataset manifest SHA-256 was `d5f2c08f1089a6e07937fe8fc1d22a00ee00cd20e185791839d21879c59465c3`. Each process runs serially and temporary raster and container files are removed by the harness. Run from the repository root. Replace the dataset directory and interpreter with your local paths. Output files must be new.

```sh
cargo test --locked --manifest-path code/Cargo.toml
cargo test --locked --release --manifest-path code/Cargo.toml
cargo clippy --locked --manifest-path code/Cargo.toml --all-targets -- -D warnings
cargo fmt --manifest-path code/Cargo.toml --check
cargo build --locked --release --manifest-path code/Cargo.toml
python scripts/check_aead.py
OMP_NUM_THREADS=2 python scripts/benchmark_raster_cli.py --archives /path/to/Datasets --output /tmp/repeated.csv --aead-python /path/to/python --lrz code/target/release/lrz
OMP_NUM_THREADS=2 python scripts/benchmark_raster_cli.py --archives /path/to/Datasets --output /tmp/expanded.csv --aead-python /path/to/python --lrz code/target/release/lrz --per-dataset 2 --trials 1
python scripts/summarize_raster_pilots.py
```

The summary script regenerates the public table and plots from the two CSV files under docs/engineering/. To compare new observations, point its input directory to copies under new names matching the two stored filenames. For separate repeated serial CPU and CUDA measurements see the [paired replay](../../research/archive/README.md#matched-serial-cpu-and-cuda-replays). Full-corpus AEAD measurements remain unavailable.
