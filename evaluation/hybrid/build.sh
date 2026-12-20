#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export CARGO_HOME="${CARGO_HOME:-$PWD/.cargo-home}"
offline=()
if [[ ${LRZ_OFFLINE:-0} == 1 ]]; then offline=(--offline); fi
args=()
name=cpu
if [[ ${1:-} == cuda ]]; then
  "${CUDA_HOME:-/opt/cuda}/bin/nvcc" -O3 -arch="${LRZ_CUDA_ARCH:-sm_86}" -Xcompiler -fPIC -shared cuda/perm.cu -o cuda/libperm.so
  args=(--features cuda)
  name=cuda
fi
cargo build "${offline[@]}" --locked --release --manifest-path code/Cargo.toml "${args[@]}"
cp code/target/release/roundtrip "code/roundtrip-$name"
