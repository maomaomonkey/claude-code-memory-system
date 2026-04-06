@echo off
REM ========================================
REM Claude Code - Phase 5 Verification (Three-Layer Memory)
REM ========================================
REM Usage: verify-phase5-memory.bat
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
echo   Claude Code - Phase 5 Verification
echo   (Three-Layer Memory Implementation)
echo ========================================
echo.

REM === Test 1: Module Files ===
echo [1/7] Module Files Test
echo ----------------------------------------

if exist "%SCRIPT_DIR%working_memory.py" (
    echo   [PASS] working_memory.py exists
    set /a PASS+=1
) else (
    echo   [FAIL] working_memory.py not found
    set /a FAIL+=1
)

if exist "%SCRIPT_DIR%project_memory.py" (
    echo   [PASS] project_memory.py exists
    set /a PASS+=1
) else (
    echo   [FAIL] project_memory.py not found
    set /a FAIL+=1
)

if exist "%SCRIPT_DIR%domain_knowledge.py" (
    echo   [PASS] domain_knowledge.py exists
    set /a PASS+=1
) else (
    echo   [FAIL] domain_knowledge.py not found
    set /a FAIL+=1
)

if exist "%SCRIPT_DIR%meta_memory.py" (
    echo   [PASS] meta_memory.py exists
    set /a PASS+=1
) else (
    echo   [FAIL] meta_memory.py not found
    set /a FAIL+=1
)
echo.

REM === Test 2: Working Memory Manager ===
echo [2/7] Working Memory Manager Test
echo ----------------------------------------

%PYTHON_CMD% "%SCRIPT_DIR%working_memory.py" 2>&1 | findstr "Completed" >nul
if !errorlevel! equ 0 (
    echo   [PASS] working_memory.py runs successfully
    set /a PASS+=1
) else (
    echo   [FAIL] working_memory.py execution failed
    set /a FAIL+=1
)
echo.

REM === Test 3: Project Memory Manager ===
echo [3/7] Project Memory Manager Test
echo ----------------------------------------

%PYTHON_CMD% "%SCRIPT_DIR%project_memory.py" 2>&1 | findstr "Completed" >nul
if !errorlevel! equ 0 (
    echo   [PASS] project_memory.py runs successfully
    set /a PASS+=1
) else (
    echo   [FAIL] project_memory.py execution failed
    set /a FAIL+=1
)
echo.

REM === Test 4: Domain Knowledge Manager ===
echo [4/7] Domain Knowledge Manager Test
echo ----------------------------------------

%PYTHON_CMD% "%SCRIPT_DIR%domain_knowledge.py" 2>&1 | findstr "Completed" >nul
if !errorlevel! equ 0 (
    echo   [PASS] domain_knowledge.py runs successfully
    set /a PASS+=1
) else (
    echo   [FAIL] domain_knowledge.py execution failed
    set /a FAIL+=1
)
echo.

REM === Test 5: Meta Memory Manager ===
echo [5/7] Meta Memory Manager Test
echo ----------------------------------------

%PYTHON_CMD% "%SCRIPT_DIR%meta_memory.py" 2>&1 | findstr "Completed" >nul
if !errorlevel! equ 0 (
    echo   [PASS] meta_memory.py runs successfully
    set /a PASS+=1
) else (
    echo   [FAIL] meta_memory.py execution failed
    set /a FAIL+=1
)
echo.

REM === Test 6: Session Management ===
echo [6/7] Session Management Test
echo ----------------------------------------

%PYTHON_CMD% "%SCRIPT_DIR%working_memory.py" 2>&1 | findstr "Session started" >nul
if !errorlevel! equ 0 (
    echo   [PASS] Session management works
    set /a PASS+=1
) else (
    echo   [WARN] Session management check failed
    set /a WARN+=1
)
echo.

REM === Test 7: Strategy Learning ===
echo [7/7] Strategy Learning Test
echo ----------------------------------------

%PYTHON_CMD% "%SCRIPT_DIR%meta_memory.py" 2>&1 | findstr "Best strategy" >nul
if !errorlevel! equ 0 (
    echo   [PASS] Strategy learning works
    set /a PASS+=1
) else (
    echo   [WARN] Strategy learning check failed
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
    echo   Status: Phase 5 Complete!
    echo.
    echo   Next steps:
    echo   - Proceed to Phase 6: Management Commands
    echo.
) else (
    echo   Status: Some tests failed
    echo.
)

echo ========================================
pause
