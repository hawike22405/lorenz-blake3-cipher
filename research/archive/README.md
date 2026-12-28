# Historical corpus, recovery and performance audit

The manuscript's sampled-image generator identifies `Dataset Evaluation Hybrid/results/research-hybrid-full`. That directory contains the complete hybrid evaluation. A separate reference run survives under `Dataset Evaluation/results/full_backup_20261220_161229`. The similarly named `Dataset Evaluation/results/full` contains 10,000 BOSSbase records. These populations must be selected explicitly.

## Archive and record reconciliation

The integrity audit streamed every selected image from its ZIP and compared its SHA-256 with the historical image record. Member paths, offsets, CRCs and sizes reproduced each historical image identifier and all six historical archive-index hashes. SQLite integrity and foreign-key checks passed. The image, failure and channel CSVs matched their expected export columns and keyed records. The worker details JSON stays in SQLite and is checked separately. The summary contained exactly one row per configured collection. Recomputing counts, recovery and timing means also agreed with the selected fields of the exported dataset summary. The failure export contained zero rows. All source archives and existing evaluation outputs were opened for reading. Freeze both SQLite databases before running the audit. The readers reject nonempty write-ahead logs because immutable mode ignores pending changes.

| Collection | Images | Decoded raster bytes |
|---|---:|---:|
| BOSSbase | 10,000 | 2,621,440,000 |
| BURSTbase selected DNG | 266 | 16,095,915,360 |
| USC-SIPI Aerials | 38 | 101,170,732 |
| USC-SIPI Miscellaneous | 39 | 14,024,704 |
| USC-SIPI Sequences | 69 | 6,488,064 |
| USC-SIPI Textures | 64 | 36,438,016 |
| **Total** | **10,476** | **18,875,476,876** |

There are 10,159 grayscale and 317 RGB records, yielding 11,110 channel observations. Every row's dimensions, channel set and byte length agree internally. Among the 10,476 distinct archive members, there are 10,470 distinct input raster digests. For within-collection digest counts BOSSbase has four repeat occurrences and Sequences one. One additional occurrence comes from cross-collection overlap. Treating all records as independent draws would require a sampling argument beyond these archive checks.

`archives.csv` identifies exact ZIP files by SHA-256. `manifest.csv.gz` includes member paths, modes, geometry, decoded byte lengths and provenance digests. Keep this member-level manifest local. Archive digest agreement identifies these local copies. Upstream provenance would require trusted publisher digests or separately authenticated source files.

## Historical functional outcomes

Every one of the 10,476 worker records reports successful byte-vector equality, zero MSE and the string `inf` for PSNR. Zero unequal recovered bytes follows from the recorded equality flags. The archived Rust worker compares equal-length decoded and recovered buffers. Historical recovered buffers and separate recovered SHA-256 values were not retained. The DNG target is LibRaw's eight-bit sRGB output, which omits the original mosaic and camera metadata.

All 10,476 rows also report rejection for a key with bit 0 toggled in byte 0, a payload with bit 0 toggled in the middle byte, and a tag with bit 0 toggled in byte 0. The recorded container overhead was 113 bytes in every case. The reference and hybrid databases agree for every member on source and decoded digests, geometry, container byte count, and these functional fields. Both are historical run records. Rejected variants do not quantify a general attack success probability.

## Newly executed functional checks

All 10,476 inputs were decoded again, including all 266 DNGs. Their raster SHA-256, mode, geometry and byte size matched the historical records. See [the per-collection counts](raster-replay.csv).

The pilot uses the archived optimized CPU worker, the matching Python decoder and public deterministic test fixtures. The first stage tested one real image per collection. The expanded stage replayed the archived 22-member pilot, including two full-resolution DNG images. The six-image stage is a subset. All source, decoded-raster and deterministic container digests matched, and the worker's byte equality and rejection assertions passed. The expanded workload contains 126,789,088 raster bytes. This pilot exercises a separate round-trip executable with its own deterministic key and seed.

## Timing and weighting

`timing.csv` describes observed per-image timing and throughput by collection, decoded mode, and collection × mode. MB means 1,000,000 bytes. The distributional columns describe equally weighted image records. SD and variance use the sample convention, and percentiles use linear interpolation with endpoints included. A subgroup with one observation has no sample SD. For historical throughput, the mean of per-image rates describes the average image. `matched-runs.csv` also reports aggregate throughput as total bytes divided by total in-memory operation time. Total per-image time includes decoding, process startup and evaluation checks. Summing per-image durations differs from measuring elapsed wall time.

