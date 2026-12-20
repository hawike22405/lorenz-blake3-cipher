#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
case "${1:-help}" in
setup) shift
  python3 -m venv .venv
  .venv/bin/python -m pip install -r requirements.txt
  exec ./build.sh "$@" ;;
build) shift; exec ./build.sh "$@" ;;
test) shift; exec .venv/bin/python scripts/verify.py "$@" ;;
pilot|resume|benchmark) shift; exec .venv/bin/python scripts/pilot.py "$@" ;;
doctor) free -h; swapon --show; "${CUDA_HOME:-/opt/cuda}/bin/nvcc" --version; code/roundtrip-cuda probe ;;
*) echo 'Usage: ./run.sh setup [cuda] | build [cuda] | doctor | test [--cuda] | pilot --help | resume [same flags]';;
esac
