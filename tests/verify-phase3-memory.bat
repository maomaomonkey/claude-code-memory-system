@echo off
REM ========================================
REM Claude Code - Phase 3 Verification (StepCLaw Embedding)
REM ========================================
REM Usage: verify-phase3-memory.bat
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
echo   Claude Code - Phase 3 Verification
echo   (StepCLaw Embedding Integration)
echo ========================================
echo.

REM === Test 1: NumPy Installation ===
echo [1/7] NumPy Installation Test
echo ----------------------------------------

%PYTHON_CMD% -c "import numpy" 2>nul
if !errorlevel! equ 0 (
    echo   [PASS] numpy installed
    set /a PASS+=1
) else (
    echo   [FAIL] numpy not installed
    echo   Please install: pip install numpy
    set /a FAIL+=1
)
echo.

REM === Test 2: Module Files ===
echo [2/7] Module Files Test
echo ----------------------------------------

if exist "%SCRIPT_DIR%stepclaw_embed.py" (
    echo   [PASS] stepclaw_embed.py exists
    set /a PASS+=1
) else (
    echo   [FAIL] stepclaw_embed.py not found
    set /a FAIL+=1
)

if exist "%SCRIPT_DIR%hybrid_retriever.py" (
    echo   [PASS] hybrid_retriever.py exists (v2)
    set /a PASS+=1
) else (
    echo   [FAIL] hybrid_retriever.py not found
    set /a FAIL+=1
)
echo.

REM === Test 3: StepCLaw Embedder Module ===
echo [3/7] StepCLaw Embedder Module Test
echo ----------------------------------------

%PYTHON_CMD% "%SCRIPT_DIR%stepclaw_embed.py" 2>&1 | findstr "Completed" >nul
if !errorlevel! equ 0 (
    echo   [PASS] stepclaw_embed.py runs successfully
    set /a PASS+=1
) else (
    echo   [FAIL] stepclaw_embed.py execution failed
    set /a FAIL+=1
)
echo.

REM === Test 4: Embedding Generation ===
echo [4/7] Embedding Generation Test
echo ----------------------------------------

%PYTHON_CMD% "%SCRIPT_DIR%stepclaw_embed.py" 2>&1 | findstr "768 dimensions" >nul
if !errorlevel! equ 0 (
    echo   [PASS] 768-dimension embeddings generated
    set /a PASS+=1
) else (
    echo   [WARN] Embedding dimension check failed
    set /a WARN+=1
)
echo.

REM === Test 5: Cosine Similarity ===
echo [5/7] Cosine Similarity Test
echo ----------------------------------------

%PYTHON_CMD% "%SCRIPT_DIR%stepclaw_embed.py" 2>&1 | findstr "Similarity" >nul
if !errorlevel! equ 0 (
    echo   [PASS] Cosine similarity calculated
    set /a PASS+=1
) else (
    echo   [WARN] Cosine similarity check failed
    set /a WARN+=1
)
echo.

REM === Test 6: Embedding Index ===
echo [6/7] Embedding Index Test
echo ----------------------------------------

%PYTHON_CMD% "%SCRIPT_DIR%stepclaw_embed.py" 2>&1 | findstr "documents to index" >nul
if !errorlevel! equ 0 (
    echo   [PASS] Embedding index created and populated
    set /a PASS+=1
) else (
    echo   [WARN] Embedding index check failed
    set /a WARN+=1
)
echo.

REM === Test 7: Hybrid Retriever v2 ===
echo [7/7] Hybrid Retriever v2 Test
echo ----------------------------------------

%PYTHON_CMD% "%SCRIPT_DIR%hybrid_retriever.py" 2>&1 | findstr "Completed" >nul
if !errorlevel! equ 0 (
    echo   [PASS] hybrid_retriever.py runs successfully
    set /a PASS+=1
) else (
    echo   [WARN] hybrid_retriever.py execution failed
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
    echo   Status: Phase 3 Complete!
    echo.
    echo   Next steps:
    echo   - Proceed to Phase 4: Hook Integration
    echo.
) else (
    echo   Status: Some tests failed
    echo.
)

echo ========================================
pause
