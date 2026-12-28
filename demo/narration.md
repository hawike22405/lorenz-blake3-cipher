# English transcript

**00:00 · cover**
Can we recover every byte of this photograph, and what happens with the wrong key?

**00:04 · origin**
The Lorenz–BLAKE3 project grew out of Podder and Deb’s work on rearranging image rows and columns.

**00:10 · origin**
Here we follow the decoded bytes through a Rust program that also authenticates the image geometry.

**00:16 · host**
This is an edited replay of a recorded terminal session. The revision appears at the top.

**00:22 · host**
The Rust command runs on the processor. The laptop’s graphics card plays no part in encryption.

**00:28 · input**
Our test photograph is Chelsea, a public domain image from scikit-image.

**00:33 · input**
The file on disk is a compressed PNG. Its digest identifies that specific file.

**00:39 · channels**
Decoding gives us red, green and blue samples for each pixel. Here are the three channels separately.

**00:45 · bytes**
Read left to right, one pixel at a time. Each color sample takes one byte.

**00:50 · bytes**
Multiplying width by height by three gives the size of the buffer that Rust receives.

**00:55 · orbit**
The curved trace comes from a separate run of the project's Lorenz function with a public seed.

**01:00 · orbit**
We discard the first thousand steps and plot the next four thousand and ninety-six in the X Z plane.

**01:07 · orbit**
Fixed point arithmetic makes the steps repeatable. A complicated trajectory alone cannot supply secret randomness.

**01:14 · stream**
During encryption the program derives a private starting value. No state from that run appears here.

**01:20 · stream**
Keyed BLAKE3 takes the trajectory bytes, a domain label and an initialization vector to generate a mask.

**01:27 · encrypt**
Here is the recorded encryption command. Key A is a temporary file name.

**01:31 · encrypt**
The shell trace shows the dimensions we supplied. The program reports the number of bytes it wrote.

**01:37 · pipeline**
This diagram explains the source code. The command only reports completion of the whole operation.

**01:43 · pipeline**
First the program masks and substitutes byte values. Then it rearranges their positions.

**01:49 · pipeline**
Feedback runs in both directions before a final mixing step and authentication.

**01:54 · payload**
We reshape only the encrypted payload into a color grid to see its byte values.

**02:00 · payload**
The preview leaves out the header and the tag. Decryption needs the entire container.

**02:05 · hist**
The photograph favors certain byte values. The payload histogram is much flatter on the same scale.

**02:11 · hist**
Each bar counts one of the two hundred and fifty-six possible values across all three channels.

**02:16 · metrics**
Entropy approaches eight bits per byte here. Neighboring samples show little linear correlation.

**02:22 · metrics**
We also average the absolute correlations, so opposite signs cannot cancel each other out.

**02:28 · perf**
The timing includes launching the command and reading and writing files. Decoding happened earlier.

**02:34 · perf**
The memory figure is the child process peak, including startup. These measurements describe one run.

**02:40 · container**
The header leaves the dimensions visible. A keyed tag covers the header and the payload together.

**02:45 · container**
The header and tag add a hundred and thirteen bytes, regardless of the raster size.

**02:50 · decrypt**
With key A, authentication succeeds. The program reverses the transformations and writes the raster.

**02:56 · decrypt**
The separate verification command checks the tag. Decryption checks it again before releasing any bytes.

**03:03 · recovery**
All four hundred and five thousand nine hundred bytes match. We also checked both raster digests.

**03:09 · digests**
Zero mean squared error gives infinite peak signal to noise ratio under the usual convention.

**03:14 · digests**
This comparison covers the decoded pixels. It says nothing about reproducing the original compressed file.

**03:21 · wrong**
Now we keep the very same container and switch to key B. Authentication fails.

**03:26 · wrong**
The error mentions a tag mismatch or a corrupt container. The process exits with status one.

**03:32 · compare**
The failed command created no output file. The earlier successful recovery stayed intact.

**03:37 · compare**
That distinction matters. A rejected request produces no picture to display.

**03:43 · modified**
In a separate local test we change one payload byte in a copy. The original key now fails too.

**03:49 · modified**
The file check confirms that this second rejection also released no image.

**03:54 · corpus**
Now we switch to historical records for six collections. This is a separate evaluation.

**03:59 · corpus**
Most images came from BOSSbase. The selected raw photographs account for most of the decoded bytes.

**04:06 · outcomes**
All ten thousand four hundred and seventy-six records report exact raster recovery and three successful rejection checks.

**04:14 · outcomes**
For camera files the recovery target was the decoded color image. The original sensor data was outside that test.

**04:21 · archive**
These collection means give each image equal weight within its group. The overall mean heavily reflects BOSSbase.

**04:28 · spread**
The paired measures describe how often bytes changed and the average size of the change.

**04:33 · spread**
The bars show the middle ninety percent of archived observations. A fresh randomness comparison changes the experiment.

**04:40 · limits**
These results document behavior on tested inputs. They do not prove security.

**04:45 · limits**
The independent contribution of the Lorenz component remains an open question.

**04:50 · end**
The repository includes the terminal evidence, the analysis and instructions for repeating this demonstration.

## Short edition

**00:00 · cover**
Can we recover every byte of this photograph, and what happens with the wrong key?

**00:04 · input**
Our test photograph is Chelsea, a public domain image from scikit-image.

**00:08 · bytes**
Read left to right, one pixel at a time. Each color sample takes one byte.

**00:13 · encrypt**
Here is the recorded encryption command. Key A is a temporary file name.

**00:17 · payload**
We reshape only the encrypted payload into a color grid to see its byte values.

**00:22 · hist**
The photograph favors certain byte values. The payload histogram is much flatter on the same scale.

**00:28 · metrics**
Entropy approaches eight bits per byte here. Neighboring samples show little linear correlation.

**00:33 · container**
The header leaves the dimensions visible. A keyed tag covers the header and the payload together.

**00:38 · decrypt**
With key A, authentication succeeds. The program reverses the transformations and writes the raster.

**00:44 · recovery**
All four hundred and five thousand nine hundred bytes match. We also checked both raster digests.

**00:50 · wrong**
Now we keep the very same container and switch to key B. Authentication fails.

**00:54 · compare**
The failed command created no output file. The earlier successful recovery stayed intact.

**01:00 · modified**
In a separate local test we change one payload byte in a copy. The original key now fails too.

**01:06 · limits**
These results document behavior on tested inputs. They do not prove security.
