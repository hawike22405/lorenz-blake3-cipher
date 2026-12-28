# Experiment ledger

| Record | Input and boundary | Outcome |
|---|---|---|
| Historical research database | Optimized full-run database and exports | 10,476 rows with successful reconstruction and three specified rejection outcomes |
| New archive audit | Six ZIP files, source members streamed through SHA-256, SQLite opened read-only | All 10,476 source digests matched. Six repeated occurrences among decoded raster digests |
| New decoding replay | All six archives, recorded decoding policy | All 10,476 decoded SHA-256 digests, dimensions, modes and byte counts matched. See archive/raster-replay.csv |
| New CSV audit | Image and channel records joined to SQLite rows on identity | 10,476 image rows and 11,110 channel rows reconciled |
| New statistical audit | Retained image and channel observations | All 13 reported corpus means round to the reported figures |
| New reference CLI replay | Middle member of each sorted collection, then first and last | Six plus twelve distinct real images. All 18 recovered exactly and matched original raster digest and geometry |
| New optimized worker pilot | Archived 22-member selection and deterministic fixture | 22/22 matched. Six-image first stage overlaps the 22 |
| New CPU pilot repeats | Same worker and 22 members, three serial runs | See archive/new-pilot-repeats.csv for wall time and peak RSS under desktop load |
| New paired CPU and CUDA pilot | 4 alternating blocks, 22 identical fixtures per backend | 176/176 digest checks. CPU mean 16.060 s, CUDA mean 18.479 s. See archive/paired.csv and the resume notes |
| Historical backend pilot | Five named runs, 22 manifest members each | See archive/historical-pilots.csv. Each run had one productive session. An empty resume was excluded |
| New matched AEAD pilot | Rust raster CLI and maintained library wrappers on identical decoded bytes | See docs/engineering for trial-level file-interface measurements |

The two new functional pilots use distinct selection rules. Adding their counts would overstate coverage. The historical construction remains unchanged. The paper's historical encryption figures apply to the hashed evaluator and binary.
