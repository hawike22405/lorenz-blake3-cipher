# Capability and access matrix

| Capability | Access in this session | Use and limits |
|---|---|---|
| Filesystem, Git, Python sqlite3 and zipfile | Direct local project access, immutable SQLite reads | Archive reconciliation, manifests, checkpoints, historical run identity. The full corpus stays local |
| GitHub connector and gh | Repository metadata, issues, workflows, write access confirmed | Inspect history, publish dedicated branch and open PR. Master protected by task scope |
| Drive and Notion connectors | Search available, private draft creation in Notion | No matching Drive result for Lorenz. Private project index in Notion. Git stores the reproducible ledger |
| SciSpace, web, Springer, Crossref | Literature discovery and public metadata | SciSpace search supplied related papers. Crossref confirmed the chapter. Full chapter tables unavailable |
| Scite, Firecrawl, Zotero, Context7, Sequential Thinking | No directly callable session tools | Publisher and standards pages, embedded IEEE bibliography and project ledgers used instead |
| AI Detector claim listing | Available for manuscript text | Flag claims for direct comparison to records and sources. Authorship unassessed |
| Poppler, Tectonic, IEEEtran | Local PDF rendering and TeX build using cached bundle | Page count, figures, text and font checks. No venue-specific submission portal check |
| Rust 1.99.1, Cargo 1.99.1, rustfmt, Clippy | Available locally | Locked builds, reference tests and lint. Miri, cargo-audit, deny and nextest unavailable on PATH |
| Python 3.14, NumPy, pandas, Matplotlib, Pillow | Local analytics available | CSV verification, quantiles, tables, figures. RawPy available in the evaluation environment. System SciPy and statsmodels unavailable |
| CUDA 13.5, nvidia-smi | Host driver 620.85.02, RTX 3050 Laptop, 6144 MiB | CPU/CUDA functional fixture verification and matched serial replay. Full historical GPU dispatch unknown |
| Linux wait4, perf_counter and memory telemetry | Local process measurements | Serial wall time and peak RSS. perf, hyperfine, Nsight tools absent on PATH |
| NIST STS | Historical local source tree present | No new randomness suite result or security assurance inferred |
| JS browser control | Browser surface available | Direct source APIs and local PDF renderers covered the required checks |

The inventory describes the tools relevant to this study. Installed integrations can have different session permissions. Dataset licensing, original chapter access and conference author decisions remain external dependencies.
