# Tool execution ledger

| Tool and action | Inputs | Output or observation |
|---|---|---|
| git status, log, rev-parse, diff and fetch | Original checkout, update checkout and GitHub master | Local work preserved. Shared base identified by tree 50c0f696f53cb362e76756b0f2e82855c5a78b2f |
| GitHub connector and gh repo/pr/run queries | Repository, prior PR 13, branches, permissions and workflows | Prior PR merged, write permission confirmed. Old CI runs belong to their own revisions |
| Drive and Notion searches | Lorenz project keyword | No matching documents in these searches. Created a private Notion research index |
| Plugin directory discovery | Scite, Firecrawl, Zotero, Context7 | Directory presence differs from callable access. Used publisher pages and Crossref directly |
| SQLite, Python, zipfile, SHA-256 | Six ZIPs, run DB, four CSV exports and config | Coverage, archive checks, per-image manifest (local only) and fingerprints |
| Pandas, NumPy, Matplotlib | Reconciled image and channel CSVs | tables/distributions.csv, aggregates.csv and vector figure. Corrected verifier to take absolute correlations before averaging channels |
| Archived Rust CLIs and matched decoder | Six-collection real-image samples | Results tracked by executable and workload in EXPERIMENT_LEDGER.md |
| Cargo tests, Rustfmt, Clippy, Python wrapper checks | Dedicated worktree | See engineering report and CI for exact outcomes |
| lscpu, free, nvidia-smi, nvcc | Local host | Ryzen 5 7235HS, 4 cores/8 threads, RTX 3050 Laptop 6144 MiB. CUDA 13.5. Initial isolated GPU query failed; host query succeeded |
| Poppler and IEEEtran/Tectonic | Original six-page PDF and separate revision source | Local manuscript artifacts and revision review |
| Springer, Crossref, DDE and USC-SIPI | Publication DOI metadata and dataset descriptions | Chapter and article distinguished, public descriptions checked, image rights require separate confirmation |

The historical full ciphertext evaluation did not run again. Per-member restricted inputs and experiment seeds remain outside Git. Reproduction commands appear in REPRODUCIBILITY.md.

## PR 14 review follow-up

The archive regression suite exercises missing and duplicate export fields, row multiplicity, dataset coverage, pending WALs and resumed sessions. Run `python -m unittest discover -s research/archive -v` from the checkout. The historical comparison uses five explicitly named runs and validates their 22-member manifest and cumulative session history. Rechecking the archives and both databases reproduced the published coverage and timing tables.
