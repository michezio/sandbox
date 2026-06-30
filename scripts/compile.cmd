@echo off
setlocal EnableExtensions EnableDelayedExpansion

if "%~6"=="" (
    echo Usage: %~nx0 ^<toolchain^> ^<standard^> ^<optimization^> ^<include_dir^> ^<output_path^> ^<sources_file^> [extra_args]
    echo toolchain: zig-cpp ^| zig-c ^| msvc-cpp ^| msvc-c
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

if /I "%toolchain%"=="zig-cpp" (
    zig c++ -std=%standard% -%optimization% -I"%include_dir%" %files% -o "%output_path%.exe" %extra_args%
    exit /b %errorlevel%
)

if /I "%toolchain%"=="zig-c" (
    zig cc -std=%standard% -%optimization% -I"%include_dir%" %files% -o "%output_path%.exe" %extra_args%
    exit /b %errorlevel%
)

if /I "%toolchain%"=="msvc-cpp" (
    set "msvc_extra_flags=/TP"
    goto :msvc_build
)

if /I "%toolchain%"=="msvc-c" (
    set "msvc_extra_flags="
    goto :msvc_build
)

echo Unknown toolchain: %toolchain%
exit /b 2

:msvc_build
rem Map optimization flag
set "msvc_opt=/Od"
if "%optimization%"=="O1"    set "msvc_opt=/O1"
if "%optimization%"=="O2"    set "msvc_opt=/O2"
if "%optimization%"=="O3"    set "msvc_opt=/Ox"
if "%optimization%"=="Ofast" set "msvc_opt=/Ox"
if "%optimization%"=="Os"    set "msvc_opt=/Os"
if "%optimization%"=="Oz"    set "msvc_opt=/Os"

rem Map standard flag (c++23 -> /std:c++latest; c89/c99 not supported by MSVC)
set "msvc_std=/std:%standard%"
if "%standard%"=="c++23" set "msvc_std=/std:c++latest"
if "%standard%"=="c89"   set "msvc_std="
if "%standard%"=="c99"   set "msvc_std="

cl %msvc_std% %msvc_opt% %msvc_extra_flags% /W4 /Zi /I"%include_dir%" %files% /Fe:"%output_path%.exe" /Fd:"%output_path%.pdb" %extra_args%
exit /b %errorlevel%
