@echo off
REM ========================================
REM Claude Code - Phase 1 Verification (Local Memory)
REM ========================================
REM Usage: verify-phase1-memory.bat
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
echo   Claude Code - Phase 1 Verification
echo   (Local Memory System)
echo ========================================
echo.

REM === Test 1: Directory Structure ===
echo [1/6] Directory Structure Test
echo ----------------------------------------

set "MEMORY_DIR=%USERPROFILE%\.claude\memory"

if exist "%MEMORY_DIR%" (
    echo   [PASS] memory directory exists
    set /a PASS+=1
) else (
    echo   [FAIL] memory directory not found
    set /a FAIL+=1
)

if exist "%MEMORY_DIR%\working" (
    echo   [PASS] working directory exists
    set /a PASS+=1
) else (
    echo   [FAIL] working directory not found
    set /a FAIL+=1
)

if exist "%MEMORY_DIR%\projects" (
    echo   [PASS] projects directory exists
    set /a PASS+=1
) else (
    echo   [FAIL] projects directory not found
    set /a FAIL+=1
)

if exist "%MEMORY_DIR%\domains" (
    echo   [PASS] domains directory exists
    set /a PASS+=1
) else (
    echo   [FAIL] domains directory not found
    set /a FAIL+=1
)

if exist "%MEMORY_DIR%\embeddings" (
    echo   [PASS] embeddings directory exists
    set /a PASS+=1
) else (
    echo   [FAIL] embeddings directory not found
    set /a FAIL+=1
)

if exist "%MEMORY_DIR%\indexes" (
    echo   [PASS] indexes directory exists
    set /a PASS+=1
) else (
    echo   [FAIL] indexes directory not found
    set /a FAIL+=1
)

if exist "%MEMORY_DIR%\logs" (
    echo   [PASS] logs directory exists
    set /a PASS+=1
) else (
    echo   [FAIL] logs directory not found
    set /a FAIL+=1
)
echo.

REM === Test 2: Python Dependencies ===
echo [2/6] Python Dependencies Test
echo ----------------------------------------

%PYTHON_CMD% -c "import rank_bm25" 2>nul
if !errorlevel! equ 0 (
    echo   [PASS] rank-bm25 installed
    set /a PASS+=1
) else (
    echo   [FAIL] rank-bm25 not installed
    set /a FAIL+=1
)

%PYTHON_CMD% -c "import sqlite_utils" 2>nul
if !errorlevel! equ 0 (
    echo   [PASS] sqlite-utils installed
    set /a PASS+=1
) else (
    echo   [FAIL] sqlite-utils not installed
    set /a FAIL+=1
)
echo.

REM === Test 3: Memory Store Module ===
echo [3/6] Memory Store Module Test
echo ----------------------------------------

if exist "%SCRIPT_DIR%memory_store.py" (
    echo   [PASS] memory_store.py exists
    set /a PASS+=1
) else (
    echo   [FAIL] memory_store.py not found
    set /a FAIL+=1
)

%PYTHON_CMD% "%SCRIPT_DIR%memory_store.py" 2>nul | findstr "successfully" >nul
if !errorlevel! equ 0 (
    echo   [PASS] memory_store.py runs successfully
    set /a PASS+=1
) else (
    echo   [FAIL] memory_store.py execution failed
    set /a FAIL+=1
)
echo.

REM === Test 4: BM25 Index Module ===
echo [4/6] BM25 Index Module Test
echo ----------------------------------------

if exist "%SCRIPT_DIR%bm25_index.py" (
    echo   [PASS] bm25_index.py exists
    set /a PASS+=1
) else (
    echo   [FAIL] bm25_index.py not found
    set /a FAIL+=1
)

%PYTHON_CMD% "%SCRIPT_DIR%bm25_index.py" 2>nul | findstr "successfully" >nul
if !errorlevel! equ 0 (
    echo   [PASS] bm25_index.py runs successfully
    set /a PASS+=1
) else (
    echo   [FAIL] bm25_index.py execution failed
    set /a FAIL+=1
)
echo.

REM === Test 5: Database Files ===
echo [5/6] Database Files Test
echo ----------------------------------------

if exist "%MEMORY_DIR%\working\working.db" (
    echo   [PASS] working.db exists
    set /a PASS+=1
) else (
    echo   [WARN] working.db not created
    set /a WARN+=1
)

if exist "%MEMORY_DIR%\projects\projects.db" (
    echo   [PASS] projects.db exists
    set /a PASS+=1
) else (
    echo   [WARN] projects.db not created
    set /a WARN+=1
)

if exist "%MEMORY_DIR%\meta\meta.db" (
    echo   [PASS] meta.db exists
    set /a PASS+=1
) else (
    echo   [WARN] meta.db not created
    set /a WARN+=1
)
echo.

REM === Test 6: Index Files ===
echo [6/6] Index Files Test
echo ----------------------------------------

if exist "%MEMORY_DIR%\indexes\bm25_index.pkl" (
    echo   [PASS] BM25 index file exists
    set /a PASS+=1
) else (
    echo   [WARN] BM25 index file not created
    set /a WARN+=1
)

if exist "%MEMORY_DIR%\indexes\bm25_docs.json" (
    echo   [PASS] BM25 docs file exists
    set /a PASS+=1
) else (
    echo   [WARN] BM25 docs file not created
    set /a WARN+=1
)
echo.

REM === Summary ===
echo ========================================
echo   Test Summary
echo ========================================
echo.
echo   [PASS] Passed: %PASS%
echo   [WARN] Warnings: %WARN%
echo   [FAIL] Failed: %FAIL%
echo.

if %FAIL% equ 0 (
    echo   Status: Phase 1 Complete!
    echo.
) else (
    echo   Status: Some tests failed
    echo.
)

echo ========================================
pause
