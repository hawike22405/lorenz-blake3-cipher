# Capture provenance

The manifest identifies the executable and source file by SHA-256. The PTY timestamps are monotonic seconds relative to capture start, with each read timestamp relative to the launch of its own command. The text log converts CRLF to LF and adds the observed status and elapsed seconds after each invocation.

The public capture bundle is [available with the videos](https://github.com/hawike22405/lorenz-blake3-cipher/releases/tag/demo-remaster-b3f3ae8). The two disposable keys and the modified copy were deleted after the run. The accepted and rejected runs on the original file share a container digest. The remaining digest identifies the test copy.

Run the [reproduction procedure](../README.md) from a disposable checkout. The media check compares all released pixel buffers and histograms, recomputes the statistics, checks caption extraction and decodes the video and audio tracks.
