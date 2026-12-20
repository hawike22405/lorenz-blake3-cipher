# December 2026 evaluation progress

Updated 20 December 2026. The following observations come from the author's local research workspace on CachyOS Linux. The added benchmark component is a portable source snapshot of the functional pilot.

## Dataset coverage

| Dataset | Images |
| --- | ---: |
| BOSSbase 1.01 | 10,000 |
| BURSTbase (DNG) | 266 |
| USC-SIPI Aerials | 38 |
| USC-SIPI Miscellaneous | 39 |
| USC-SIPI Sequences | 69 |
| USC-SIPI Textures | 64 |
| Total | 10,476 |

The original CPU research evaluation completed all 10,476 images. Its SQLite database and CSV exports are retained separately from the new implementation. Source archives are preserved. Full-resolution DNG files are decoded to 8-bit RGB for consistent experiments.

## Hardware and environment

- AMD Ryzen 5 7235HS, four physical cores and eight logical threads.
- NVIDIA GeForce RTX 3050 6 GB Laptop GPU, compute capability 8.6.
- 16 GB installed RAM and approximately 15 GiB of ZRAM swap.
- CUDA toolkit 13.5, with a successful local CUDA smoke test.
- Performance mode with a reported GPU power ceiling of 60 W. No system updates or power-limit modifications were required.

## Matched functional pilot

| Backend | Images | Wall time | Speedup | Time saved |
| --- | ---: | ---: | ---: | ---: |
| Reference CPU | 22 | 46.104 s | 1.00x | 0.0% |
| Optimized CPU, serial | 22 | 13.488 s | 3.42x | 70.7% |
| Optimized CPU, two concurrent images | 22 | 7.793 s | 5.92x | 83.1% |
| CPU + CUDA, two concurrent images | 22 | 11.036 s | 4.18x | 76.1% |

All 22 serialized digests matched across the four backends. The local CPU and CUDA synthetic fixture checks passed (27 fixtures per backend). Resume of a completed pilot scheduled zero images. These are individual sessions under potentially different system loads. The small sample includes two full-resolution DNGs and is heavily weighted by their processing time. Report repeat measurements and variation before making publication-level performance claims.

CPU optimizations include buffered BLAKE3 output reads and 32-bit permutation indices. Optional CUDA offloads byte reordering. The CPU still generates the permutation and performs the rest of the transformation. Device allocation, transfers and context startup are plausible contributors to the observed hybrid overhead. GPU acceleration did not improve aggregate pilot wall time over optimized concurrent CPU in the recorded measurements.

## Full research workflow status

A separate local integration bridge ran the original research harness using the optimized CUDA-enabled implementation. Its six-image check completed in 14.936 s, with one image from each dataset and zero processing failures. The baseline comparison matched the six non-timing image records, and rerunning the check correctly restored completed records from checkpoints. The DNG image in this check took 13.40 s, which is not a representative estimate for every image.

A complete hybrid research run subsequently started. The run was still in progress on 20 December 2026. Final end-to-end throughput, complete coverage and full comparison results are pending. The local bridge uses sequential image scheduling and is separate from the concurrent functional pilot. The public repository component does not contain the machine-specific bridge or its local data and experimental outputs.

## Next engineering milestones

- Measure the completed full-run duration and peak memory usage.
- Profile process startup, decoding and GPU transfer/allocation overhead.
- Benchmark reusable worker processes and CUDA buffers using equivalent functional workloads.
- Compare resource-aware CPU-only and hybrid execution under consistent system load.
- Retain separate results for each version and document reproducible benchmark conditions.

The cipher remains an experimental prototype. Regression accuracy and speed measurements do not establish real-world security. The existing root CLI and published report are preserved.