`weighting.csv` compares the mean over image rows with the arithmetic mean of six collection means. The latter gives collections equal weight regardless of their image counts. Throughput for the whole workload uses total MB divided by total operation seconds. Per-channel operation time was not measured.

BOSSbase supplies 10,000 of 10,476 images. The selected BURSTbase DNGs supply 16,095,915,360 of 18,875,476,876 decoded bytes. Both weighting choices materially affect interpretation. Across all matched rows, reference and hybrid sums of per-image time were respectively 12,940.33 and 5,443.54 seconds. Their median per-image times were 0.0833 and 0.2017 seconds. An aggregate speedup can coexist with a slower typical image.

The five named runs in `historical-pilots.csv` each matched the 22 distinct members, repetition index zero and container digests in the archived manifest. The comparison checks the manifest hash in each run configuration and requires 22 successful rows. It sums elapsed seconds across sessions that processed new members, verifying cumulative completion counts and excluding zero-work resumes. Each of these five runs had one productive session. The CPU pilot also logged an empty resume. The table covers the specified runs. It supplies too few repeats to estimate variation across all four backends.

`new-pilot-repeats.csv` measures three serial matched CPU invocations. Wall time covers interpreter startup, verification, decoding, encryption/decryption and fixture checks. Maximum RSS is Linux wait4's peak for an individual process in the measured process tree in KiB. It is not summed simultaneous memory usage or dedicated VRAM. Timing varied with desktop load, concurrent research tasks, caching and power state. These are operational pilot measurements. Corpus distributions describe this fixed roster; sampling confidence intervals for a larger population would require a defensible sampling model.

## Reproduce

From the Mini Project root with the original artifacts available, run the following. The audit needs Python 3.11 or newer. The decoding commands use the project's existing NumPy, rawpy, LibRaw and Pillow environment. The plots use Matplotlib. Choose an empty output directory to keep prior results.

```sh
work=research-audit/worktree/research/archive
out=$(mktemp -d)
python "$work/audit.py" . "$out"
PYTHONDONTWRITEBYTECODE=1 python "$work/compare_runs.py" . "$out"
PYTHONDONTWRITEBYTECODE=1 python "$work/weights.py" . "$out"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
py='Dataset Evaluation Hybrid/.venv/bin/python'
"$py" "$work/pilot.py" . "$out" --stage small
"$py" "$work/pilot.py" . "$out" --stage expanded
python "$work/repeat.py" . "$out"
OMP_NUM_THREADS=2 "$py" "$work/verify_rasters.py" . "$out"
MPLBACKEND=Agg python "$work/plot.py" . "$out"
```

The three new repeats took 17.558, 24.087 and 21.888 seconds (mean 21.178, sample SD 3.322 seconds). Maximum process RSS ranged from 475,084 to 475,288 KiB.

The evidence file lists SHA-256 values of the hybrid database, CSVs, log, config, worker and evaluator. The evaluator and worker digests match the run configuration. The historical evaluation did not embed a source commit in that configuration. Functional evidence here applies to the identified artifacts. The full encryption workflow was not rerun.

A digest-group query identified four two-member BOSSbase groups and one three-member group spanning Miscellaneous and Sequences. Within each group the source SHA-256 and dimensions also match. These counts describe duplicate content under distinct archive paths. The primary summaries preserve all paths so that the historical denominators remain reproducible.

## Matched serial CPU and CUDA replays

Run `python research-audit/worktree/research/archive/paired.py . "$out/serial-pairs"` from the project root with the archived CPU and CUDA workers, matching library and active NVIDIA driver. Each of four blocks runs both workers on the same 22 inputs (126,789,088 decoded bytes), alternating order. The CPU path clears LRZ_GPU_STREAMS. The CUDA path sets it to one. Each image uses a new process. The timer includes decoding, file verification, worker startup and the functional checks. CPU time and maximum process RSS come from Linux wait4. The [measurements](paired.csv) describe one laptop with other activity.

Across four runs per backend, mean elapsed time was 16.060 s (sample SD 0.131) on the optimized CPU and 18.479 s (SD 0.181) with CUDA. All 176 recorded member comparisons matched their expected digests. The CPU finished sooner in all four blocks. This result applies to serial processing with one GPU stream. The run includes device setup and transfers, so it cannot attribute the difference to a single source.

The runner resumed twice after interruption. Only flushed rows with complete 22-member digest checks entered the table. An additional CUDA output with no recorded wall time was retained locally, excluded from timing, and repeated. The interruption between observations in block three limits control over system load.
