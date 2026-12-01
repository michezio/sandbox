import os
import shutil
import sys
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


SCRIPT_DIRECTORY = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPT_DIRECTORY))

import build


class BuildTests(unittest.TestCase):
    def test_auto_compiler_uses_platform_default(self) -> None:
        self.assertEqual(build.resolve_compiler("cpp", "auto", is_windows=False), "g++")
        self.assertEqual(build.resolve_compiler("c", "auto", is_windows=False), "gcc")
        self.assertEqual(build.resolve_compiler("cpp", "auto", is_windows=True), "msvc")
        self.assertEqual(build.resolve_compiler("c", "auto", is_windows=True), "msvc")

    def test_cpp_folder_includes_c_and_cpp_sources(self) -> None:
        with TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            (root / "main.c").touch()
            (root / "main.cpp").touch()
            (root / "nested").mkdir()
            (root / "nested" / "helper.CXX").touch()
            (root / "ignored.txt").touch()

            sources, base_name, include_directory = build.collect_sources(
                "folder", "cpp", None, root
            )

            self.assertEqual(
                {source.name for source in sources},
                {"main.c", "main.cpp", "helper.CXX"},
            )
            self.assertEqual(base_name, root.name)
            self.assertEqual(include_directory, root.resolve())

    def test_c_folder_excludes_cpp_sources(self) -> None:
        with TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            c_source = root / "main.c"
            c_source.touch()
            (root / "helper.cpp").touch()

            sources, _, _ = build.collect_sources("folder", "c", None, root)

            self.assertEqual(sources, [c_source.resolve()])

    def test_build_command_keeps_paths_and_extra_args_as_single_arguments(self) -> None:
        source = Path("/workspace/with spaces/main.cpp")
        include_directory = Path("/workspace/with spaces/include")
        output_path = Path("/workspace/with spaces/.build/main_O2")

        command = build.build_command(
            "g++",
            "cpp",
            "c++20",
            "O2",
            include_directory,
            [source],
            output_path,
            ["-DNAME=two words"],
        )

        self.assertIn(f"-I{include_directory}", command)
        self.assertIn(str(source), command)
        self.assertIn(str(output_path), command)
        self.assertEqual(command[-1], "-DNAME=two words")

    def test_msvc_uses_portable_argument_list_and_standard_mapping(self) -> None:
        source = Path("/workspace/with spaces/main.cpp")
        output_path = Path("/workspace/with spaces/.build/main_O2.exe")

        command = build.build_command(
            "msvc",
            "cpp",
            "c++23",
            "O2",
            Path("/workspace/with spaces/include"),
            [source],
            output_path,
            ["/DNAME=two words"],
        )

        self.assertIn("/std:c++latest", command)
        self.assertIn("/TP", command)
        self.assertIn(str(source), command)
        self.assertIn(f"/Fe:{output_path}", command)
        self.assertEqual(command[-1], "/DNAME=two words")

    def test_malformed_extra_arguments_are_reported(self) -> None:
        with self.assertRaises(ValueError):
            build.split_extra_args('"unterminated')

    @unittest.skipUnless(shutil.which("g++"), "g++ is not installed")
    def test_cpp_file_builds_and_runs_with_spaces_in_paths(self) -> None:
        with TemporaryDirectory() as temporary_directory:
            workspace = Path(temporary_directory) / "workspace with spaces"
            source_directory = workspace / "source files"
            source_directory.mkdir(parents=True)
            source = source_directory / "main program.cpp"
            source.write_text("int main() { return 0; }\n", encoding="utf-8")

            status = build.main(
                [
                    "--language",
                    "cpp",
                    "--scope",
                    "file",
                    "--compiler",
                    "g++",
                    "--standard",
                    "c++20",
                    "--optimization",
                    "O0",
                    "--file",
                    str(source),
                    "--directory",
                    str(source_directory),
                    "--workspace",
                    str(workspace),
                ]
            )

            output = workspace / ".build" / "main program_O0"
            if os.name == "nt":
                output = Path(f"{output}.exe")
            self.assertEqual(status, 0)
            self.assertTrue(output.is_file())
            self.assertEqual(subprocess.run([str(output)], check=False).returncode, 0)

    @unittest.skipUnless(shutil.which("gcc"), "gcc is not installed")
    def test_c_file_builds_and_runs(self) -> None:
        with TemporaryDirectory() as temporary_directory:
            workspace = Path(temporary_directory) / "workspace"
            source_directory = workspace / "source"
            source_directory.mkdir(parents=True)
            source = source_directory / "main.c"
            source.write_text("int main(void) { return 0; }\n", encoding="utf-8")

            status = build.main(
                [
                    "--language",
                    "c",
                    "--scope",
                    "file",
                    "--compiler",
                    "gcc",
                    "--standard",
                    "c11",
                    "--optimization",
                    "O0",
                    "--file",
                    str(source),
                    "--directory",
                    str(source_directory),
                    "--workspace",
                    str(workspace),
                ]
            )

            output = workspace / ".build" / "main_O0"
            if os.name == "nt":
                output = Path(f"{output}.exe")
            self.assertEqual(status, 0)
            self.assertTrue(output.is_file())
            self.assertEqual(subprocess.run([str(output)], check=False).returncode, 0)


if __name__ == "__main__":
    unittest.main()
