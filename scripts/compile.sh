#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 6 ]]; then
    echo "Usage: $0 <toolchain> <standard> <optimization> <include_dir> <output_path> <sources_file> [extra_args]"
    echo "toolchain: g++-cpp | gcc-c | zig-cpp | zig-c"
    exit 2
fi

toolchain="$1"
standard="$2"
optimization="$3"
include_dir="$4"
output_path="$5"
sources_file="$6"
extra_args="${7-}"

# Create build directory if it doesn't exist
mkdir -p "$(dirname "$output_path")"

# Append .exe on Windows (MSYS2, Cygwin, native Windows bash)
if [[ "$OSTYPE" == "msys" || "$OSTYPE" == "cygwin" || "$OSTYPE" == "win32" ]]; then
    output_path="${output_path}.exe"
fi

if [[ ! -f "$sources_file" ]]; then
    echo "Sources list file not found: $sources_file"
    exit 2
fi

files=()
while IFS= read -r -d '' file; do
    files+=("$file")
done < "$sources_file"

if [[ ${#files[@]} -eq 0 ]]; then
    echo "No source files found to compile"
    exit 1
fi

case "$toolchain" in
    g++-cpp)
        cmd=(g++ "-std=${standard}" "-${optimization}" -fdiagnostics-color=always -Wfatal-errors -g "-I${include_dir}")
        ;;
    gcc-c)
        cmd=(gcc "-std=${standard}" "-${optimization}" -fdiagnostics-color=always -Wfatal-errors -g "-I${include_dir}")
        ;;
    zig-cpp)
        cmd=(zig c++ "-std=${standard}" "-${optimization}" "-I${include_dir}")
        ;;
    zig-c)
        cmd=(zig cc "-std=${standard}" "-${optimization}" "-I${include_dir}")
        ;;
    *)
        echo "Unknown toolchain: $toolchain"
        exit 2
        ;;
esac

cmd+=("${files[@]}" -o "$output_path")

if [[ -n "$extra_args" ]]; then
    read -r -a extra_parts <<< "$extra_args"
    cmd+=("${extra_parts[@]}")
fi

"${cmd[@]}"
