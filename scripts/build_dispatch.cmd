@echo off
setlocal EnableExtensions EnableDelayedExpansion

if "%~7"=="" (
    echo Usage: %~nx0 ^<scope:file^|folder^> ^<toolchain^> ^<standard^> ^<optimization^> ^<active_file^> ^<active_dir^> ^<workspace_root^> [extra_args]
    exit /b 2
)

set "scope=%~1"
set "toolchain=%~2"
set "standard=%~3"
set "optimization=%~4"
set "active_file=%~5"
set "active_dir=%~6"
set "workspace_root=%~7"
set "extra_args=%~8"
set "sources_file=%TEMP%\copilot_sources_%RANDOM%_%RANDOM%.lst"

if exist "%sources_file%" del /q "%sources_file%"

if /I "%scope%"=="file" (
    for %%I in ("%active_file%") do set "base_name=%%~nI"
    set "output_path=%workspace_root%\.build\%base_name%_%optimization%"
    >"%sources_file%" echo %active_file%
    call "%~dp0compile.cmd" "%toolchain%" "%standard%" "%optimization%" "%active_dir%" "%output_path%" "%sources_file%" "%extra_args%"
    set "rc=%errorlevel%"
    del /q "%sources_file%" >nul 2>&1
    exit /b %rc%
)

if /I "%scope%"=="folder" (
    for %%I in ("%active_dir%") do set "base_name=%%~nxI"
    set "output_path=%workspace_root%\.build\%base_name%_%optimization%"

    if /I "%toolchain%"=="zig-cpp" (
        set "is_cpp=1"
    ) else if /I "%toolchain%"=="msvc-cpp" (
        set "is_cpp=1"
    ) else if /I "%toolchain%"=="zig-c" (
        set "is_cpp=0"
    ) else if /I "%toolchain%"=="msvc-c" (
        set "is_cpp=0"
    ) else (
        echo Unknown toolchain: %toolchain%
        if exist "%sources_file%" del /q "%sources_file%" >nul 2>&1
        exit /b 2
    )

    for /R "%active_dir%" %%F in (*.c) do (
        >>"%sources_file%" echo %%F
    )

    if "%is_cpp%"=="1" (
        for /R "%active_dir%" %%F in (*.cc *.cxx *.cpp) do (
            >>"%sources_file%" echo %%F
        )
    )

    call "%~dp0compile.cmd" "%toolchain%" "%standard%" "%optimization%" "%active_dir%" "%output_path%" "%sources_file%" "%extra_args%"
    set "rc=%errorlevel%"
    del /q "%sources_file%" >nul 2>&1
    exit /b %rc%
)

if exist "%sources_file%" del /q "%sources_file%" >nul 2>&1

echo Unknown build scope: %scope% ^(expected: file^|folder^)
exit /b 2
