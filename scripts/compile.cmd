@echo off
setlocal EnableExtensions EnableDelayedExpansion

if "%~6"=="" (
    echo Usage: %~nx0 ^<toolchain^> ^<standard^> ^<optimization^> ^<include_dir^> ^<output_path^> ^<sources_file^> [extra_args]
    echo toolchain: zig-cpp ^| zig-c
    exit /b 2
)

set "toolchain=%~1"
set "standard=%~2"
set "optimization=%~3"
set "include_dir=%~4"
set "output_path=%~5"
set "sources_file=%~6"
set "extra_args=%~7"

for %%I in ("%output_path%") do set "out_dir=%%~dpI"
if not exist "%out_dir%" mkdir "%out_dir%"

if /I "%toolchain%"=="zig-cpp" (
    set "zig_mode=c++"
) else if /I "%toolchain%"=="zig-c" (
    set "zig_mode=cc"
) else (
    echo Unknown toolchain: %toolchain%
    exit /b 2
)

if not exist "%sources_file%" (
    echo Sources list file not found: %sources_file%
    exit /b 2
)

set "files="
for /f "usebackq delims=" %%F in ("%sources_file%") do (
    set "files=!files! "%%F""
)

if "%files%"=="" (
    echo No source files found to compile
    exit /b 1
)

zig %zig_mode% -std=%standard% -%optimization% -I"%include_dir%" %files% -o "%output_path%.exe" %extra_args%
exit /b %errorlevel%
