#!/usr/bin/env bash
# Build both the static directory and the single-file page.
set -eo pipefail
cd "$(dirname "$0")/.."
if ! command -v emcmake >/dev/null 2>&1; then
    env_file="${EMSDK:-$HOME/emsdk}/emsdk_env.sh"
    if [ ! -f "$env_file" ]; then
        printf '%s\n' "Activate Emscripten first with source /path/to/emsdk/emsdk_env.sh" >&2
        exit 1
    fi
    source "$env_file"
fi
emcmake cmake -S . -B build/wasm -DCMAKE_BUILD_TYPE=Release "$@"
cmake --build build/wasm --parallel "${JOBS:-4}"
python3 tools/package_web.py
