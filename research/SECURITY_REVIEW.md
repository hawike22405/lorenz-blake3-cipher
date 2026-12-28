# Defensive engineering review

The CLI reads an exact 32-byte key file, obtains message parameters from the OS RNG for ordinary encryption, authenticates the serialized header and payload, and verifies before creating recovered output. The CLI uses exclusive destination creation and private creation mode on Unix. The format stores clear geometry. The payload policy bounds inputs; working memory may substantially exceed the serialized size. Check operating-system and filesystem access controls separately on each platform.

The historical wrong-key, modified-payload and modified-tag rejection fields each cover 10,476 instances. That scope is limited to the recorded test conditions. The comparison and replay fixtures use disposable keys. Archive members, original CSVs with experiment seeds and generated intermediate buffers stay local. Practical baselines use maintained AEAD implementations. Key lifecycle management outside the CLI, crash durability, side-channel assurance and independent review of the full construction remain open.

See the engineering reports and CI for the concrete tests and dependency checks. No construction-level security conclusion follows from these checks.
