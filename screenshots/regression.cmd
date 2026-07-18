@echo off
REM Regression test wrapper for Windows cmd.
REM
REM Usage:
REM   regression                       - quick DOM-only run
REM   regression pixel-diff            - run with pixel diff against baselines
REM   regression update                - record new bodyLen baselines
REM   regression update-pixel          - record new pixel baselines
REM   regression overview macro        - test specific tabs only
REM   regression pixel-diff overview   - pixel-diff only on overview tab
REM
REM Exit code: 0 = PASS, 1 = FAIL, 2 = setup error.

setlocal
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
set PYTHONPATH=%~dp0..;%PYTHONPATH%

cd /d "%~dp0\.."
python screenshots\regression_test.py %*
exit /b %ERRORLEVEL%
