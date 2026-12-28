# One image, two keys

English narration. The opening shows Chelsea, a tabby cat. The camera approaches her iris. Encrypted bytes fill the same frame with a multicolored pattern. After verification the photograph returns. The rejected output frame stays empty.

## Flagship

**00:00.8**  Look at the light in Chelsea’s eye.

**00:08.3**  Up close, a pixel is just three numbers. One byte for each color.

**00:14.3**  Read the colors in order, across every row, and the whole picture takes four hundred and five thousand, nine hundred bytes.

**00:23.0**  Fixed-point arithmetic makes this path repeatable. The secret comes from a key.

**00:29.0**  Watch the actual Rust command finish. Now we can lay out the encrypted bytes in the same rectangle.

**00:36.3**  The container keeps the dimensions visible. A tag authenticates the header and the encrypted bytes together.

**00:43.7**  The original favors certain values. On the same scale the encrypted counts look almost level.

**00:50.7**  With the right key, decryption checks the tag again, reverses the transformations, and writes the picture.

**00:57.8**  We compared every byte. Zero differences.

**01:02.3**  Keep the file. Change only the key. This time, authentication fails.

**01:07.7**  The same container gives us two outcomes. An exact copy on the left. No image on the right.

**01:14.8**  Change one payload byte in a separate copy, and even the original key fails the check.

**01:21.1**  These are measured results. They don’t prove security.


## Research film

**00:00.8**  Look at the light in Chelsea’s eye.

**00:08.3**  Podder and Deb explored rearranging rows and columns. This experiment works on bytes and checks what comes back before it releases a picture.

**00:18.8**  We recorded the Rust program on a laptop. The processor did the encryption. The terminal replays are slowed down so you can follow them.

**00:28.4**  Chelsea belongs to a public collection of test images. On disk, this is a compressed PNG.

**00:35.9**  Up close, a pixel is just three numbers. One byte for each color.

**00:41.9**  In this patch, the red sample is one hundred and fifty-eight. Green is one hundred and twenty-three. Blue is sixty-five.

**00:50.4**  Read the colors in order, across every row, and the whole picture takes four hundred and five thousand, nine hundred bytes.

**00:59.1**  We gave it a public starting value for this shot. After a thousand steps, we kept the next four thousand and ninety-six.

**01:07.6**  Fixed-point arithmetic makes this path repeatable. The secret comes from a key.

**01:13.6**  For the real run, the program draws a fresh nonce and initialization vector. The nonce helps derive separate keys and a starting value.

**01:23.6**  Keyed BLAKE3 takes a label, the vector and bytes from the trajectory. Its output supplies a mask as long as the picture.

**01:32.3**  The program combines the mask with the image and substitutes byte values. Then it shuffles their positions.

**01:39.9**  Feedback passes through the sequence in both directions. A final mix with the initialization vector completes the payload.

**01:48.2**  Watch the actual Rust command finish. Now we can lay out the encrypted bytes in the same rectangle.

**01:55.5**  The dividing line compares the two buffers. The command only reports the finished result.

**02:02.1**  The container keeps the dimensions visible. A tag authenticates the header and the encrypted bytes together.

**02:09.5**  The extra hundred and thirteen bytes include the nonce, the initialization vector, and the tag.

**02:16.5**  The original favors certain values. On the same scale the encrypted counts look almost level.

**02:23.5**  That’s what the entropy estimate captures. It describes how often each byte value occurs.

**02:30.3**  In Chelsea’s photograph, nearby pixels tend to have similar colors. In this payload the linear correlations are close to zero.

**02:39.5**  The stopwatch includes launching the program and reading and writing files. We decoded the photograph separately.

**02:47.1**  First we ask the program to check the tag on its own. The exit status is zero.

**02:53.4**  With the right key, decryption checks the tag again, reverses the transformations, and writes the picture.

**03:00.5**  We compared every byte. Zero differences.

**03:05.0**  The two raster digests match as well. With zero squared error, the peak signal to noise ratio is infinite.

**03:13.1**  Keep the file. Change only the key. This time, authentication fails.

**03:18.5**  The same container gives us two outcomes. An exact copy on the left. No image on the right.

**03:25.6**  Change one payload byte in a separate copy, and even the original key fails the check.

**03:31.9**  Now we leave this one photograph and turn to an earlier evaluation across six collections.

**03:38.6**  One collection supplies most of the images. A much smaller set of camera files supplies most of the decoded bytes.

**03:46.9**  All ten thousand four hundred and seventy-six records report exact recovery. Each also records rejection for three separate changes.

**03:57.4**  For the camera files, recovery means eight-bit color samples. It leaves out the sensor mosaic.

**04:04.4**  These are distributions across the archived images. The middle mark is the median.

**04:10.5**  The paired measures describe how many bytes changed, and by how much. Only the controlled trials appear here.

**04:18.4**  The historical average gives every picture one vote. A different weighting gives a different answer.

**04:25.1**  These are measured results. They don’t prove security.

**04:29.6**  What the Lorenz component adds on its own remains an open question.

**04:34.9**  The repository includes the commands, the measurements and the footage you need to follow this run.
