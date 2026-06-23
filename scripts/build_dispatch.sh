#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 7 ]]; then
    echo "Usage: $0 <scope:file|folder> <toolchain> <standard> <optimization> <active_file> <active_dir> <workspace_root> [extra_args]"
    exit 2
fi

scope="$1"
toolchain="$2"
standard="$3"
optimization="$4"
active_file="$5"
active_dir="$6"
workspace_root="$7"
extra_args="${8-}"
sources_file="$(mktemp)"

cleanup() {
    rm -f "$sources_file"
}
trap cleanup EXIT

case "$scope" in
    file)
        base_name="$(basename "$active_file")"
        base_name="${base_name%.*}"
        output_path="${workspace_root}/.build/${base_name}_${optimization}"
        printf '%s\0' "$active_file" > "$sources_file"
        ;;
    folder)
        base_name="$(basename "$active_dir")"
        output_path="${workspace_root}/.build/${base_name}_${optimization}"
        case "$toolchain" in
            gcc-c|zig-c|g++-cpp|zig-cpp)
                ;;
            *)
                echo "Unknown toolchain: $toolchain"
                exit 2
                ;;
        esac

        find_expr=( -name '*.c' )
        if [[ "$toolchain" == "g++-cpp" || "$toolchain" == "zig-cpp" ]]; then
            find_expr+=( -o -name '*.cc' -o -name '*.cxx' -o -name '*.cpp' )
        fi

        find "$active_dir" -type f \( "${find_expr[@]}" \) -print0 > "$sources_file"
        ;;
    *)
        echo "Unknown build scope: $scope (expected: file|folder)"
        exit 2
        ;;
esac

"$(dirname "$0")/compile.sh" "$toolchain" "$standard" "$optimization" "$active_dir" "$output_path" "$sources_file" "$extra_args"
