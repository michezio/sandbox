#!/usr/bin/env python3
"""Cross-platform build entry point for the sandbox VS Code tasks."""

import argparse
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List, Optional, Sequence, Tuple


C_STANDARDS = ("c89", "c99", "c11", "c17", "c23")
CPP_STANDARDS = ("c++11", "c++14", "c++17", "c++20", "c++23")
OPTIMIZATIONS = ("O0", "O1", "O2", "O3", "Ofast", "Os", "Oz")
CPP_EXTENSIONS = {".cc", ".cxx", ".cpp"}
MSVC_OPTIMIZATIONS = {
    "O0": "/Od",
    "O1": "/O1",
    "O2": "/O2",
    "O3": "/Ox",
    "Ofast": "/Ox",
    "Os": "/Os",
    "Oz": "/Os",
}


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--language", choices=("c", "cpp"), required=True)
    parser.add_argument("--scope", choices=("file", "folder"), default="file")
    parser.add_argument(
        "--compiler",
        choices=("auto", "gcc", "g++", "zig", "msvc"),
        default="auto",
    )
    parser.add_argument("--standard", required=True)
    parser.add_argument("--optimization", choices=OPTIMIZATIONS, default="O0")
    parser.add_argument("--file", type=Path)
    parser.add_argument("--directory", type=Path, default=Path.cwd())
    parser.add_argument("--workspace", type=Path, default=Path.cwd())
    parser.add_argument("--extra-args", default="")
    return parser


def resolve_compiler(
    language: str, requested: str, is_windows: Optional[bool] = None
) -> str:
    if is_windows is None:
        is_windows = os.name == "nt"

    compiler = requested
    if compiler == "auto":
        if is_windows:
            compiler = "msvc"
        else:
            compiler = "g++" if language == "cpp" else "gcc"

    valid_compilers = {
        "cpp": {"g++", "zig", "msvc"},
        "c": {"gcc", "zig", "msvc"},
    }
    if compiler not in valid_compilers[language]:
        raise ValueError(f"{compiler!r} is not a valid compiler for {language}")
    return compiler


def collect_sources(
    scope: str,
    language: str,
    active_file: Optional[Path],
    active_directory: Path,
) -> Tuple[List[Path], str, Path]:
    directory = active_directory.expanduser().resolve()
    if not directory.is_dir():
        raise ValueError(f"Source directory does not exist: {directory}")

    if scope == "file":
        if active_file is None:
            raise ValueError("File scope requires an active source file")
        source = active_file.expanduser().resolve()
        if not source.is_file():
            raise ValueError(f"Source file does not exist: {source}")
        return [source], source.stem, source.parent

    if scope != "folder":
        raise ValueError(f"Unknown build scope: {scope}")

    extensions = {".c"}
    if language == "cpp":
        extensions.update(CPP_EXTENSIONS)

    sources = sorted(
        (
            source.resolve()
            for source in directory.rglob("*")
            if source.is_file() and source.suffix.lower() in extensions
        ),
        key=lambda source: str(source).casefold(),
    )
    if not sources:
        raise ValueError(f"No {language.upper()} source files found in {directory}")
    return sources, directory.name or "root", directory


def split_extra_args(value: str) -> List[str]:
    try:
        return shlex.split(value)
    except ValueError as error:
        raise ValueError(f"Invalid extra compiler arguments: {error}") from error


def msvc_standard_flag(language: str, standard: str) -> Optional[str]:
    if language == "cpp":
        return {
            "c++11": "/std:c++14",
            "c++14": "/std:c++14",
            "c++17": "/std:c++17",
            "c++20": "/std:c++20",
            "c++23": "/std:c++latest",
        }[standard]

    return {
        "c89": None,
        "c99": None,
        "c11": "/std:c11",
        "c17": "/std:c17",
        "c23": "/std:clatest",
    }[standard]


def build_command(
    compiler: str,
    language: str,
    standard: str,
    optimization: str,
    include_directory: Path,
    sources: Sequence[Path],
    output_path: Path,
    extra_args: Sequence[str],
) -> List[str]:
    source_args = [str(source) for source in sources]
    include_arg = f"/I{include_directory}" if compiler == "msvc" else f"-I{include_directory}"

    if compiler in ("gcc", "g++"):
        command = [
            compiler,
            f"-std={standard}",
            f"-{optimization}",
            "-fdiagnostics-color=always",
            "-Wfatal-errors",
            "-g",
            include_arg,
            *source_args,
            "-o",
            str(output_path),
        ]
    elif compiler == "zig":
        driver = "c++" if language == "cpp" else "cc"
        command = [
            "zig",
            driver,
            f"-std={standard}",
            f"-{optimization}",
            include_arg,
            *source_args,
            "-o",
            str(output_path),
        ]
    elif compiler == "msvc":
        command = ["cl"]
        standard_flag = msvc_standard_flag(language, standard)
        if standard_flag:
            command.append(standard_flag)
        if language == "cpp":
            command.append("/TP")
        else:
            command.append("/TC")
        command.extend(
            [
                MSVC_OPTIMIZATIONS[optimization],
                "/W4",
                "/Zi",
                include_arg,
                f"/Fo{output_path.parent}{os.sep}",
                *source_args,
                f"/Fe:{output_path}",
                f"/Fd:{output_path.with_suffix('.pdb')}",
            ]
        )
    else:
        raise ValueError(f"Unsupported compiler: {compiler}")

    command.extend(extra_args)
    return command


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = create_parser()
    args = parser.parse_args(argv)
    standards = CPP_STANDARDS if args.language == "cpp" else C_STANDARDS
    if args.standard not in standards:
        parser.error(
            f"{args.standard!r} is not a supported {args.language.upper()} standard"
        )

    try:
        compiler = resolve_compiler(args.language, args.compiler)
        active_file = args.file
        if active_file is not None and str(active_file) in ("", "."):
            active_file = None
        sources, base_name, include_directory = collect_sources(
            args.scope, args.language, active_file, args.directory
        )
        workspace = args.workspace.expanduser().resolve()
        if not workspace.is_dir():
            raise ValueError(f"Workspace does not exist: {workspace}")

        output_path = workspace / ".build" / f"{base_name}_{args.optimization}"
        if os.name == "nt":
            output_path = Path(f"{output_path}.exe")
        output_path.parent.mkdir(parents=True, exist_ok=True)

        extra_args = split_extra_args(args.extra_args)
        command = build_command(
            compiler,
            args.language,
            args.standard,
            args.optimization,
            include_directory,
            sources,
            output_path,
            extra_args,
        )

        if shutil.which(command[0]) is None:
            raise FileNotFoundError(
                f"Compiler {command[0]!r} was not found on PATH"
            )
        if compiler == "msvc" and args.language == "cpp" and args.standard == "c++11":
            print(
                "Warning: MSVC has no C++11 mode; using its C++14 mode.",
                file=sys.stderr,
            )

        return subprocess.run(command, cwd=str(workspace), check=False).returncode
    except (OSError, ValueError) as error:
        print(f"build.py: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
