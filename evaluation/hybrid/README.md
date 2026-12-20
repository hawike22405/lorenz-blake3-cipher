# Hybrid CPU and CUDA evaluation

This Linux evaluation component contains the December 2026 performance prototype, isolated from the existing root Rust CLI. It includes a frozen reference snapshot, the optimized implementation, optional CUDA byte reordering, a 22-image functional pilot and resource-aware scheduling. The reference snapshot is the one used for the recorded pilot. Root source and release workflows remain unchanged.

The benchmark uses public deterministic test inputs only. Successful round trips and matching serialized digests demonstrate tested implementation equivalence, with no claim of cryptographic security.

## Setup

Use Python 3.14 (the measured environment), Rust and a C/C++ compiler. CUDA is optional. The tested GPU is an RTX 3050 Laptop GPU with compute capability 8.6. Install dependencies in the component-local environment.

```bash
cd evaluation/hybrid
./run.sh setup
./run.sh test
PYTHONPATH=scripts .venv/bin/python -m unittest discover -s tests -v
```

For CUDA, provide a working NVIDIA driver and CUDA toolkit. CUDA_HOME defaults to /opt/cuda and LRZ_CUDA_ARCH defaults to sm_86. Build, probe and test before running the GPU pilot.

```bash
./run.sh build cuda
./run.sh doctor
./run.sh test --cuda
```

Set LRZ_OFFLINE=1 to use Cargo's offline mode when the dependencies are already available. The project does not manage system packages, drivers, power profiles or swap configuration.

## Reproduce the archive pilot

Provide the six original ZIP archives in a directory and point LRZ_DATASETS_DIR to it. Expected archive names and selected members are recorded in manifests/pilot.jsonl. The input reader verifies the archived member and decoded-pixel SHA-256 hashes. DNG decoding uses full-resolution 8-bit RGB. The manifest also contains the reference digests for these selected test inputs.

```bash
export LRZ_DATASETS_DIR="/path/to/Datasets"
./run.sh pilot --backend baseline --name repeat
./run.sh pilot --backend cpu --in-flight 1 --name repeat-serial
./run.sh pilot --backend cpu --name repeat
./run.sh pilot --backend hybrid --name repeat
.venv/bin/python compare.py baseline-repeat cpu-repeat-serial cpu-repeat hybrid-repeat
```

Each backend and name combination creates its own result directory. Repeat a command with the same options to resume. Use a new name for a fresh measurement. Use --retry-failed to retry failed rows. Results are committed per image to SQLite and exported as CSV. Use the session elapsed time for wall-clock comparisons. The comparison script checks successful coverage and matching reference digests.

The near-extreme profile defaults to two concurrent images, a pool ceiling of six workers, three CUDA streams per GPU worker, estimated host/device budgets of 4096/3072 MiB, and a 2048 MiB RAM reserve. The scheduler observes available memory, paging rates, memory pressure and temperatures. Resource estimates are advisory. The operating system manages existing swap. CUDA execution uses new processes per image and allocates device resources per permutation call. The CPU performs decoding and remaining cipher operations.

No source or generated image bytes are written by this pilot. Archives, environments, build products, logs and experiment databases are excluded from the repository. The 22-image manifest is a fixed regression workload. The separate full research runner in the author's local workspace is not bundled with this component, so this pilot has no full-dataset evaluation command.

See [December 2026 research progress](../../docs/hybrid-evaluation-progress.md) for measured timings, full-dataset status and remaining work.
