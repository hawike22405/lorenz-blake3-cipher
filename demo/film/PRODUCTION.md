# One image, two keys

The original film opened with the recovered picture. This cut withholds the outcome. The viewer follows a patch of the iris through the byte representation, a ciphertext reveal and two requests to open the same container. The background changes to warm paper only when the research film switches to archive data.

## Production ledger

| Pass | Tool and input | Decision |
|---|---|---|
| Audit | FFprobe, FFmpeg scene sampling, 27 original technical scenes and 14 short scenes, GIF and still | Retain the evidence. Replace the original screen templates. See [audit](../VIDEO_QUALITY_AUDIT.md). |
| Capability review | Higgsfield balance, video catalog, search, Seedance 2.6 model schema, cost estimates | The connector exposed generation, image and video references, edits, extensions and upscaling. It rejected the free generation option. A 9 s 720p light plate was quoted at 63 credits against an available balance of zero. No paid or trial generation was submitted. |
| Lighting | Higgsfield media upload, sandbox execution with NumPy and Pillow, media confirmation | Accepted [studio.png](studio.png), a procedural lighting atlas. The upload returned HTTP 200 and the confirmed atlas matched the retrieved image. All source code for the atlas is in [light.py](light.py). No evidence was sent to a generative model. |
| Six-shot direction test | OpenGL and NVENC, six shots in a 16 s accelerated composition study | Adjusted the title margin, restored the status colors and repaired the rejection lookup. This montage tests framing only. Presentation speed labels apply to the finished films. |
| Final motion | ModernGL, OpenGL 3.3, NVIDIA RTX 3050 Laptop GPU, FFmpeg H.264 NVENC | The moving reflection is sampled from 48 tiles. Panel perspective, the precise pixel crop and x–y–z projection use independent geometry. The GPU handles film rendering. The recorded Rust CLI used the CPU. |
| Narrative | Local Kokoro ONNX voice auditions for bm_george, am_michael and bf_emma | Selected am_michael for the measured, lower-register delivery. The written script and timing manifests are separate from the phonetic input. |
| Sound | Original instrumental requested through Sound, then one recovery request | The WAV could not be saved locally. The released mix contains speech and locally synthesized, non-musical sound effects. No third-party music is included. |
| Review | Shot sheets, extracted video frames, audio samples, frame counts, EBU R128 and caption round-trip | Repositioned a wipe caption, separated the historical bar labels, fixed line breaks in two hyphenated numbers and checked all cues. A shared GIF palette reduced size from about 4.7 MiB to 509 KiB. |

## Reproducible source map

- [lines.txt](lines.txt) selects the short edit with an asterisk. [github.json](github.json) and [full.json](full.json) store cue and shot times in seconds. [voice.py](voice.py) builds the dry tracks.
- [stage.py](stage.py) owns the GPU, textures and camera. [trajectory3.py](trajectory3.py) uses a temporary copy of the original Rust function. The public plot is unrelated to the two session keys.
- [shots.py](shots.py) uses CLI events and the captured rasters. A small number of editorial labels quote the specific frozen measurements. The stage checks the source revision, container hash, pixel and recovery before rendering. If making another experiment, update the script and all quoted observations separately.
- [test.py](test.py) and [check.py](check.py) generate internal proofs. [render.py](render.py) builds the final video tracks, thumbnail and preview. [finish.py](finish.py) aligns the effects, splits captions near speech pauses and muxes the tracks. The silent copy carries default-on subtitles.
- [Reproduction guide](../README.md) gives the command order. The light atlas is bundled. To reproduce that file independently, run `python light.py` from this folder in a clean clone. The remote pass used NumPy 2.4.6 and Pillow 13.0.0. The 1,536 × 648 image contains eight columns by six rows of 192 × 108 monochrome light maps.

The accepted atlas SHA-256 is `7831db43b6853279ceda94d47067c11b1fb1ac2c4f6da0d2d606516c9dfe9aca`. The local render uses this content hash, so no external account or access token is needed to reuse it.
