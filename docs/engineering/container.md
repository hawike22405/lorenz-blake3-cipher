# LRZIMG02 byte layout and implementation checks

The reference codec is in `code/src/cipher.rs`. The container is exactly 113 + N bytes. The following offsets are zero-based, with inclusive starts and exclusive ends.

| Offset | Field | Encoding |
|---|---|---|
| 0..8 | Format | ASCII LRZIMG02 |
| 8..12 | Width | Nonzero little-endian u32 |
| 12..16 | Height | Nonzero little-endian u32 |
| 16..17 | Channels | u8 in 1..=4 |
| 17..49 | Nonce | 32 bytes |
| 49..81 | IV | 32 bytes |
| 81..81+N | Ciphertext payload | N = width × height × channels, checked, at most 256 MiB |
| 81+N..113+N | Tag | 32 bytes of keyed BLAKE3 over the serialized header followed by the payload, under the derived authentication key |

The header is visible. Dimensions and channel count are part of the authenticated message. The file carries no original filename, EXIF, encoding profile, row stride, or RAW sensor data. The caller supplies contiguous interleaved eight-bit samples. Mode interpretation beyond channel count belongs to the application.

The public CLI obtains its per-message randomness from OsRng. It requires a 32-byte binary key, parses the exact message length, and refuses trailing data. Decryption checks geometry, derives keys, constructs a substitution table and verifies the tag before applying inverse transforms. The tag comparison uses subtle::ConstantTimeEq. Data-dependent table accesses and permutation operations occur elsewhere in the pipeline. A constant-time claim for the entire program would require separate evidence.

The CLI creates outputs exclusively, with mode 0600 on Unix. It writes only after successful decryption. The exclusive-create write is not an atomic transaction on disk failure. The CLI makes no key-erasure, rollback-detection, replay-prevention or metadata-confidentiality guarantee. The 256 MiB limit bounds the raster, while working memory also includes permutation storage and temporary buffers. The reference Rust source contains no explicit unsafe blocks. The optional hybrid CUDA backend crosses an unsafe FFI boundary and requires separate validation on a functioning driver.

## Changes and verification

At revision `18f3fba`, CLI encryption validates geometry before reading, reads at most the requested raster size plus one byte, and serializes the resulting container once. Previously it applied the maximum container limit even to tiny encryption jobs and repeated serialization for the printed length. The library's geometry validation and deterministic test vector still apply.

The Python tool keeps AESFILE1 by default. Passing `--algorithm chacha20-poly1305` to encrypt and decrypt selects the CCPFILE1 baseline. Both use an eight-byte format identifier and 12 random nonce bytes as authenticated associated data and append a 16-byte tag. Use independent randomly generated 32-byte keys per algorithm. The file wrapper accepts at most 64 MiB plaintext. Both branches call maintained cryptography library implementations. [Library API](https://cryptography.io/en/latest/hazmat/primitives/aead/)

Reference debug and release each passed 15 Rust unit tests, with one historical evaluation intentionally ignored. Strict all-target Clippy and rustfmt checks passed after two parenthesization changes and one test-print cleanup. Two CPU admission unit tests passed. The existing reference CLI smoke test recorded successful recovery and rejected trailing bytes and mismatched geometry. The Python CLI checks passed on both algorithms, including wrong key, modified tags, invalid headers, truncation, extended input, exclusive creation and POSIX modes. Additional local tests decrypted an old-format AESFILE1 and an LRZIMG02 in both directions between historical and revised programs on 64-byte fixtures. These tests establish interoperability for the fixtures.

The preserved evaluation directory's `code/src/cipher.rs` and lockfile match the working repository at `9191fa8` by SHA-256. The local historical lrz digest was `a833c31d936853eae0f28cbf815a0e457bc5af9f51bdbf363497225861e18247`. The historical lrz-research digest was `09718bed455006e81bf2f3c4b89436d7d8fc718d38763899bd4e91248165591f`. File equality at audit time alone does not prove which executable produced each historical record.

Miri was unavailable for the active stable toolchain. An initial isolated GPU query failed. The host subsequently recognized a 6 GiB RTX 3050 Laptop GPU and all 27 CPU/CUDA fixture comparisons passed. Cargo Audit, Cargo Deny, cargo-nextest and standalone perf and Nsight tools were absent from PATH. No sanitizer or coverage-guided fuzzing result was obtained. Independent dependency advisory review remains outstanding. Scoped engineering checks provide no construction-level security assessment.
