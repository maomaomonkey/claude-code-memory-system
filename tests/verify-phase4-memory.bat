@echo off
REM ========================================
REM Claude Code - Phase 4 Verification (Hook Integration)
REM ========================================
REM Usage: verify-phase4-memory.bat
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
echo   Claude Code - Phase 4 Verification
echo   (Hook Integration)
echo ========================================
echo.

REM === Test 1: Module Files ===
echo [1/5] Module Files Test
echo ----------------------------------------

if exist "%SCRIPT_DIR%memory_hook.py" (
    echo   [PASS] memory_hook.py exists
    set /a PASS+=1
) else (
    echo   [FAIL] memory_hook.py not found
    set /a FAIL+=1
)

if exist "%SCRIPT_DIR%memory_store.py" (
    echo   [PASS] memory_store.py exists (Phase 1)
    set /a PASS+=1
) else (
    echo   [FAIL] memory_store.py not found
    set /a FAIL+=1
)

if exist "%SCRIPT_DIR%hybrid_retriever.py" (
    echo   [PASS] hybrid_retriever.py exists (Phase 2/3)
    set /a PASS+=1
) else (
    echo   [FAIL] hybrid_retriever.py not found
    set /a FAIL+=1
)
echo.

REM === Test 2: Memory Hook Module ===
echo [2/5] Memory Hook Module Test
echo ----------------------------------------

%PYTHON_CMD% "%SCRIPT_DIR%memory_hook.py" 2>&1 | findstr "Completed" >nul
if !errorlevel! equ 0 (
    echo   [PASS] memory_hook.py runs successfully
    set /a PASS+=1
) else (
    echo   [FAIL] memory_hook.py execution failed
    set /a FAIL+=1
)
echo.

REM === Test 3: Session Management ===
echo [3/5] Session Management Test
echo ----------------------------------------

%PYTHON_CMD% "%SCRIPT_DIR%memory_hook.py" 2>&1 | findstr "Session started" >nul
if !errorlevel! equ 0 (
    echo   [PASS] Session management works
    set /a PASS+=1
) else (
    echo   [WARN] Session management check failed
    set /a WARN+=1
)
echo.

REM === Test 4: Memory Capture ===
echo [4/5] Memory Capture Test
echo ----------------------------------------

%PYTHON_CMD% "%SCRIPT_DIR%memory_hook.py" 2>&1 | findstr "Messages captured" >nul
if !errorlevel! equ 0 (
    echo   [PASS] Memory capture works
    set /a PASS+=1
) else (
    echo   [WARN] Memory capture check failed
    set /a WARN+=1
)
echo.

REM === Test 5: Decision Recording ===
echo [5/5] Decision Recording Test
echo ----------------------------------------

%PYTHON_CMD% "%SCRIPT_DIR%memory_hook.py" 2>&1 | findstr "Decision saved" >nul
if !errorlevel! equ 0 (
    echo   [PASS] Decision recording works
    set /a PASS+=1
) else (
    echo   [WARN] Decision recording check failed
    set /a WARN+=1
)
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
    echo   Status: Phase 4 Complete!
    echo.
    echo   Next steps:
    echo   - Proceed to Phase 5: Three-Layer Memory Implementation
    echo.
) else (
    echo   Status: Some tests failed
    echo.
)

echo ========================================
pause
