# Recorded raster demonstration

[Full walkthrough · 4:57](https://github.com/hawike22405/lorenz-blake3-cipher/releases/download/demo-b3f3ae8/lorenz_blake3_full_demo.mp4) · [Short cut · 1:11](https://github.com/hawike22405/lorenz-blake3-cipher/releases/download/demo-b3f3ae8/lorenz_blake3_github_demo.mp4) · [Transcript](narration.md) · [Storyboard](storyboard.md) · [Quality report](QUALITY.md)

The CLI comes from [b3f3ae85](https://github.com/hawike22405/lorenz-blake3-cipher/tree/b3f3ae854193d0f51bb936c6ab90a4b26f861d0f/code). The presentation and evidence were added afterwards. Both edits show the same CPU run. The shell trace, program output and measured exit status appear in [the log](verification/execution_log.txt). The [event stream](captures/events.json) preserves command arguments, PTY reads, offsets and resource measurements. The capture uses private temporary keys. Their filenames identify the two cases.

## What viewers see

The RGB sample is [Chelsea](https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.chelsea), a photograph of a tabby cat by Stefan van der Walt, released under CC0. The [original PNG](https://raw.githubusercontent.com/scikit-image/scikit-image/v0.25.2/skimage/data/chelsea.png) is bundled in assets. The center panel assigns the recorded ciphertext bytes to red, green and blue in row order. It shows a multicolored noise pattern. The accepted output reproduces the cat exactly. Both rejection panels say that no picture was released. There are no private or corpus photographs in the demo.

The research motivation comes from D. Podder and S. Deb, [“A fast and secure image cryptosystem based on new Row Column index manipulator and Split Join algorithm”](https://doi.org/10.1007/978-981-97-0641-9_32) (Springer, 2024). We make no numerical ranking against that chapter. The Rust code uses byte transformations, fixed-point iteration and authenticated geometry. See the [implementation](../code/src/cipher.rs), [research archive](../research/archive/README.md) and [component evidence](../research/COMPONENT_ANALYSIS.md).

## Inspect the measurements

| Check | Observed in this recording |
|---|---|
| Input | 240,512-byte PNG → 451 × 300 × 3 = 405,900 RGB bytes |
| Output | 81-byte public header + 405,900 payload bytes + 32-byte tag = 406,013 bytes |
| CLI encryption | 39.401 ms, 10.30 MB/s |
| CLI decryption | 40.083 ms, 10.13 MB/s |
| Key A | Tag verified, exit 0, zero unequal bytes, MSE 0, PSNR ∞ |
| Key B on the same file | Exit 1, wrong.rgb absent |
| Changed copy with key A | Exit 1, copy.rgb absent |
| Earlier successful recovery | Unchanged after both failed requests |

[Manifest](verification/experiment_manifest.json) · [Performance](verification/performance_results.json) · [Recovery](verification/recovery_results.json) · [Authentication](verification/authentication_results.json) · [Histograms and statistics](analytics/statistics.json) · [Historical tables](analytics/archive.json)

The recorder checks the actual raster bytes before reporting success. In both negative cases the requested destination was absent beforehand. The shell test returns 0 when that destination remains absent. The test also checks the previous recovery at its own path. This does not test the behavior of a failed command targeting an existing destination. The modified copy mirrors the repository's local test_tampered_payload_rejected fixture.

Wall times include launching a shell, starting the command and file I/O. PNG decoding and the separate verify command are excluded from the decryption figure. Throughput divides decimal raster MB by elapsed seconds. CPU percentage uses child user and system time relative to one core. Linux wait4 peak RSS includes the launch footprint. One measurement cannot predict performance on other hosts.

Shannon entropy uses observed proportions across all bytes in each raster. Pearson coefficients use every horizontal, vertical and down-right pair within each channel. Signed rows average the three channel coefficients. The final mean absolute value averages the magnitudes of all nine coefficients. The historical segment uses [frozen distributions](../research/tables/distributions.csv) and [archived timing](../research/archive/timing.csv). The recorder checks the SQLite digest and totals when that snapshot is available. The full corpus was never re-encrypted for this video. Paired NPCR and UACI appear only as historical controlled summaries.

## Rebuild in a disposable checkout

The scripts write generated files under demo, including the tracked evidence when you record again. Work in a fresh clone to retain your existing results. Use a full Git history so trajectory.py can retrieve the exact Rust source. Use Linux, Rust with Cargo, FFmpeg including ffprobe, Python 3.13 with uv, espeak-ng, GitHub CLI, Inter Variable and JetBrains Mono. The shipped render used the font paths in render_demo.py. Set INTER_FONT and MONO_FONT to alternate local font files if necessary. Inter needs optical-size and weight axes in that order.

```sh
git clone https://github.com/hawike22405/lorenz-blake3-cipher.git lrz-demo
cd lrz-demo
git switch --detach demo-b3f3ae8
cargo test --locked --release --manifest-path code/Cargo.toml
cd demo
uv venv --python 3.13 build/venv
uv pip install --python build/venv/bin/python -r requirements.txt
. build/venv/bin/activate
python verify_demo.py
```

Choose one source for the images. For an exact replay of this public recording, download the four capture files and check their hashes.

```sh
gh release download demo-b3f3ae8 --pattern lorenz_blake3_capture.zip --pattern SHA256SUMS --dir build
(cd build && grep ' lorenz_blake3_capture.zip$' SHA256SUMS | sha256sum -c -)
unzip build/lorenz_blake3_capture.zip
```

For a new run instead, execute `python record_demo.py`. The recorder builds the current clean Rust tree, generates two fresh disposable keys and uses random message parameters. It saves the revision, platform and executable digest. Expect different ciphertext, statistics and timings. The historical CSV summaries remain separate. To check the optional private archive, set LRZ_PROJECT to the parent of Dataset Evaluation Hybrid. Without it, the recorder looks for the original local layout and otherwise marks sqlite_rechecked false.

To inspect frames and the GIF without generating a voice track, use `python render_demo.py review preview`. For both narrated edits, run the following from demo.

```sh
gh release download model-files-v1.0 --repo thewh1teagle/kokoro-onnx \
  --pattern kokoro-v1.0.int8.onnx --pattern voices-v1.0.bin --dir build
sha256sum -c voice.sha256
OMP_NUM_THREADS=2 python narrate.py
python render_demo.py review preview github full
python verify_demo.py --media
python package_demo.py
(cd output && sha256sum -c SHA256SUMS)
```

The default encoder is libx264. Set NVENC=1 for the NVIDIA H.264 encoder used in the published files. The Rust CLI runs on the CPU in either case. The narration uses [Kokoro ONNX](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0) with af_heart and FFmpeg tempo adjustment. There is no music. The voice models stay outside Git. Rendering is driven by the recorded data, the subtitle schedule and the audio sample clock. Encoder, font or synthesis changes can affect the final file bytes.

The PTY plays 50 times slower in the full edit and 25 times slower in the short edit, rounded up to video frames with a hold after completion. Rapid messages can share a frame. A slower host may need a lower playback scale in keyframes before a new run fits the edit. Internal stages are explanatory diagrams. The separate animated x–z projection instruments a temporary copy of the recorded Rust function with public seed 7. Its 4,096 retained steps follow 1,000 discarded steps. No session trajectory or derived secret is used in that plot.

[English subtitles](subtitles/) include SRT and WebVTT for both cuts. The MP4s also have selectable English captions. The release supplies SHA256SUMS, MP4s, a preview, a thumbnail and a key-free capture ZIP. The archive cannot be decrypted again without the discarded key. Use a fresh run to exercise decryption.
