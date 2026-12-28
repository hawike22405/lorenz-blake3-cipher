# Recorded raster demonstration

[Full walkthrough · 4:42](https://github.com/hawike22405/lorenz-blake3-cipher/releases/download/demo-remaster-b3f3ae8/lorenz_blake3_full_demo.mp4) · [Flagship · 1:25](https://github.com/hawike22405/lorenz-blake3-cipher/releases/download/demo-remaster-b3f3ae8/lorenz_blake3_github_demo.mp4) · [Transcript](narration.md) · [Storyboard](storyboard.md) · [Quality report](QUALITY.md)

The presentation uses a [Higgsfield studio lighting pass](film/PRODUCTION.md), OpenGL compositing and locally rendered typography. See the [original cut audit](VIDEO_QUALITY_AUDIT.md).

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

The scripts write generated files under demo, including the tracked evidence when you record again. Work in a fresh clone to retain your existing results. Use a full Git history so film/trajectory3.py can retrieve the exact Rust source. Use Linux, OpenGL 3.3 with an EGL device, Rust with Cargo, FFmpeg including ffprobe, Python 3.13 with uv, espeak-ng, GitHub CLI, Inter Variable and JetBrains Mono. The shipped render used the font paths in film/stage.py. Set INTER_FONT and MONO_FONT to alternate local font files if necessary. Inter needs optical-size and weight axes in that order.

```sh
git clone https://github.com/hawike22405/lorenz-blake3-cipher.git lrz-demo
cd lrz-demo
git switch --detach demo-remaster-b3f3ae8
cargo test --locked --release --manifest-path code/Cargo.toml
cd demo
uv venv --python 3.13 build/venv
uv pip install --python build/venv/bin/python -r requirements.txt
. build/venv/bin/activate
python verify_demo.py
```

Download the four recorded capture files. The committed montage and narration are specific to this container. The renderer rejects mismatched evidence.

```sh
gh release download demo-remaster-b3f3ae8 --pattern lorenz_blake3_capture.zip --pattern SHA256SUMS --dir build
(cd build && grep ' lorenz_blake3_capture.zip$' SHA256SUMS | sha256sum -c -)
unzip build/lorenz_blake3_capture.zip
```

To repeat the functional experiment independently in a second disposable checkout, execute `python record_demo.py`. The recorder builds the current clean Rust tree, generates two fresh disposable keys and uses random message parameters. It saves the revision, platform and executable digest. Expect different ciphertext, statistics and timings. The historical CSV summaries remain separate. To check the optional private archive, set LRZ_PROJECT to the parent of Dataset Evaluation Hybrid. Without it, the recorder looks for the original local layout and otherwise marks sqlite_rechecked false.

The six-shot proof, contact sheets and preview can be rendered without audio. The default H.264 encoder is NVIDIA NVENC. Set CPU_ENCODE=1 to select libx264 for the two main videos. The optional direction test uses NVENC. Set EGL_DEVICE to the zero-based device index if needed. Frame rendering requires an EGL context even with software encoding.

```sh
python render_demo.py review preview
# Optional on NVENC hosts
python render_demo.py test
gh release download model-files-v1.0 --repo thewh1teagle/kokoro-onnx \
  --pattern kokoro-v1.0.int8.onnx --pattern voices-v1.0.bin --dir build
sha256sum -c voice.sha256
OMP_NUM_THREADS=2 python narrate.py
python render_demo.py github full
python verify_demo.py --media --staged
```

The renderer writes to build/remaster/out. A silent flagship with a default caption track is generated alongside that folder. To check downloaded release assets instead, put the two MP4s and four subtitle files in output alongside the tracked GIF and PNG, then run `python verify_demo.py --media`. Use `python package_demo.py` only after placing your chosen files in output. Encoders and fonts can affect file hashes. The checksum inventory in verification identifies the published files.

The [voice engine](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0) uses am_michael. The [shot manifests](film/) specify scene and narration timings. Recorded PTY offsets determine line reveals, rounded to video frames, with a hold after exit. Playback factors are 65× slower for encryption and decryption, 100× for version and tag checks and 210× for negative tests. A wipe compares the recorded endpoint buffers. The CLI reports no intermediate timings.

The animated projection uses x, y and z from a separate public-seed run of the recorded Rust function. After discarding 1,000 steps it retains 4,096. Only the x coordinates are serialized by the actual stream routine. No secret state enters the animation.

[English SRT and WebVTT](subtitles/) accompany both films. The MP4s have selectable captions. Temporary keys were discarded. The capture ZIP allows visual replay and checking the recorded bytes. Use a new run to exercise decryption.
