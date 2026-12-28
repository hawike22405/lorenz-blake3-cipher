# Demonstration verification

The published capture identifies source revision b3f3ae854193d0f51bb936c6ab90a4b26f861d0f. No Rust code was edited. The host and compiler are documented in [host.json](verification/host.json) and [the manifest](verification/experiment_manifest.json).

| Area | Checks and limits |
|---|---|
| Functional behavior | Locked release tests passed 15 cases with one ignored evaluation. The repository CLI check also passed. A separate temporary rerun reproduced exact recovery and rejection with different ciphertext. It contributed no measurements to the videos. |
| Archive | The frozen hybrid database matched its recorded SHA-256 and eight totals including 10,476 image rows, 11,110 channels, 18,875,476,876 raster bytes and zero failures. The database check covers totals. The distribution tables come from the earlier archive audit. Historical equality flags cannot replace stored recovery buffers. |
| Presentation | Reviewed a contact sheet covering every scene and inspected sampled encoded frames, including the trajectory, terminal outcomes, data panels and GIF. Reviewed a narration sample. Fixed a small histogram rendering error and a three-line subtitle. Both video streams decoded end to end. See [media checks](verification/media-checks.txt). |
| Timing and accessibility | Full edit 297 s at 60 fps, short edit 71 s at 30 fps. Both are 1920 × 1080 H.264 with AAC speech. The animation uses 15 distinct trajectory updates per second. Static results hold for narration. Embedded English captions match the SRT cues. The GIF loops four measured states over 16 s at 960 × 540. The transcript and image descriptions supplement the visual labels. |
| Provenance | The name credits describe project contributors and mentorship. They imply no paper byline, affiliation or acceptance. The published project report is linked from the root README. An unpublished conference draft is excluded. |
| Scope | The CLI emits whole-command results. Explanatory highlights do not time individual internal operations. No user photographs, keys, private datasets or secret schedules are distributed. The measurements provide functional evidence on these inputs. General security and the independent contribution of Lorenz remain open. |

The QA process is automated and self-reviewed. No independent accessibility, cryptographic or publication certification is implied.
