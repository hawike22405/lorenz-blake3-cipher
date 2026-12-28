# Remaster assessment

The evaluation is an editorial self-review. The numbers below express judgments about presentation. They are neither experiment results nor an external certification.

| Criterion | Maximum | Flagship | Research | Basis |
|---|---:|---:|---:|---|
| Technical accuracy | 20 | 20 | 20 | Original traces, digests, rasters and labeled explanatory material. The research edition separates archive records from the current example. |
| Composition | 15 | 14 | 14 | A larger image and a consistent output aperture. Some long commands still require full-screen playback. |
| Cinematic quality | 15 | 12 | 12 | Controlled depth, light and camera direction. The longer technical holds retain an instructional character. |
| Motion | 10 | 9 | 9 | Matched comparison wipes, pixel magnification, three-dimensional path and chart reveals. No captured intermediate cipher buffers. |
| Typography | 10 | 9 | 9 | Consistent type and direct labels. Small screen readers should use the transcript for hashes and commands. |
| Narrative | 10 | 9 | 9 | The short cut prioritizes outcomes and omits detailed derivation. The full cut needs more attention for the historical percentiles. |
| Authentication | 10 | 10 | 10 | Same-container positive and negative traces, explicit absence check and an additional modified copy. |
| Audio and pacing | 5 | 3 | 3 | Clear synthetic voice and brief cues. No music bed. Pronunciation of names is synthetic. |
| GitHub compatibility | 5 | 5 | 5 | Readable looping preview, external MP4s, downloadable captions and a transcript. |
| **Total** | **100** | **91** | **91** | **Internal assessment only** |

## Recorded checks

- Full H.264 decode completed for both 1080p30 files. The flagship has 2,559 frames over 85.3 seconds. The research cut has 8,448 frames over 281.6 seconds. Embedded English subtitles matched the 19 and 66 SRT cues respectively, including the script words. The final visual holds extend beyond the last spoken words. [Verification log](verification/media-checks.txt)
- FFmpeg EBU R128 measured −17.3 LUFS integrated and −1.7 dB true peak for the flagship. The research film measured −17.2 LUFS and −1.5 dB true peak. The listening review used samples. The technical review included a sheet covering every scene of each encoded film and all frames in the decoding pass.
- The processing and review equipment ran CachyOS on an AMD Ryzen 5 7235HS with 15.29 GiB available physical RAM reported by Linux and a 6,144 MiB RTX 3050 Laptop GPU. Hardware video encoding does not imply GPU encryption.
- The remaster reuses the recorded CPU run at b3f3ae854193d0f51bb936c6ab90a4b26f861d0f. The original release test report showed 15 passes and one ignored case. This remaster did not change the cipher. Input bytes, payload visualization, tag checks, failed destinations and recovered bytes were checked against the retained evidence. The original keys were discarded.
- The read-only historical SQLite snapshot matched the archived hash. Recalculations verified the six collection counts, mode counts, byte total, recovery and rejection totals, the displayed mean encryption rate, and the minimum, mean, 5th percentile, median and 95th percentile for the four exported historical metrics. Historical worker flags cannot replace retained recovery buffers. There was no fresh full-corpus experiment.
- No claim is made about general security or an independent security benefit from Lorenz. No independent peer, accessibility or publication review was conducted.

See the [initial audit](VIDEO_QUALITY_AUDIT.md), [production ledger](film/PRODUCTION.md) and [original presentation](https://github.com/hawike22405/lorenz-blake3-cipher/releases/tag/demo-b3f3ae8).
