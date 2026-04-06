@echo off
REM ========================================
REM Claude Code - Phase 2 Verification (Qwen-0.8B Retrieval)
REM ========================================
REM Usage: verify-phase2-memory.bat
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
echo   Claude Code - Phase 2 Verification
echo   (Qwen-0.8B Retrieval Module)
echo ========================================
echo.

REM === Test 1: Ollama Service ===
echo [1/6] Ollama Service Test
echo ----------------------------------------

curl -s http://localhost:11434/api/version >nul 2>&1
if !errorlevel! equ 0 (
    echo   [PASS] Ollama service is running
    set /a PASS+=1
) else (
    echo   [FAIL] Ollama service not running
    set /a FAIL+=1
    echo   Please start Ollama first: ollama serve
    goto :summary
)

REM === Test 2: Module Files ===
echo [2/6] Module Files Test
echo ----------------------------------------

if exist "%SCRIPT_DIR%ollama_client.py" (
    echo   [PASS] ollama_client.py exists
    set /a PASS+=1
) else (
    echo   [FAIL] ollama_client.py not found
    set /a FAIL+=1
)

if exist "%SCRIPT_DIR%intent_classifier.py" (
    echo   [PASS] intent_classifier.py exists
    set /a PASS+=1
) else (
    echo   [FAIL] intent_classifier.py not found
    set /a FAIL+=1
)

if exist "%SCRIPT_DIR%relevance_rater.py" (
    echo   [PASS] relevance_rater.py exists
    set /a PASS+=1
) else (
    echo   [FAIL] relevance_rater.py not found
    set /a FAIL+=1
)

if exist "%SCRIPT_DIR%hybrid_retriever.py" (
    echo   [PASS] hybrid_retriever.py exists
    set /a PASS+=1
) else (
    echo   [FAIL] hybrid_retriever.py not found
    set /a FAIL+=1
)
echo.

REM === Test 3: Ollama Client Module ===
echo [3/6] Ollama Client Module Test
echo ----------------------------------------

%PYTHON_CMD% "%SCRIPT_DIR%ollama_client.py" 2>&1 | findstr "Completed" >nul
if !errorlevel! equ 0 (
    echo   [PASS] ollama_client.py runs successfully
    set /a PASS+=1
) else (
    echo   [FAIL] ollama_client.py execution failed
    set /a FAIL+=1
)
echo.

REM === Test 4: Intent Classifier Module ===
echo [4/6] Intent Classifier Module Test
echo ----------------------------------------

%PYTHON_CMD% "%SCRIPT_DIR%intent_classifier.py" 2>&1 | findstr "Completed" >nul
if !errorlevel! equ 0 (
    echo   [PASS] intent_classifier.py runs successfully
    set /a PASS+=1
) else (
    echo   [FAIL] intent_classifier.py execution failed
    set /a FAIL+=1
)
echo.

REM === Test 5: Relevance Rater Module ===
echo [5/6] Relevance Rater Module Test
echo ----------------------------------------

%PYTHON_CMD% "%SCRIPT_DIR%relevance_rater.py" 2>&1 | findstr "Completed" >nul
if !errorlevel! equ 0 (
    echo   [PASS] relevance_rater.py runs successfully
    set /a PASS+=1
) else (
    echo   [FAIL] relevance_rater.py execution failed
    set /a FAIL+=1
)
echo.

REM === Test 6: Hybrid Retriever Module ===
echo [6/6] Hybrid Retriever Module Test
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
    echo   Status: Phase 2 Complete!
    echo.
    echo   Next steps:
    echo   - Proceed to Phase 3: StepCLaw Embedding Integration
    echo.
) else (
    echo   Status: Some tests failed
    echo.
)

echo ========================================
pause
