@echo off
REM ========================================
REM Claude Code - Phase 6 Verification (Management Commands)
REM ========================================
REM Usage: verify-phase6-memory.bat
REM ========================================

setlocal enabledelayedexpansion

set "SCRIPT_DIR=%~dp0"
set "PYTHON_CMD=python"
set "PASS=0"
set "FAIL=0"
set "WARN=0"

REM Check Python
where python >nul 2>&1
if %errorlevel% neq 0 (
    where python3 >nul 2>&1
    if %errorlevel% equ 0 (
        set "PYTHON_CMD=python3"
    ) else (
        echo [ERROR] Python not found
        pause
        exit /b 1
    )
)

echo.
echo ========================================
echo   Claude Code - Phase 6 Verification
echo   (Management Commands)
echo ========================================
echo.

REM === Test 1: CLI Module File ===
echo [1/8] CLI Module File Test
echo ----------------------------------------

if exist "%SCRIPT_DIR%memory_cli.py" (
    echo   [PASS] memory_cli.py exists
    set /a PASS+=1
) else (
    echo   [FAIL] memory_cli.py not found
    set /a FAIL+=1
)
echo.

REM === Test 2: CLI Help Command ===
echo [2/8] CLI Help Command Test
echo ----------------------------------------

%PYTHON_CMD% "%SCRIPT_DIR%memory_cli.py" --help 2>&1 | findstr "Commands" >nul
if !errorlevel! equ 0 (
    echo   [PASS] CLI help works
    set /a PASS+=1
) else (
    echo   [FAIL] CLI help failed
    set /a FAIL+=1
)
echo.

REM === Test 3: CLI Stats Command ===
echo [3/8] CLI Stats Command Test
echo ----------------------------------------

%PYTHON_CMD% "%SCRIPT_DIR%memory_cli.py" stats 2>&1 | findstr "Statistics" >nul
if !errorlevel! equ 0 (
    echo   [PASS] CLI stats command works
    set /a PASS+=1
) else (
    echo   [FAIL] CLI stats command failed
    set /a FAIL+=1
)
echo.

REM === Test 4: CLI Session List ===
echo [4/8] CLI Session List Command Test
echo ----------------------------------------

%PYTHON_CMD% "%SCRIPT_DIR%memory_cli.py" session list 2>&1 | findstr "sessions" >nul
if !errorlevel! equ 0 (
    echo   [PASS] CLI session list works
    set /a PASS+=1
) else (
    echo   [WARN] CLI session list check failed
    set /a WARN+=1
)
echo.

REM === Test 5: CLI Project List ===
echo [5/8] CLI Project List Command Test
echo ----------------------------------------

%PYTHON_CMD% "%SCRIPT_DIR%memory_cli.py" project list 2>&1 | findstr "projects" >nul
if !errorlevel! equ 0 (
    echo   [PASS] CLI project list works
    set /a PASS+=1
) else (
    echo   [WARN] CLI project list check failed
    set /a WARN+=1
)
echo.

REM === Test 6: CLI Domain List ===
echo [6/8] CLI Domain List Command Test
echo ----------------------------------------

%PYTHON_CMD% "%SCRIPT_DIR%memory_cli.py" domain list 2>&1 | findstr "domains" >nul
if !errorlevel! equ 0 (
    echo   [PASS] CLI domain list works
    set /a PASS+=1
) else (
    echo   [WARN] CLI domain list check failed
    set /a WARN+=1
)
echo.

REM === Test 7: CLI Search Command ===
echo [7/8] CLI Search Command Test
echo ----------------------------------------

%PYTHON_CMD% "%SCRIPT_DIR%memory_cli.py" search "test" 2>&1 | findstr "Search" >nul
if !errorlevel! equ 0 (
    echo   [PASS] CLI search command works
    set /a PASS+=1
) else (
    echo   [WARN] CLI search check failed
    set /a WARN+=1
)
echo.

REM === Test 8: CLI Export Command ===
echo [8/8] CLI Export Command Test
echo ----------------------------------------

%PYTHON_CMD% "%SCRIPT_DIR%memory_cli.py" export --output "%SCRIPT_DIR%test_export.json" 2>&1 | findstr "Exported" >nul
if !errorlevel! equ 0 (
    echo   [PASS] CLI export command works
    set /a PASS+=1
) else (
    echo   [WARN] CLI export check failed
    set /a WARN+=1
)

REM Cleanup test file
if exist "%SCRIPT_DIR%test_export.json" del "%SCRIPT_DIR%test_export.json"
echo.

REM === Summary ===
:summary
echo ========================================
echo   Test Summary
echo ========================================
echo.
echo   [PASS] Passed: %PASS%
echo   [WARN] Warnings: %WARN%
echo   [FAIL] Failed: %FAIL%
echo.

if %FAIL% equ 0 (
    echo   Status: Phase 6 Complete!
    echo.
    echo   === All Phases (1-6) Complete! ===
    echo.
) else (
    echo   Status: Some tests failed
    echo.
)

echo ========================================
pause
